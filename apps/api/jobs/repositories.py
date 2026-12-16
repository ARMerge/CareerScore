"""Repository for shared 24h JSearch job cache (quota protection across users)."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from django.utils import timezone as dj_timezone

from .models import JobSearchCache


class JobSearchCacheRepository:
    """Exclusive ORM access layer for JobSearchCache entries."""

    def get_valid(self, cache_key: str, *, now: datetime | None = None) -> dict[str, Any] | None:
        agora = now or dj_timezone.now()
        entry = JobSearchCache.objects.filter(cache_key=cache_key, expires_at__gt=agora).first()
        if not entry:
            return None
        return {
            "vagas": entry.vagas,
            "consultadoEm": entry.consultado_em.isoformat().replace("+00:00", "Z"),
        }

    def save(
        self,
        cache_key: str,
        *,
        filters: dict[str, Any],
        vagas: list[dict[str, Any]],
        ttl_hours: int = 24,
        now: datetime | None = None,
    ) -> None:
        agora = now or dj_timezone.now()
        JobSearchCache.objects.update_or_create(
            cache_key=cache_key,
            defaults={
                "filters": filters,
                "vagas": vagas,
                "consultado_em": agora,
                "expires_at": agora + timedelta(hours=ttl_hours),
            },
        )
