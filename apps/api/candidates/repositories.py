"""Repository for CandidateProfile persistence with strict per-user isolation (ADR 0004)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from .models import CandidateProfile


def _require_owner_id(owner_id: str) -> str:
    cleaned = (owner_id or "").strip()
    if not cleaned:
        raise ValueError("owner_id é obrigatório para operações em dados de candidato.")
    return cleaned


class CandidateRepository:
    """Exclusive ORM access layer for CandidateProfile records."""

    @staticmethod
    def list_for_owner(*, owner_id: str, is_draft: bool | None = None) -> list[CandidateProfile]:
        uid = _require_owner_id(owner_id)
        qs = CandidateProfile.objects.filter(owner_id=uid)
        if is_draft is not None:
            qs = qs.filter(is_draft=is_draft)
        return list(qs)

    @staticmethod
    def get_for_owner(*, owner_id: str, candidate_id: str | UUID) -> CandidateProfile | None:
        uid = _require_owner_id(owner_id)
        try:
            UUID(str(candidate_id))
        except (ValueError, TypeError):
            return None
        return CandidateProfile.objects.filter(owner_id=uid, pk=candidate_id).first()

    @staticmethod
    def create_for_owner(
        *,
        owner_id: str,
        is_draft: bool,
        payload: dict[str, Any],
    ) -> CandidateProfile:
        uid = _require_owner_id(owner_id)
        return CandidateProfile.objects.create(
            owner_id=uid,
            is_draft=is_draft,
            nome=payload.get("nome", ""),
            email=payload.get("email", ""),
            area_nome=(payload.get("areaInteresse") or {}).get("nome", ""),
            payload=payload,
        )

    @staticmethod
    def update_instance(
        instance: CandidateProfile,
        *,
        is_draft: bool,
        payload: dict[str, Any],
    ) -> CandidateProfile:
        instance.is_draft = is_draft
        instance.nome = payload.get("nome", "")
        instance.email = payload.get("email", "")
        instance.area_nome = (payload.get("areaInteresse") or {}).get("nome", "")
        instance.payload = payload
        instance.save(update_fields=["is_draft", "nome", "email", "area_nome", "payload", "updated_at"])
        return instance

    @staticmethod
    def delete_for_owner(*, owner_id: str, candidate_id: str | UUID) -> bool:
        instance = CandidateRepository.get_for_owner(owner_id=owner_id, candidate_id=candidate_id)
        if instance is None:
            return False
        instance.delete()
        return True
