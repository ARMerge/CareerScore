"""Shared 24h job search cache model replacing browser localStorage vagasCacheService."""

from __future__ import annotations

from django.db import models


class JobSearchCache(models.Model):
    cache_key = models.CharField(max_length=255, unique=True, db_index=True)
    filters = models.JSONField(default=dict)
    vagas = models.JSONField(default=list)
    consultado_em = models.DateTimeField()
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-consultado_em"]

    def __str__(self) -> str:
        return f"JobSearchCache({self.cache_key})"
