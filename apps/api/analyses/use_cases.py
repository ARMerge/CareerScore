"""Application use cases orchestrating the career analysis pipeline, persistence, and resume editing.

Enforces ADR 0004 (strict per-user repository isolation returning 404 on cross-user access)
and ADR 0005 (anonymous analysis works statelessly without server-side persistence).
"""

from __future__ import annotations

from typing import Any

from rest_framework import status
from rest_framework.exceptions import NotFound

from candidates.repositories import CandidateRepository
from candidates.services import normalizar_candidato
from core.exceptions import CareerScoreAPIError
from core.utils import now_iso
from integrations.use_cases import executar_coleta_contexto_externo
from jobs.services.recommendations import calcular_padrao_mercado, gerar_recomendacoes
from jobs.use_cases import build_job_aggregator
from resumes.services import (
    analisar_ats,
    comparar_curriculo,
    comparar_notas_ats,
    gerar_curriculo_otimizado,
    serializar_curriculo_para_texto,
    validar_curriculo,
)

from .models import CareerAnalysis
from .repositories import AnalysisRepository
from .services import (
    calcular_benchmark,
    gerar_analise,
    gerar_sugestoes_carreira,
    simular_score,
    sugestao_para_objetivo,
)

LIMITE_HISTORICO = 12


def _computar_pipeline(
    *,
    candidato: dict[str, Any],
    texto_curriculo: str | None = None,
    motivo_texto_indisponivel: str | None = None,
    textos_certificados: dict[str, str] | None = None,
    contexto_precalculado: dict[str, Any] | None = None,
    consultar_github: bool = True,
    forcar_atualizacao_vagas: bool = False,
) -> dict[str, Any]:
    contexto = executar_coleta_contexto_externo(
        candidato,
        textos_certificados=textos_certificados,
        contexto_precalculado=contexto_precalculado,
        consultar_github=consultar_github,
    )
    analise = gerar_analise(candidato, contexto)
    sugestoes_carreira = (
        gerar_sugestoes_carreira(candidato)
        if (candidato.get("objetivoProfissional") or {}).get("modo") == "exploracao"
        else []
    )
    vagas_res = gerar_recomendacoes(
        candidato,
        forcar_atualizacao=forcar_atualizacao_vagas,
        aggregator=build_job_aggregator(),
    )
    recomendacoes = vagas_res["recomendacoes"]
    meta_vagas = {k: v for k, v in vagas_res.items() if k != "recomendacoes"}
    padrao_mercado = calcular_padrao_mercado(candidato, [r["vaga"] for r in recomendacoes])
    ats_analise = analisar_ats(
        candidato,
        texto_curriculo=texto_curriculo,
        motivo_texto_indisponivel=motivo_texto_indisponivel,
    )
    curriculo_otimizado = gerar_curriculo_otimizado(candidato, contexto)
    return {
        "candidato": candidato,
        "analise": analise,
        "contexto_externo": contexto,
        "ats_analise": ats_analise,
        "curriculo_otimizado": curriculo_otimizado,
        "recomendacoes": recomendacoes,
        "padrao_mercado": padrao_mercado,
        "meta_vagas": meta_vagas,
        "sugestoes_carreira": sugestoes_carreira,
    }


