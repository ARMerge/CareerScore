"""Application use cases wiring Django settings into framework-free integration services."""

from __future__ import annotations

from typing import Any

from django.conf import settings

from .services import analisar_github, coletar_contexto_externo, detectar_competencias_em_texto


def executar_analise_github(url: str) -> dict[str, Any]:
    return analisar_github(
        url,
        github_token=getattr(settings, "GITHUB_API_TOKEN", ""),
        timeout_seconds=int(getattr(settings, "GITHUB_TIMEOUT_SECONDS", 8)),
    )


def executar_coleta_contexto_externo(
    candidato: dict[str, Any],
    *,
    textos_certificados: dict[str, str] | None = None,
    contexto_precalculado: dict[str, Any] | None = None,
    consultar_github: bool = True,
) -> dict[str, Any]:
    return coletar_contexto_externo(
        candidato,
        textos_certificados=textos_certificados,
        contexto_precalculado=contexto_precalculado,
        consultar_github=consultar_github,
        github_token=getattr(settings, "GITHUB_API_TOKEN", ""),
        timeout_seconds=int(getattr(settings, "GITHUB_TIMEOUT_SECONDS", 8)),
    )


def executar_deteccao_certificados(
    *,
    texto: str = "",
    textos_por_certificado: dict[str, str] | None = None,
) -> dict[str, Any]:
    if textos_por_certificado:
        por_cert = {
            cert_id: detectar_competencias_em_texto(txt)
            for cert_id, txt in textos_por_certificado.items()
        }
        return {"competenciasPorCertificado": por_cert}
    return {"competencias": detectar_competencias_em_texto(texto)}
