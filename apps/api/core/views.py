"""System health check endpoint."""

from django.conf import settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Returns service status and whether optional external integrations are configured."""

    @extend_schema(summary="Health check da API", responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request) -> Response:
        return Response(
            {
                "status": "ok",
                "service": "careerscore-api",
                "version": "1.0.0",
                "jsearchConfigurado": bool(settings.JSEARCH_API_KEY),
            }
        )
