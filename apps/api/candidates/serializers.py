"""DRF serializers for Candidate profiles and validation."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from .models import CandidateProfile
from .services import normalizar_candidato


class CandidateProfileWriteSerializer(serializers.Serializer):
    isDraft = serializers.BooleanField(required=False, default=False)
    candidato = serializers.DictField(required=False)

    def to_internal_value(self, data: Any) -> dict[str, Any]:
        if not isinstance(data, dict):
            raise serializers.ValidationError("O corpo da requisição deve ser um objeto JSON.")
        # Accept either { isDraft, candidato: {...} } or a flat Candidato object
        if "candidato" in data and isinstance(data["candidato"], dict):
            is_draft = bool(data.get("isDraft", False))
            raw_candidato = data["candidato"]
        else:
            is_draft = bool(data.get("isDraft", False))
            raw_candidato = {k: v for k, v in data.items() if k != "isDraft"}
        normalized = normalizar_candidato(raw_candidato)
        return {"is_draft": is_draft, "payload": normalized}


class CandidateProfileSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)
    isDraft = serializers.BooleanField(source="is_draft")
    candidato = serializers.JSONField(source="payload")
    criadoEm = serializers.DateTimeField(source="created_at", read_only=True)
    atualizadoEm = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = CandidateProfile
        fields = ["id", "isDraft", "candidato", "criadoEm", "atualizadoEm"]
