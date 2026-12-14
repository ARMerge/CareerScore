"""Persistence model for candidate profiles and form drafts."""

from __future__ import annotations

import uuid

from django.db import models


class CandidateProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_id = models.CharField(max_length=120, blank=True, default="", db_index=True)
    is_draft = models.BooleanField(default=False, db_index=True)
    nome = models.CharField(max_length=255, blank=True, default="")
    email = models.CharField(max_length=255, blank=True, default="")
    area_nome = models.CharField(max_length=120, blank=True, default="")
    payload = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        label = self.nome or self.email or str(self.id)
        return f"CandidateProfile({label})"
