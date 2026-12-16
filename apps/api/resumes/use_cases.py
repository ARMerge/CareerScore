"""Application use cases for stateless ATS analysis, resume generation, comparison, and validation."""

from __future__ import annotations

from typing import Any

from candidates.services import normalizar_candidato

from .services import (
    analisar_ats,
    comparar_curriculo,
    comparar_notas_ats,
    gerar_curriculo_otimizado,
    serializar_curriculo_para_texto,
    validar_curriculo,
)


def executar_analise_ats(
    candidato_raw: dict[str, Any],
    *,
    texto_curriculo: str | None = None,
    motivo_texto_indisponivel: str | None = None,
) -> dict[str, Any]:
    candidato = normalizar_candidato(candidato_raw)
    return analisar_ats(
        candidato=candidato,
        texto_curriculo=texto_curriculo,
        motivo_texto_indisponivel=motivo_texto_indisponivel,
    )


def executar_geracao_curriculo(
    candidato_raw: dict[str, Any],
    *,
    contexto_externo: dict[str, Any] | None = None,
) -> dict[str, Any]:
    candidato = normalizar_candidato(candidato_raw)
    return gerar_curriculo_otimizado(candidato, contexto_externo)


def executar_validacao_curriculo(curriculo: dict[str, Any]) -> dict[str, Any]:
    return validar_curriculo(curriculo)


def executar_comparacao_curriculo(
    candidato_raw: dict[str, Any],
    *,
    curriculo_otimizado: dict[str, Any],
    ats_original: dict[str, Any] | None = None,
) -> dict[str, Any]:
    candidato = normalizar_candidato(candidato_raw)
    comparacao = comparar_curriculo(candidato, curriculo_otimizado)
    texto_otim = serializar_curriculo_para_texto(curriculo_otimizado)
    ats_otimizado = analisar_ats(candidato, texto_curriculo=texto_otim)

    payload: dict[str, Any] = {
        "comparacao": comparacao,
        "atsOtimizado": ats_otimizado,
    }
    if ats_original:
        payload["comparacaoNotasAts"] = comparar_notas_ats(ats_original, ats_otimizado)
    return payload
