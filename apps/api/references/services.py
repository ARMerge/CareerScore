"""Reference lookup services mirroring areaMatchService, areaBridgeService, recursosEstudo, plataformasPorArea."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from core.enums import NomeArea
from core.utils import normalizar_texto

from .data import (
    AREAS_PROFISSIONAIS,
    COMPETENCIAS_REFERENCIA_POR_AREA,
    COMPETENCIAS_REFERENCIA_VAGAS,
    FAIXAS_COMPATIBILIDADE,
    PLATAFORMAS_GERAIS,
    PLATAFORMAS_POR_AREA_ID,
    RECURSOS_ESTUDO_DICIONARIO,
)

_AREAS_POR_ID: dict[str, dict[str, Any]] = {area["id"]: area for area in AREAS_PROFISSIONAIS}
_AREAS_POR_SLUG: dict[str, dict[str, Any]] = {area["slug"]: area for area in AREAS_PROFISSIONAIS}

_MAPA_NOME_AREA_PARA_ID: dict[str, str] = {
    NomeArea.TECNOLOGIA_DADOS.value: "tecnologia",
    NomeArea.SAUDE.value: "saude",
    NomeArea.GESTAO_NEGOCIOS.value: "administracao",
    NomeArea.ENGENHARIA.value: "engenharia",
    NomeArea.COMERCIO_ATENDIMENTO.value: "atendimento",
}


def obter_area_por_id(area_id: str | None) -> dict[str, Any] | None:
    if not area_id:
        return None
    return _AREAS_POR_ID.get(area_id)


def obter_area_por_slug(slug: str | None) -> dict[str, Any] | None:
    if not slug:
        return None
    return _AREAS_POR_SLUG.get(slug)


def encontrar_area_por_texto(texto: str | None) -> dict[str, Any] | None:
    alvo = normalizar_texto((texto or "").strip())
    if not alvo:
        return None

    for area in AREAS_PROFISSIONAIS:
        if normalizar_texto(area["nome"]) == alvo or any(
            normalizar_texto(s) == alvo for s in area.get("sinonimos", [])
        ):
            return area

    alvo_tokens = alvo.split()
    for area in AREAS_PROFISSIONAIS:
        candidatos = [area["nome"], *area.get("sinonimos", []), *area.get("palavrasRelacionadas", [])]
        for candidato in candidatos:
            norm = normalizar_texto(candidato)
            if len(norm) <= 2:
                if norm in alvo_tokens:
                    return area
            elif norm in alvo or alvo in norm:
                return area
    return None


def obter_subareas(area_id: str) -> list[dict[str, Any]]:
    return [area for area in AREAS_PROFISSIONAIS if area.get("categoriaPaiId") == area_id]


def resolver_area_do_candidato(candidato: dict[str, Any]) -> dict[str, Any] | None:
    area_interesse = candidato.get("areaInteresse") or {}
    nome = area_interesse.get("nome") or ""
    nome_personalizado = area_interesse.get("nomePersonalizado") or ""

    objetivo = candidato.get("objetivoProfissional") or {}
    opcoes = objetivo.get("opcoes") or []
    cargo_objetivo = opcoes[0].get("cargoOuArea", "") if objetivo.get("modo") == "definido" and opcoes else ""

    if re.search(r"\brh\b|recursos humanos|departamento pessoal", cargo_objetivo, flags=re.IGNORECASE):
        return obter_area_por_id("recursos-humanos")

    if cargo_objetivo:
        area_do_objetivo = encontrar_area_por_texto(cargo_objetivo)
        if area_do_objetivo:
            return area_do_objetivo

    if nome == NomeArea.OUTRO.value:
        return encontrar_area_por_texto(nome_personalizado) if nome_personalizado else None

    mapped_id = _MAPA_NOME_AREA_PARA_ID.get(nome)
    return obter_area_por_id(mapped_id) if mapped_id else None


def competencias_referencia_da_area(nome_area: str | None) -> list[str]:
    if not nome_area:
        return []
    return list(COMPETENCIAS_REFERENCIA_POR_AREA.get(nome_area, []))


def competencias_vagas_da_area(area_id: str | None = None) -> list[dict[str, Any]]:
    if not area_id:
        return list(COMPETENCIAS_REFERENCIA_VAGAS)
    return [
        comp
        for comp in COMPETENCIAS_REFERENCIA_VAGAS
        if not comp.get("areasRelacionadas") or area_id in comp["areasRelacionadas"]
    ]


def obter_plataformas_recomendadas(area_id: str | None = None) -> list[dict[str, str]]:
    especificas = PLATAFORMAS_POR_AREA_ID.get(area_id, []) if area_id else []
    return [*especificas, *PLATAFORMAS_GERAIS]


def obter_recursos_estudo(competencias: list[str]) -> list[dict[str, str]]:
    recursos: list[dict[str, str]] = []
    for comp in competencias:
        chave = comp.strip().lower()
        if not chave:
            continue
        encontrado = RECURSOS_ESTUDO_DICIONARIO.get(chave)
        if encontrado:
            recursos.append({"competencia": comp, **encontrado})
        else:
            recursos.append(
                {
                    "competencia": comp,
                    "descricao": "Roteiro de estudo estruturado e gratuito para começar do zero.",
                    "url": f"https://roadmap.sh/search?q={quote(comp)}",
                }
            )
    return recursos


def classificar_faixa_compatibilidade(percentual: float) -> str:
    for faixa in FAIXAS_COMPATIBILIDADE:
        if faixa["min"] <= percentual <= faixa["max"]:
            return faixa["chave"]
    return "preparo"
