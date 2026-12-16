"""Thin DRF views for external integrations (GitHub & certificate skill detection)."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import CertificateSkillsRequestSerializer, GithubAnalyzeRequestSerializer
from .use_cases import executar_analise_github, executar_deteccao_certificados


class GithubAnalyzeView(APIView):
    @extend_schema(
        summary="Analisar perfil público do GitHub",
        request=GithubAnalyzeRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = GithubAnalyzeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(executar_analise_github(serializer.validated_data["url"]))


class CertificateSkillsView(APIView):
    @extend_schema(
        summary="Detectar competências em texto extraído de certificados",
        request=CertificateSkillsRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = CertificateSkillsRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            executar_deteccao_certificados(
                texto=data.get("texto", ""),
                textos_por_certificado=data.get("textosPorCertificado"),
            )
        )
