"""Thin DRF views for JSearch proxy, job recommendations, and compatibility scoring."""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.throttling import JobSearchProxyThrottle

from .serializers import VagasCompatibilidadeRequestSerializer, VagasRecomendacoesRequestSerializer
from .use_cases import (
    executar_compatibilidade_vagas,
    executar_proxy_vagas,
    executar_recomendacoes_vagas,
)


class VagasProxyView(APIView):
    """Direct Django replacement for the Vercel Edge function GET /api/vagas."""

    throttle_classes = [JobSearchProxyThrottle]

    @extend_schema(
        summary="Buscar vagas reais via proxy JSearch",
        parameters=[
            OpenApiParameter("termo", str, description="Termo complementar (ex: estágio)"),
            OpenApiParameter("area", str, description="ID da área profissional (ex: tecnologia)"),
            OpenApiParameter("cargo", str, description="Cargo desejado"),
            OpenApiParameter("cidade", str, description="Cidade do candidato (usada no pós-filtro)"),
            OpenApiParameter("estado", str, description="Estado do candidato (usado no pós-filtro)"),
            OpenApiParameter("pais", str, description="País (padrão: Brasil)"),
            OpenApiParameter("modalidade", str, description="Remoto, Híbrido ou Presencial"),
            OpenApiParameter("pagina", int, description="Página de resultados (1-5)"),
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request) -> Response:
        qp = request.query_params
        try:
            pagina = int(qp.get("pagina", "1"))
        except (TypeError, ValueError):
            pagina = 1

        status_code, payload = executar_proxy_vagas(
            termo=qp.get("termo"),
            area_id=qp.get("area"),
            cargo=qp.get("cargo"),
            cidade=qp.get("cidade"),
            estado=qp.get("estado"),
            pais=qp.get("pais") or "Brasil",
            modalidade=qp.get("modalidade"),
            pagina=pagina,
        )
        response = Response(payload, status=status_code)
        if status_code == 200:
            vagas = payload.get("vagas") or []
            response["Cache-Control"] = (
                "public, s-maxage=86400, stale-while-revalidate=3600" if vagas else "no-store"
            )
        return response


class VagasRecomendacoesView(APIView):
    """Aggregates jobs, evaluates 15-dimension compatibility, and computes market patterns."""

    throttle_classes = [JobSearchProxyThrottle]

    @extend_schema(
        summary="Gerar recomendações de vagas e padrão de mercado para o candidato",
        request=VagasRecomendacoesRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = VagasRecomendacoesRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            executar_recomendacoes_vagas(
                data["candidato"],
                forcar_atualizacao=data["forcarAtualizacao"],
            )
        )


class VagasCompatibilidadeView(APIView):
    """Evaluates 15-dimension compatibility between a candidate and one or more normalized jobs."""

    @extend_schema(
        summary="Calcular compatibilidade (15 dimensões) entre candidato e vaga(s)",
        request=VagasCompatibilidadeRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = VagasCompatibilidadeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            executar_compatibilidade_vagas(
                data["candidato"],
                vaga=data.get("vaga"),
                vagas=data.get("vagas"),
            )
        )
