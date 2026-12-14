"""DRF views for stateless ATS analysis, resume generation, comparison, and validation."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from candidates.services import normalizar_candidato

from .serializers import (
    AtsRequestSerializer,
    CurriculoCompararRequestSerializer,
    CurriculoGerarRequestSerializer,
    CurriculoValidarRequestSerializer,
)
from .services import (
    analisar_ats,
    comparar_curriculo,
    comparar_notas_ats,
    gerar_curriculo_otimizado,
    serializar_curriculo_para_texto,
    validar_curriculo,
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
        candidato = normalizar_candidato(data["candidato"])
        resultado = analisar_ats(
            candidato=candidato,
            texto_curriculo=data.get("textoCurriculo"),
            motivo_texto_indisponivel=data.get("motivoTextoIndisponivel"),
        )
        return Response(resultado)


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
        candidato = normalizar_candidato(data["candidato"])
        curriculo = gerar_curriculo_otimizado(candidato, data.get("contextoExterno"))
        return Response(curriculo)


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
        return Response(validar_curriculo(serializer.validated_data["curriculo"]))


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
        candidato = normalizar_candidato(data["candidato"])
        otimizado = data["curriculoOtimizado"]
        comparacao = comparar_curriculo(candidato, otimizado)
        texto_otim = serializar_curriculo_para_texto(otimizado)
        ats_otimizado = analisar_ats(candidato, texto_curriculo=texto_otim)

        payload = {
            "comparacao": comparacao,
            "atsOtimizado": ats_otimizado,
        }
        if data.get("atsOriginal"):
            payload["comparacaoNotasAts"] = comparar_notas_ats(data["atsOriginal"], ats_otimizado)
        return Response(payload)
