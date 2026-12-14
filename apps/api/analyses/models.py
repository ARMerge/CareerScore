"""Persistence model for career analyses, action-plan progress, edited resumes, and score history."""

from __future__ import annotations

import uuid

from django.db import models

from candidates.models import CandidateProfile


class CareerAnalysis(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis_code = models.CharField(max_length=64, unique=True, db_index=True)
    client_id = models.CharField(max_length=120, blank=True, default="", db_index=True)
    candidate = models.ForeignKey(
        CandidateProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="analyses",
    )
    candidate_snapshot = models.JSONField(default=dict)
    nome_candidato = models.CharField(max_length=255, blank=True, default="")
    area_nome = models.CharField(max_length=120, blank=True, default="")
    score_empregabilidade = models.PositiveSmallIntegerField(default=0)
    versao_score = models.CharField(max_length=16, default="v2")

    analise = models.JSONField(default=dict)
    contexto_externo = models.JSONField(default=dict)
    ats_analise = models.JSONField(null=True, blank=True)
    curriculo_otimizado = models.JSONField(null=True, blank=True)
    curriculo_editado = models.JSONField(null=True, blank=True)
    recomendacoes = models.JSONField(default=list)
    padrao_mercado = models.JSONField(default=list)
    meta_vagas = models.JSONField(default=dict)
    sugestoes_carreira = models.JSONField(default=list)
    tarefas_concluidas = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"CareerAnalysis({self.analysis_code}, score={self.score_empregabilidade})"
