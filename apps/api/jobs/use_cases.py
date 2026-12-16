"""Application use cases wiring settings and JobSearchCacheRepository into job services."""

from __future__ import annotations

from typing import Any

from django.conf import settings

from candidates.services import normalizar_candidato

from .repositories import JobSearchCacheRepository
from .services.compatibility import calcular_compatibilidade
from .services.providers import (
    DEFAULT_JSEARCH_ENDPOINT,
    JobAggregatorService,
    JSearchConfig,
    JSearchJobProvider,
    MockJobProvider,
    consultar_jsearch_direto,
)
from .services.recommendations import calcular_padrao_mercado, gerar_recomendacoes


def build_jsearch_config() -> JSearchConfig:
    return JSearchConfig(
        api_key=getattr(settings, "JSEARCH_API_KEY", "").strip(),
        endpoint=getattr(settings, "JSEARCH_ENDPOINT", DEFAULT_JSEARCH_ENDPOINT),
        timeout_seconds=int(getattr(settings, "JSEARCH_TIMEOUT_SECONDS", 8)),
        cache_ttl_hours=int(getattr(settings, "JSEARCH_CACHE_TTL_HOURS", 24)),
    )


def build_job_aggregator() -> JobAggregatorService:
    cfg = build_jsearch_config()
    return JobAggregatorService(
        providers=[JSearchJobProvider(config=cfg), MockJobProvider()],
        cache_store=JobSearchCacheRepository(),
        cache_ttl_hours=cfg.cache_ttl_hours,
    )


def executar_proxy_vagas(
    *,
    termo: str | None = None,
    area_id: str | None = None,
    cargo: str | None = None,
    cidade: str | None = None,
    estado: str | None = None,
    pais: str | None = "Brasil",
    modalidade: str | None = None,
    pagina: int = 1,
) -> tuple[int, dict[str, Any]]:
    return consultar_jsearch_direto(
        config=build_jsearch_config(),
        termo=termo,
        area_id=area_id,
        cargo=cargo,
        cidade=cidade,
        estado=estado,
        pais=pais,
        modalidade=modalidade,
        pagina=pagina,
    )


def executar_recomendacoes_vagas(
    candidato_raw: dict[str, Any],
    *,
    forcar_atualizacao: bool = False,
) -> dict[str, Any]:
    candidato = normalizar_candidato(candidato_raw)
    resultado = gerar_recomendacoes(
        candidato,
        forcar_atualizacao=forcar_atualizacao,
        aggregator=build_job_aggregator(),
    )
    padrao = calcular_padrao_mercado(candidato, [r["vaga"] for r in resultado["recomendacoes"]])
    meta = {k: v for k, v in resultado.items() if k != "recomendacoes"}
    return {
        "recomendacoes": resultado["recomendacoes"],
        "padraoMercado": padrao,
        "metaVagas": meta,
    }


def executar_compatibilidade_vagas(
    candidato_raw: dict[str, Any],
    *,
    vaga: dict[str, Any] | None = None,
    vagas: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    candidato = normalizar_candidato(candidato_raw)
    if vaga is not None:
        return calcular_compatibilidade(candidato, vaga)
    resultados = [calcular_compatibilidade(candidato, item) for item in (vagas or [])]
    return {"resultados": resultados}
