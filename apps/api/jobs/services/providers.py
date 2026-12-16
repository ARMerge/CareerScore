"""Framework-free job providers (JSearch + Mock fallback) and JobAggregatorService.

Mirrors apps/web/api/vagas.ts, jsearchJobProvider.ts, mockJobProvider.ts,
vagasCacheService.ts, and jobAggregatorService.ts without Django/ORM coupling.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

import requests

from core.utils import now_iso
from references.data import VAGAS_MOCK_BRUTAS
from references.services import obter_area_por_id

from .normalizers import (
    avaliar_localizacao_vaga,
    deduplicar_vagas,
    montar_query_jsearch,
    normalizar_vaga_jsearch,
    normalizar_vaga_mock,
)

LIMITE_MAXIMO_RESULTADOS_JSEARCH = 10
DEFAULT_JSEARCH_ENDPOINT = "https://api.openwebninja.com/jsearch/search-v2"


@dataclass(frozen=True)
class JSearchConfig:
    """Explicit runtime configuration injected from the application/composition layer."""

    api_key: str = ""
    endpoint: str = DEFAULT_JSEARCH_ENDPOINT
    timeout_seconds: int = 8
    cache_ttl_hours: int = 24


class JobCacheStore(Protocol):
    """Port for 24h job search caching (implemented by jobs/repositories.py)."""

    def get_valid(self, cache_key: str) -> dict[str, Any] | None: ...

    def save(
        self,
        cache_key: str,
        *,
        filters: dict[str, Any],
        vagas: list[dict[str, Any]],
        ttl_hours: int = 24,
    ) -> None: ...


def _sanitizar_texto(valor: str | None, tamanho_maximo: int = 80) -> str | None:
    if not valor:
        return None
    limpo = str(valor).strip()[:tamanho_maximo]
    return limpo or None


def _extrair_vagas_brutas_jsearch(corpo: Any) -> list[dict[str, Any]] | None:
    if not isinstance(corpo, dict) or corpo.get("status") != "OK":
        return None
    data = corpo.get("data")
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("jobs"), list):
        return data["jobs"]
    return None


def consultar_jsearch_direto(
    *,
    config: JSearchConfig | None = None,
    termo: str | None = None,
    area_id: str | None = None,
    cargo: str | None = None,
    cidade: str | None = None,
    estado: str | None = None,
    pais: str | None = None,
    modalidade: str | None = None,
    pagina: int = 1,
) -> tuple[int, dict[str, Any]]:
    """Direct server-side proxy to OpenWeb Ninja JSearch API (replaces Edge api/vagas.ts)."""
    cfg = config or JSearchConfig()
    api_key = cfg.api_key.strip()
    if not api_key:
        return 503, {
            "erro": "chave_ausente",
            "mensagem": "A fonte real de vagas não está configurada neste ambiente.",
        }

    termo_limpo = _sanitizar_texto(termo)
    area_id_limpo = _sanitizar_texto(area_id, 60)
    cargo_limpo = _sanitizar_texto(cargo)
    cidade_limpa = _sanitizar_texto(cidade, 60)
    estado_limpo = _sanitizar_texto(estado, 60)
    pais_limpo = _sanitizar_texto(pais, 60) or "Brasil"
    pagina_segura = max(1, min(int(pagina), 5))

    area_obj = obter_area_por_id(area_id_limpo) if area_id_limpo else None
    area_nome = area_obj["nome"] if area_obj else None
    query = montar_query_jsearch(cargo=cargo_limpo, termo=termo_limpo, area_nome=area_nome)

    country = "br" if pais_limpo.lower().startswith("bras") else pais_limpo[:2].lower()
    params: dict[str, str] = {
        "query": query,
        "page": str(pagina_segura),
        "num_pages": "1",
        "country": country,
    }
    if modalidade == "Remoto":
        params["work_from_home"] = "true"

    try:
        resp = requests.get(
            cfg.endpoint,
            params=params,
            headers={"X-API-Key": api_key},
            timeout=cfg.timeout_seconds,
        )
    except requests.Timeout:
        return 504, {
            "erro": "timeout",
            "mensagem": "A fonte real de vagas demorou demais para responder.",
        }
    except requests.RequestException:
        return 502, {
            "erro": "falha_conexao",
            "mensagem": "Não foi possível conectar à fonte real de vagas.",
        }

    if resp.status_code == 429:
        return 429, {
            "erro": "cota_excedida",
            "mensagem": "A cota gratuita da fonte real de vagas foi atingida.",
        }
    if not resp.ok:
        return 502, {
            "erro": "erro_fonte_externa",
            "mensagem": "A fonte real de vagas retornou um erro.",
        }

    try:
        corpo = resp.json()
    except ValueError:
        return 502, {
            "erro": "resposta_invalida",
            "mensagem": "A fonte real de vagas retornou uma resposta inválida.",
        }

    vagas_brutas = _extrair_vagas_brutas_jsearch(corpo)
    if vagas_brutas is None:
        return 502, {
            "erro": "resposta_invalida",
            "mensagem": "A fonte real de vagas não retornou resultados utilizáveis.",
        }

    try:
        vagas_normalizadas = [
            normalizar_vaga_jsearch(raw) for raw in vagas_brutas[:LIMITE_MAXIMO_RESULTADOS_JSEARCH]
        ]
        vagas = [
            v
            for v in vagas_normalizadas
            if avaliar_localizacao_vaga(v, {"cidade": cidade_limpa, "estado": estado_limpo})["manter"]
        ]
    except Exception:
        return 502, {
            "erro": "falha_normalizacao",
            "mensagem": "Não foi possível interpretar os dados retornados pela fonte real.",
        }

    diagnostico = {
        "brutas": len(vagas_brutas),
        "normalizadas": len(vagas_normalizadas),
        "aposFiltroLocalizacao": len(vagas),
        "finais": len(vagas),
    }
    return 200, {
        "vagas": vagas,
        "pagina": pagina_segura,
        "fonte": {
            "id": "jsearch",
            "nome": "JSearch (LinkedIn, Indeed, Glassdoor e outros)",
            "tipo": "real",
        },
        "diagnostico": diagnostico,
    }


class MockJobProvider:
    id = "mock"
    nome = "Vagas de demonstração"
    tipo = "demonstracao"

    def buscar(self, filtros: dict[str, Any]) -> dict[str, Any]:
        vagas = [normalizar_vaga_mock(raw) for raw in VAGAS_MOCK_BRUTAS]
        if filtros.get("areaId"):
            vagas = [v for v in vagas if v["areaId"] == filtros["areaId"]]
        if filtros.get("modalidade"):
            vagas = [v for v in vagas if v.get("modalidade") == filtros["modalidade"]]
        if filtros.get("limite"):
            vagas = vagas[: int(filtros["limite"])]
        return {"vagas": vagas, "sucesso": True}


class JSearchJobProvider:
    id = "jsearch"
    nome = "JSearch (LinkedIn, Indeed, Glassdoor e outros)"
    tipo = "real"

    def __init__(self, config: JSearchConfig | None = None) -> None:
        self.config = config or JSearchConfig()

    def buscar(self, filtros: dict[str, Any]) -> dict[str, Any]:
        status_code, payload = consultar_jsearch_direto(
            config=self.config,
            termo=filtros.get("palavraChave"),
            area_id=filtros.get("areaId"),
            cargo=filtros.get("cargo"),
            cidade=filtros.get("cidade"),
            estado=filtros.get("estado"),
            pais=filtros.get("pais") or "Brasil",
            modalidade=filtros.get("modalidade"),
            pagina=int(filtros.get("pagina") or 1),
        )
        if status_code != 200:
            return {"vagas": [], "sucesso": False, "erro": payload.get("erro", "erro_fonte_externa")}
        return {"vagas": payload.get("vagas") or [], "sucesso": True}


def build_cache_key(filtros: dict[str, Any]) -> str:
    canonical = {
        "areaId": filtros.get("areaId") or "",
        "cargo": (filtros.get("cargo") or "").strip().lower(),
        "palavraChave": (filtros.get("palavraChave") or "").strip().lower(),
        "cidade": (filtros.get("cidade") or "").strip().lower(),
        "estado": (filtros.get("estado") or "").strip().lower(),
        "pais": (filtros.get("pais") or "Brasil").strip().lower(),
        "modalidade": filtros.get("modalidade") or "",
        "pagina": int(filtros.get("pagina") or 1),
    }
    serialized = json.dumps(canonical, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _sort_key_data_publicacao(vaga: dict[str, Any]) -> float:
    data = vaga.get("dataPublicacao")
    if not data:
        return 0.0
    try:
        return datetime.fromisoformat(f"{data}T00:00:00+00:00").timestamp()
    except ValueError:
        return 0.0


class JobAggregatorService:
    def __init__(
        self,
        providers: list[Any] | None = None,
        cache_store: JobCacheStore | None = None,
        cache_ttl_hours: int = 24,
    ) -> None:
        self.providers = providers if providers is not None else [JSearchJobProvider(), MockJobProvider()]
        self.cache_store = cache_store
        self.cache_ttl_hours = cache_ttl_hours

    def buscar(
        self,
        filtros: dict[str, Any],
        forcar_atualizacao: bool = False,
        usar_cache: bool = True,
    ) -> dict[str, Any]:
        cache_key = build_cache_key(filtros)
        if usar_cache and not forcar_atualizacao and self.cache_store is not None:
            em_cache = self.cache_store.get_valid(cache_key)
            if em_cache:
                vagas_cache = em_cache["vagas"]
                return {
                    "vagas": vagas_cache,
                    "fontesComFalha": [],
                    "codigosErro": [],
                    "usouFallback": bool(vagas_cache)
                    and all((v.get("fonte") or {}).get("tipo") == "demonstracao" for v in vagas_cache),
                    "deCache": True,
                    "consultadoEm": em_cache["consultadoEm"],
                    "statusFonteReal": "com_vagas",
                }

        execucoes: list[tuple[Any, dict[str, Any]]] = []
        for provider in self.providers:
            try:
                res = provider.buscar(filtros)
            except Exception as exc:
                res = {"sucesso": False, "vagas": [], "erro": str(exc)}
            execucoes.append((provider, res))

        fontes_com_falha: list[str] = []
        codigos_erro: list[str] = []
        execucao_real = next(((p, r) for p, r in execucoes if p.tipo == "real"), None)
        sucesso_real = any(p.tipo == "real" and r.get("sucesso") and len(r.get("vagas") or []) > 0 for p, r in execucoes)

        vagas: list[dict[str, Any]] = []
        algum_real_sucesso = False

        for provider, resultado in execucoes:
            if not resultado.get("sucesso"):
                fontes_com_falha.append(provider.nome)
                erro = resultado.get("erro")
                if erro and erro not in codigos_erro:
                    codigos_erro.append(erro)
                continue
            if provider.tipo == "demonstracao" and sucesso_real:
                continue
            if provider.tipo == "real" and len(resultado.get("vagas") or []) > 0:
                algum_real_sucesso = True
            vagas.extend(resultado.get("vagas") or [])

        vagas = [v for v in vagas if v.get("status") not in ("encerrada", "indisponivel")]
        vagas = deduplicar_vagas(vagas)
        vagas.sort(key=_sort_key_data_publicacao, reverse=True)

        existe_real = any(p.tipo == "real" for p in self.providers)
        so_demo = bool(vagas) and all((v.get("fonte") or {}).get("tipo") == "demonstracao" for v in vagas)
        usou_fallback = existe_real and so_demo

        consultado_em = now_iso()
        if usar_cache and algum_real_sucesso and self.cache_store is not None:
            self.cache_store.save(
                cache_key,
                filters=filtros,
                vagas=vagas,
                ttl_hours=self.cache_ttl_hours,
            )

        if not execucao_real:
            status_fonte_real = "sem_provider_real"
        elif not execucao_real[1].get("sucesso"):
            status_fonte_real = "falhou"
        elif len(execucao_real[1].get("vagas") or []) == 0:
            status_fonte_real = "vazia"
        else:
            status_fonte_real = "com_vagas"

        return {
            "vagas": vagas,
            "fontesComFalha": fontes_com_falha,
            "codigosErro": codigos_erro,
            "usouFallback": usou_fallback,
            "deCache": False,
            "consultadoEm": consultado_em,
            "statusFonteReal": status_fonte_real,
        }


job_aggregator_service = JobAggregatorService()
