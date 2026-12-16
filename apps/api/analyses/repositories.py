"""Repository for CareerAnalysis persistence with strict per-user isolation (ADR 0004)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from candidates.models import CandidateProfile

from .models import CareerAnalysis


def _require_owner_id(owner_id: str) -> str:
    cleaned = (owner_id or "").strip()
    if not cleaned:
        raise ValueError("owner_id é obrigatório para operações em análises de carreira.")
    return cleaned


class AnalysisRepository:
    """Exclusive ORM access layer for CareerAnalysis records."""

    @staticmethod
    def list_for_owner(*, owner_id: str, limit: int = 50) -> list[CareerAnalysis]:
        uid = _require_owner_id(owner_id)
        return list(CareerAnalysis.objects.filter(owner_id=uid)[:limit])

    @staticmethod
    def get_for_owner(*, owner_id: str, analysis_id: str) -> CareerAnalysis | None:
        uid = _require_owner_id(owner_id)
        qs = CareerAnalysis.objects.filter(owner_id=uid)
        try:
            UUID(str(analysis_id))
            found = qs.filter(pk=analysis_id).first()
            if found is not None:
                return found
        except (ValueError, TypeError):
            pass
        return qs.filter(analysis_code=analysis_id).first()

    @staticmethod
    def list_history_for_owner(
        *,
        owner_id: str,
        candidate_id: str | None = None,
        limit: int = 12,
    ) -> list[CareerAnalysis]:
        uid = _require_owner_id(owner_id)
        qs = CareerAnalysis.objects.filter(owner_id=uid)
        if candidate_id:
            try:
                UUID(str(candidate_id))
            except (ValueError, TypeError):
                return []
            qs = qs.filter(candidate_id=candidate_id)
        ultimos = list(qs.order_by("-created_at")[:limit])
        ultimos.reverse()
        return ultimos

    @staticmethod
    def create_for_owner(
        *,
        owner_id: str,
        candidate_obj: CandidateProfile | None,
        candidato: dict[str, Any],
        analise: dict[str, Any],
        contexto_externo: dict[str, Any],
        ats_analise: dict[str, Any] | None,
        curriculo_otimizado: dict[str, Any] | None,
        recomendacoes: list[dict[str, Any]],
        padrao_mercado: list[dict[str, Any]],
        meta_vagas: dict[str, Any],
        sugestoes_carreira: list[dict[str, Any]],
    ) -> CareerAnalysis:
        uid = _require_owner_id(owner_id)
        return CareerAnalysis.objects.create(
            analysis_code=analise["idAnalise"],
            owner_id=uid,
            candidate=candidate_obj,
            candidate_snapshot=candidato,
            nome_candidato=candidato.get("nome", ""),
            area_nome=(candidato.get("areaInteresse") or {}).get("nome", ""),
            score_empregabilidade=analise["scoreEmpregabilidade"],
            versao_score=analise.get("versaoScore", "v2"),
            analise=analise,
            contexto_externo=contexto_externo,
            ats_analise=ats_analise,
            curriculo_otimizado=curriculo_otimizado,
            recomendacoes=recomendacoes,
            padrao_mercado=padrao_mercado,
            meta_vagas=meta_vagas,
            sugestoes_carreira=sugestoes_carreira,
            tarefas_concluidas={},
        )

    @staticmethod
    def update_jobs(
        instance: CareerAnalysis,
        *,
        recomendacoes: list[dict[str, Any]],
        meta_vagas: dict[str, Any],
        padrao_mercado: list[dict[str, Any]],
    ) -> CareerAnalysis:
        instance.recomendacoes = recomendacoes
        instance.meta_vagas = meta_vagas
        instance.padrao_mercado = padrao_mercado
        instance.save(update_fields=["recomendacoes", "meta_vagas", "padrao_mercado", "updated_at"])
        return instance

    @staticmethod
    def update_action_plan(
        instance: CareerAnalysis,
        *,
        tarefas_concluidas: dict[str, bool],
    ) -> CareerAnalysis:
        instance.tarefas_concluidas = tarefas_concluidas
        instance.save(update_fields=["tarefas_concluidas", "updated_at"])
        return instance

    @staticmethod
    def update_edited_resume(
        instance: CareerAnalysis,
        *,
        curriculo_editado: dict[str, Any] | None,
    ) -> CareerAnalysis:
        instance.curriculo_editado = curriculo_editado
        instance.save(update_fields=["curriculo_editado", "updated_at"])
        return instance
