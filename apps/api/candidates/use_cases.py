"""Application use cases for candidate profiles and form drafts (ADR 0004)."""

from __future__ import annotations

from typing import Any

from rest_framework.exceptions import NotFound

from .models import CandidateProfile
from .repositories import CandidateRepository
from .services import normalizar_candidato, validar_candidato


def listar_perfis_candidato(*, owner_id: str, is_draft: bool | None = None) -> list[CandidateProfile]:
    return CandidateRepository.list_for_owner(owner_id=owner_id, is_draft=is_draft)


def obter_perfil_candidato(*, owner_id: str, candidate_id: str) -> CandidateProfile:
    instance = CandidateRepository.get_for_owner(owner_id=owner_id, candidate_id=candidate_id)
    if instance is None:
        raise NotFound("Perfil de candidato não encontrado.")
    return instance


def criar_perfil_candidato(
    *,
    owner_id: str,
    is_draft: bool,
    payload: dict[str, Any],
) -> CandidateProfile:
    return CandidateRepository.create_for_owner(
        owner_id=owner_id,
        is_draft=is_draft,
        payload=normalizar_candidato(payload),
    )


def atualizar_perfil_candidato(
    *,
    owner_id: str,
    candidate_id: str,
    incoming: dict[str, Any],
    partial: bool = False,
) -> CandidateProfile:
    instance = obter_perfil_candidato(owner_id=owner_id, candidate_id=candidate_id)

    if partial:
        raw_cand = (
            incoming.get("candidato")
            if isinstance(incoming.get("candidato"), dict)
            else {k: v for k, v in incoming.items() if k != "isDraft"}
        )
        merged = {**(instance.payload or {}), **raw_cand}
        is_draft = bool(incoming.get("isDraft", instance.is_draft))
        payload = normalizar_candidato(merged)
    else:
        if isinstance(incoming.get("candidato"), dict):
            raw_cand = incoming["candidato"]
            is_draft = bool(incoming.get("isDraft", False))
        else:
            raw_cand = {k: v for k, v in incoming.items() if k != "isDraft"}
            is_draft = bool(incoming.get("isDraft", False))
        payload = normalizar_candidato(raw_cand)

    return CandidateRepository.update_instance(instance, is_draft=is_draft, payload=payload)


def remover_perfil_candidato(*, owner_id: str, candidate_id: str) -> None:
    deleted = CandidateRepository.delete_for_owner(owner_id=owner_id, candidate_id=candidate_id)
    if not deleted:
        raise NotFound("Perfil de candidato não encontrado.")


def validar_dados_candidato(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict) and isinstance(raw.get("candidato"), dict):
        dados = raw["candidato"]
    elif isinstance(raw, dict):
        dados = raw
    else:
        dados = {}
    return validar_candidato(dados)
