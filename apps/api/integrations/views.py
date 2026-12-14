"""DRF views for external integrations (GitHub & certificate skill detection)."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import CertificateSkillsRequestSerializer, GithubAnalyzeRequestSerializer
from .services import analisar_github, detectar_competencias_em_texto


class GithubAnalyzeView(APIView):
    @extend_schema(
        summary="Analisar perfil público do GitHub",
        request=GithubAnalyzeRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = GithubAnalyzeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resultado = analisar_github(serializer.validated_data["url"])
        return Response(resultado)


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

        if data.get("textosPorCertificado"):
            por_cert = {
                cert_id: detectar_competencias_em_texto(txt)
                for cert_id, txt in data["textosPorCertificado"].items()
            }
            return Response({"competenciasPorCertificado": por_cert})

        return Response({"competencias": detectar_competencias_em_texto(data.get("texto", ""))})
