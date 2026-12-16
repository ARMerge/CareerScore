"""Thin DRF views for stateless ATS analysis, resume generation, comparison, and validation."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    AtsRequestSerializer,
    CurriculoCompararRequestSerializer,
    CurriculoGerarRequestSerializer,
    CurriculoValidarRequestSerializer,
)
from .use_cases import (
    executar_analise_ats,
    executar_comparacao_curriculo,
    executar_geracao_curriculo,
    executar_validacao_curriculo,
)


class AtsAnalyzeView(APIView):
    @extend_schema(
        summary="Analisar compatibilidade ATS de currículo",
        request=AtsRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = AtsRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            executar_analise_ats(
                data["candidato"],
                texto_curriculo=data.get("textoCurriculo"),
                motivo_texto_indisponivel=data.get("motivoTextoIndisponivel"),
            )
        )


class CurriculoGenerateView(APIView):
    @extend_schema(
        summary="Gerar currículo ATS otimizado",
        request=CurriculoGerarRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = CurriculoGerarRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            executar_geracao_curriculo(
                data["candidato"],
                contexto_externo=data.get("contextoExterno"),
            )
        )


class CurriculoValidateView(APIView):
    @extend_schema(
        summary="Validar estrutura de currículo otimizado/editado",
        request=CurriculoValidarRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        raw = request.data if isinstance(request.data, dict) else {}
        if "curriculo" not in raw and "contato" in raw:
            raw = {"curriculo": raw}
        serializer = CurriculoValidarRequestSerializer(data=raw)
        serializer.is_valid(raise_exception=True)
        return Response(executar_validacao_curriculo(serializer.validated_data["curriculo"]))


class CurriculoCompareView(APIView):
    @extend_schema(
        summary="Comparar perfil cadastrado × currículo ATS otimizado e notas ATS",
        request=CurriculoCompararRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = CurriculoCompararRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            executar_comparacao_curriculo(
                data["candidato"],
                curriculo_otimizado=data["curriculoOtimizado"],
                ats_original=data.get("atsOriginal"),
            )
        )
