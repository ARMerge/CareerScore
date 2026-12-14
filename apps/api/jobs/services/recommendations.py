"""Job recommendation orchestrator and market pattern analysis.

Mirrors vagaRecomendacaoService.ts and marketPatternService.ts.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from candidates.services import modalidade_preferida_ativa, termo_busca_contrato_inferido
from core.utils import js_round, normalizar_texto
from references.services import resolver_area_do_candidato

from .compatibility import calcular_compatibilidade
from .normalizers import candidato_elegivel_para_publico
from .providers import JobAggregatorService, job_aggregator_service

DIAS_MAXIMOS_VAGA_RECENTE = 45
TERMO_EXPLORACAO_PADRAO = "primeiro emprego assistente auxiliar estágio"


def _vaga_recente(vaga: dict[str, Any], referencia: datetime | None = None) -> bool:
    data_pub = vaga.get("dataPublicacao")
    if not data_pub:
        return True
    try:
        pub_dt = datetime.fromisoformat(f"{data_pub}T00:00:00+00:00")
    except ValueError:
        return True
    agora = referencia or datetime.now(timezone.utc)
    dias = (agora - pub_dt).total_seconds() / 86400
    return 0 <= dias <= DIAS_MAXIMOS_VAGA_RECENTE


def _modalidade_unica(modalidades: list[str]) -> str | None:
    return modalidades[0] if len(modalidades) == 1 else None


def construir_busca_objetivo(candidato: dict[str, Any]) -> dict[str, Any]:
    area = resolver_area_do_candidato(candidato)
    base = {
        "areaId": area["id"] if area else None,
        "cidade": (candidato.get("cidade") or "").strip() or None,
        "estado": (candidato.get("estado") or "").strip() or None,
        "pais": "Brasil",
    }
    objetivo = candidato.get("objetivoProfissional") or {}
    opcoes = objetivo.get("opcoes") or []

    if objetivo.get("modo") == "definido" and opcoes:
        principal = opcoes[0]
        return {
            "filtros": {
                **base,
                "cargo": (principal.get("cargoOuArea") or "").strip() or None,
                "palavraChave": termo_busca_contrato_inferido(principal.get("nivelAlvo")),
                "modalidade": _modalidade_unica(principal.get("modalidadesAceitas") or []),
            },
            "objetivoOrigem": principal.get("cargoOuArea"),
            "buscaAmpla": False,
        }

    if objetivo.get("modo") == "exploracao":
        return {
            "filtros": {
                **base,
                "cargo": None,
                "palavraChave": TERMO_EXPLORACAO_PADRAO,
                "modalidade": _modalidade_unica(candidato.get("modalidadesPreferidas") or []),
            },
            "objetivoOrigem": f"Exploração profissional — {area['nome']}" if area else "Exploração profissional",
            "buscaAmpla": True,
        }

    exps = candidato.get("experiencias") or []
    exp_atual = next((e for e in exps if e.get("empregoAtual") and (e.get("cargo") or "").strip()), None)
    exp_cargo = exp_atual or next((e for e in exps if (e.get("cargo") or "").strip()), None)
    cargo = (exp_cargo.get("cargo") or "").strip() or None if exp_cargo else None
    return {
        "filtros": {
            **base,
            "cargo": cargo,
            "modalidade": _modalidade_unica(candidato.get("modalidadesPreferidas") or []),
        },
        "objetivoOrigem": cargo,
        "buscaAmpla": False,
    }


def _aderencia_conhecimentos(candidato: dict[str, Any], vaga: dict[str, Any]) -> int:
    conhecimentos = [c.get("nome", "") for c in (candidato.get("competencias") or []) if c.get("nome")]
    if not conhecimentos:
        return 0
    texto_vaga = " ".join(
        [
            vaga.get("titulo", ""),
            vaga.get("descricao", ""),
            *[r.get("nome", "") for r in (vaga.get("requisitosObrigatorios") or [])],
            *[r.get("nome", "") for r in (vaga.get("requisitosDesejaveis") or [])],
        ]
    ).lower()
    return sum(1 for c in conhecimentos if c.lower() in texto_vaga)


def _distribuicao_faixas(recomendacoes: list[dict[str, Any]]) -> dict[str, int]:
    dist = {"alta80": 0, "media60a79": 0, "entrada40a59": 0, "preparacaoAbaixo40": 0}
    for item in recomendacoes:
        nota = item["compatibilidade"]["compatibilidadeGeral"]
        if nota >= 80:
            dist["alta80"] += 1
        elif nota >= 60:
            dist["media60a79"] += 1
        elif nota >= 40:
            dist["entrada40a59"] += 1
        else:
            dist["preparacaoAbaixo40"] += 1
    return dist


def _pub_timestamp(vaga: dict[str, Any]) -> float:
    data = vaga.get("dataPublicacao")
    if not data:
        return 0.0
    try:
        return datetime.fromisoformat(f"{data}T00:00:00+00:00").timestamp()
    except ValueError:
        return 0.0


def gerar_recomendacoes(
    candidato: dict[str, Any],
    *,
    forcar_atualizacao: bool = False,
    usar_cache: bool = True,
    aggregator: JobAggregatorService | None = None,
    referencia_data: datetime | None = None,
) -> dict[str, Any]:
    busca = construir_busca_objetivo(candidato)
    svc = aggregator or job_aggregator_service
    resultado = svc.buscar(busca["filtros"], forcar_atualizacao=forcar_atualizacao, usar_cache=usar_cache)

    elegiveis_publico = [v for v in resultado["vagas"] if candidato_elegivel_para_publico(candidato, v)]
    mod_preferida = modalidade_preferida_ativa(candidato)

    avaliadas = []
    for vaga in elegiveis_publico:
        comp = calcular_compatibilidade(candidato, vaga)
        if busca["buscaAmpla"]:
            comp = {
                **comp,
                "confiabilidade": {
                    **comp["confiabilidade"],
                    "percentual": js_round(comp["confiabilidade"]["percentual"] * 0.85),
                    "resumo": "Busca ampla sem objetivo definido; a confiança da recomendação é menor.",
                },
            }
        avaliadas.append(
            {
                "vaga": vaga,
                "compatibilidade": comp,
                "objetivoOrigem": busca["objetivoOrigem"],
                "buscaAmpla": busca["buscaAmpla"],
            }
        )

    elegiveis_sen = [
        item
        for item in avaliadas
        if not any(imp["motivo"] == "senioridade_incompativel" for imp in item["compatibilidade"]["impeditivos"])
    ]
    recentes = [item for item in elegiveis_sen if _vaga_recente(item["vaga"], referencia=referencia_data)]
    recomendacoes = [item for item in recentes if len(item["compatibilidade"]["impeditivos"]) == 0]

    recomendacoes.sort(
        key=lambda item: (
            item["compatibilidade"]["compatibilidadeGeral"],
            1 if item["vaga"].get("modalidade") == mod_preferida else 0,
            _pub_timestamp(item["vaga"]),
            item["compatibilidade"]["confiabilidade"]["percentual"],
            _aderencia_conhecimentos(candidato, item["vaga"]),
        ),
        reverse=True,
    )

    return {
        "recomendacoes": recomendacoes,
        "fontesComFalha": resultado["fontesComFalha"],
        "codigosErro": resultado["codigosErro"],
        "usouFallback": resultado["usouFallback"],
        "deCache": resultado["deCache"],
        "consultadoEm": resultado["consultadoEm"],
        "totalVagasRetornadas": len(resultado["vagas"]),
        "totalVagasEncontradas": len(elegiveis_sen),
        "totalVagasRecentes": len(recentes),
        "totalVagasElegiveis": len(recomendacoes),
        "distribuicaoFaixas": _distribuicao_faixas(recomendacoes),
        "statusFonteReal": resultado["statusFonteReal"],
    }


def calcular_padrao_mercado(candidato: dict[str, Any], vagas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    area_cand = resolver_area_do_candidato(candidato)
    vagas_area = [v for v in vagas if v.get("areaId") == area_cand["id"]] if area_cand else []
    pool = vagas_area if len(vagas_area) >= 3 else vagas
    if not pool:
        return []

    contagem: dict[str, int] = {}
    for vaga in pool:
        for req in [*(vaga.get("requisitosObrigatorios") or []), *(vaga.get("requisitosDesejaveis") or [])]:
            nome = req.get("nome")
            if nome:
                contagem[nome] = contagem.get(nome, 0) + 1

    nomes_cand = [
        normalizar_texto(n)
        for n in [
            *[c.get("nome", "") for c in (candidato.get("competencias") or [])],
            *[c.get("titulo", "") for c in (candidato.get("certificados") or [])],
            *[i.get("nome", "") for i in (candidato.get("idiomas") or [])],
        ]
        if n
    ]

    itens = []
    for comp, ocorrencias in contagem.items():
        comp_norm = normalizar_texto(comp)
        possui = any(comp_norm in n or n in comp_norm for n in nomes_cand)
        itens.append(
            {
                "competencia": comp,
                "frequenciaPercentual": js_round((ocorrencias / len(pool)) * 100),
                "candidatoPossui": possui,
            }
        )
    itens.sort(key=lambda item: item["frequenciaPercentual"], reverse=True)
    return itens[:10]
