"""drf-spectacular OpenAPI extension for ExternalJWTAuthentication."""

from __future__ import annotations

from drf_spectacular.extensions import OpenApiAuthenticationExtension


class ExternalJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "core.authentication.ExternalJWTAuthentication"
    name = "BearerJWT"

    def get_security_definition(self, auto_schema) -> dict[str, str]:
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT emitido pelo provedor externo de identidade (ADR 0004).",
        }
