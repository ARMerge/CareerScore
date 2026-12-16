"""DRF throttling classes enforcing per-IP (anonymous) and per-user (authenticated) limits (ADR 0005)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rest_framework.settings import api_settings
from rest_framework.throttling import AnonRateThrottle, SimpleRateThrottle, UserRateThrottle

if TYPE_CHECKING:
    from rest_framework.request import Request
    from rest_framework.views import APIView


class _DynamicRateMixin:
    scope: str

    def get_rate(self) -> str | None:
        return (api_settings.DEFAULT_THROTTLE_RATES or {}).get(self.scope)


class AnonIPRateThrottle(_DynamicRateMixin, AnonRateThrottle):
    """Limits anonymous requests per client IP address."""

    scope = "anon"


class AuthenticatedUserRateThrottle(_DynamicRateMixin, UserRateThrottle):
    """Limits authenticated requests per verified user ID."""

    scope = "user"


class JobSearchProxyThrottle(_DynamicRateMixin, SimpleRateThrottle):
    """Stricter throttle protecting the JSearch quota per user (authenticated) or per IP (anonymous)."""

    scope = "jsearch"

    def get_cache_key(self, request: Request, view: APIView) -> str | None:
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            ident = f"user:{user.pk}"
        else:
            ident = f"ip:{self.get_ident(request)}"
        return self.cache_format % {"scope": self.scope, "ident": ident}