def executar_analise_completa(
    *,
    owner_id: str | None,
    candidato_raw: dict[str, Any] | None = None,
    candidato_id: Any = None,
    texto_curriculo: str | None = None,
    motivo_texto_indisponivel: str | None = None,
    textos_certificados: dict[str, str] | None = None,
    contexto_precalculado: dict[str, Any] | None = None,
    consultar_github: bool = True,
    forcar_atualizacao_vagas: bool = False,
) -> tuple[CareerAnalysis | dict[str, Any], bool]:
    """Run the full analysis pipeline.

    - Authenticated (`owner_id` set): persists the record via AnalysisRepository and returns `(record, True)`.
    - Anonymous (`owner_id` is None): computes everything without persisting anything (ADR 0005) and returns `(payload, False)`.
    """
    candidate_obj = None
    if candidato_id:
        if not owner_id:
            raise CareerScoreAPIError(
                erro="nao_autenticado",
                mensagem="Autenticação necessária para referenciar um perfil salvo.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        candidate_obj = CandidateRepository.get_for_owner(owner_id=owner_id, candidate_id=candidato_id)
        if candidate_obj is None:
            raise NotFound("Perfil de candidato não encontrado.")
        candidato = normalizar_candidato(candidato_raw or candidate_obj.payload)
    else:
        candidato = normalizar_candidato(candidato_raw or {})

    resultado = _computar_pipeline(
        candidato=candidato,
        texto_curriculo=texto_curriculo,
        motivo_texto_indisponivel=motivo_texto_indisponivel,
        textos_certificados=textos_certificados,
        contexto_precalculado=contexto_precalculado,
        consultar_github=consultar_github,
        forcar_atualizacao_vagas=forcar_atualizacao_vagas,
    )

    if not owner_id:
        return (
            {
                "id": None,
                "idAnalise": resultado["analise"]["idAnalise"],
                "persistido": False,
                "candidatoId": None,
                "candidato": resultado["candidato"],
                "analise": resultado["analise"],
                "recomendacoes": resultado["recomendacoes"],
                "contextoExterno": resultado["contexto_externo"],
                "atsAnalise": resultado["ats_analise"],
                "curriculoOtimizado": resultado["curriculo_otimizado"],
                "curriculoEditado": False,
                "padraoMercado": resultado["padrao_mercado"],
                "metaVagas": resultado["meta_vagas"],
                "sugestoesCarreira": resultado["sugestoes_carreira"],
                "tarefasConcluidas": {},
                "criadoEm": now_iso(),
            },
            False,
        )

    record = AnalysisRepository.create_for_owner(
        owner_id=owner_id,
        candidate_obj=candidate_obj,
        candidato=resultado["candidato"],
        analise=resultado["analise"],
        contexto_externo=resultado["contexto_externo"],
        ats_analise=resultado["ats_analise"],
        curriculo_otimizado=resultado["curriculo_otimizado"],
        recomendacoes=resultado["recomendacoes"],
        padrao_mercado=resultado["padrao_mercado"],
        meta_vagas=resultado["meta_vagas"],
        sugestoes_carreira=resultado["sugestoes_carreira"],
    )
    return record, True


def listar_analises(*, owner_id: str, limit: int = 50) -> list[CareerAnalysis]:
    return AnalysisRepository.list_for_owner(owner_id=owner_id, limit=limit)


def obter_analise(*, owner_id: str, analysis_id: str) -> CareerAnalysis:
    record = AnalysisRepository.get_for_owner(owner_id=owner_id, analysis_id=analysis_id)
    if record is None:
        raise NotFound("Análise não encontrada.")
    return record


def reanalisar_carreira(
    *,
    owner_id: str,
    analysis_id: str,
    sugestao_id: str | None = None,
    texto_curriculo: str | None = None,
    motivo_texto_indisponivel: str | None = None,
    consultar_github: bool = True,
    forcar_atualizacao_vagas: bool = False,
) -> CareerAnalysis:
    original = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
    candidato = normalizar_candidato(original.candidate_snapshot)

    if sugestao_id:
        sugestoes = original.sugestoes_carreira or gerar_sugestoes_carreira(candidato)
        escolhida = next((s for s in sugestoes if s.get("id") == sugestao_id), None)
        if not escolhida:
            raise CareerScoreAPIError(
                erro="sugestao_nao_encontrada",
                mensagem=f"Sugestão de carreira '{sugestao_id}' não encontrada para esta análise.",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        candidato = sugestao_para_objetivo(candidato, escolhida)

    resultado = _computar_pipeline(
        candidato=candidato,
        texto_curriculo=texto_curriculo,
        motivo_texto_indisponivel=motivo_texto_indisponivel,
        consultar_github=consultar_github,
        forcar_atualizacao_vagas=forcar_atualizacao_vagas,
    )
    return AnalysisRepository.create_for_owner(
        owner_id=owner_id,
        candidate_obj=original.candidate,
        candidato=resultado["candidato"],
        analise=resultado["analise"],
        contexto_externo=resultado["contexto_externo"],
        ats_analise=resultado["ats_analise"],
        curriculo_otimizado=resultado["curriculo_otimizado"],
        recomendacoes=resultado["recomendacoes"],
        padrao_mercado=resultado["padrao_mercado"],
        meta_vagas=resultado["meta_vagas"],
        sugestoes_carreira=resultado["sugestoes_carreira"],
    )


def atualizar_vagas_da_analise(*, owner_id: str, analysis_id: str) -> dict[str, Any]:
    record = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
    candidato = normalizar_candidato(record.candidate_snapshot)
    vagas_res = gerar_recomendacoes(
        candidato,
        forcar_atualizacao=True,
        aggregator=build_job_aggregator(),
    )
    recomendacoes = vagas_res["recomendacoes"]
    meta_vagas = {k: v for k, v in vagas_res.items() if k != "recomendacoes"}
    padrao_mercado = calcular_padrao_mercado(candidato, [r["vaga"] for r in recomendacoes])

    AnalysisRepository.update_jobs(
        record,
        recomendacoes=recomendacoes,
        meta_vagas=meta_vagas,
        padrao_mercado=padrao_mercado,
    )
    return {
        "recomendacoes": recomendacoes,
        "padraoMercado": padrao_mercado,
        "metaVagas": meta_vagas,
    }


def alternar_tarefa_plano_acao(
    *,
    owner_id: str,
    analysis_id: str,
    id_plano: str,
    concluida: bool,
) -> dict[str, Any]:
    record = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
    plano_ids = {t.get("idPlano") for t in ((record.analise or {}).get("planoAcao") or [])}
    if id_plano not in plano_ids:
        raise CareerScoreAPIError(
            erro="tarefa_nao_encontrada",
            mensagem=f"Tarefa '{id_plano}' não encontrada no plano de ação desta análise.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    concluidas = dict(record.tarefas_concluidas or {})
    concluidas[id_plano] = concluida
    AnalysisRepository.update_action_plan(record, tarefas_concluidas=concluidas)
    total_concluidas = sum(1 for v in concluidas.values() if v)
    return {
        "idAnalise": record.analysis_code,
        "tarefasConcluidas": concluidas,
        "totalConcluidas": total_concluidas,
        "totalTarefas": len(plano_ids),
    }


def obter_benchmark_da_analise(*, owner_id: str, analysis_id: str) -> dict[str, Any]:
    record = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
    return calcular_benchmark(record.analise, record.area_nome)


def executar_simulacao_score(
    candidato_raw: dict[str, Any],
    *,
    react: bool = False,
    evidencia: bool = False,
    curriculo: bool = True,
    competencia_extra: str = "",
    competencias_extras: list[str] | None = None,
    score_atual: int | None = None,
    contexto: dict[str, Any] | None = None,
) -> dict[str, Any]:
    candidato = normalizar_candidato(candidato_raw)
    return simular_score(
        candidato,
        react=react,
        evidencia=evidencia,
        curriculo=curriculo,
        competencia_extra=competencia_extra,
        competencias_extras=competencias_extras or [],
        score_atual=score_atual,
        contexto=contexto,
    )


def executar_sugestoes_carreira(candidato_raw: dict[str, Any]) -> dict[str, Any]:
    candidato = normalizar_candidato(candidato_raw)
    return {"sugestoesCarreira": gerar_sugestoes_carreira(candidato)}


def obter_curriculo_da_analise(*, owner_id: str, analysis_id: str) -> dict[str, Any]:
    record = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
    atual = record.curriculo_editado if record.curriculo_editado is not None else record.curriculo_otimizado
    validacao = validar_curriculo(atual) if atual else {"valido": False, "totalProblemas": 0, "erros": {}}
    return {
        "curriculo": atual,
        "original": record.curriculo_otimizado,
        "foiEditado": record.curriculo_editado is not None,
        "validacao": validacao,
    }


def salvar_edicao_curriculo_da_analise(
    *,
    owner_id: str,
    analysis_id: str,
    body: Any,
) -> dict[str, Any]:
    record = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
    curriculo = body.get("curriculo") if isinstance(body, dict) and isinstance(body.get("curriculo"), dict) else body
    if not isinstance(curriculo, dict):
        raise CareerScoreAPIError(
            erro="curriculo_invalido",
            mensagem="Envie um objeto JSON de currículo válido.",
        )
    AnalysisRepository.update_edited_resume(record, curriculo_editado=curriculo)

    candidato = normalizar_candidato(record.candidate_snapshot)
    texto = serializar_curriculo_para_texto(curriculo)
    ats_otimizado = analisar_ats(candidato, texto_curriculo=texto)
    validacao = validar_curriculo(curriculo)
    return {
        "curriculo": curriculo,
        "foiEditado": True,
        "validacao": validacao,
        "atsOtimizado": ats_otimizado,
    }


def restaurar_curriculo_da_analise(*, owner_id: str, analysis_id: str) -> dict[str, Any]:
    record = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
    AnalysisRepository.update_edited_resume(record, curriculo_editado=None)
    return {
        "curriculo": record.curriculo_otimizado,
        "foiEditado": False,
        "validacao": validar_curriculo(record.curriculo_otimizado or {}),
    }


def comparar_curriculo_da_analise(*, owner_id: str, analysis_id: str) -> dict[str, Any]:
    record = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
    candidato = normalizar_candidato(record.candidate_snapshot)
    gerado = record.curriculo_otimizado
    atual = record.curriculo_editado if record.curriculo_editado is not None else gerado
    if not gerado:
        raise CareerScoreAPIError(
            erro="curriculo_indisponivel",
            mensagem="Currículo otimizado não disponível para esta análise.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    comparacao = comparar_curriculo(candidato, gerado)
    texto_atual = serializar_curriculo_para_texto(atual)
    ats_otimizado = analisar_ats(candidato, texto_curriculo=texto_atual)
    payload: dict[str, Any] = {
        "comparacao": comparacao,
        "atsOriginal": record.ats_analise,
        "atsOtimizado": ats_otimizado,
    }
    if record.ats_analise:
        payload["comparacaoNotasAts"] = comparar_notas_ats(record.ats_analise, ats_otimizado)
    return payload


def listar_historico_score(
    *,
    owner_id: str,
    candidate_id: str | None = None,
) -> list[CareerAnalysis]:
    return AnalysisRepository.list_history_for_owner(
        owner_id=owner_id,
        candidate_id=candidate_id,
        limit=LIMITE_HISTORICO,
    )
