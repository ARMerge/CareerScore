"""Read-only API endpoints exposing domain reference catalogs."""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.utils import separar_valores_lista

from .data import (
    AREAS_PROFISSIONAIS,
    COMPETENCIAS_REFERENCIA_POR_AREA,
    FAIXAS_COMPATIBILIDADE,
    PESOS_COMPATIBILIDADE,
)
from .services import (
    competencias_referencia_da_area,
    competencias_vagas_da_area,
    obter_plataformas_recomendadas,
    obter_recursos_estudo,
)


class AreasReferenciaView(APIView):
    @extend_schema(summary="Listar taxonomia de áreas profissionais", responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request) -> Response:
        return Response({"areas": AREAS_PROFISSIONAIS})


class CompetenciasReferenciaView(APIView):
    @extend_schema(
        summary="Listar competências de referência por área e catálogo de vagas",
        parameters=[
            OpenApiParameter("area", str, description="Nome da área (ex: Tecnologia e Dados)"),
            OpenApiParameter("areaId", str, description="ID da área no catálogo de vagas (ex: tecnologia)"),
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request) -> Response:
        area_nome = request.query_params.get("area")
        area_id = request.query_params.get("areaId")
        return Response(
            {
                "porArea": (
                    {area_nome: competencias_referencia_da_area(area_nome)}
                    if area_nome
                    else COMPETENCIAS_REFERENCIA_POR_AREA
                ),
                "vagas": competencias_vagas_da_area(area_id),
            }
        )


class PlataformasReferenciaView(APIView):
    @extend_schema(
        summary="Listar plataformas de vagas recomendadas por área",
        parameters=[OpenApiParameter("areaId", str, description="ID da área (ex: tecnologia, saude, design)")],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request) -> Response:
        area_id = request.query_params.get("areaId") or request.query_params.get("area_id")
        return Response({"plataformas": obter_plataformas_recomendadas(area_id)})


class RecursosEstudoReferenciaView(APIView):
    @extend_schema(
        summary="Obter recursos gratuitos de estudo para competências",
        parameters=[
            OpenApiParameter(
                "competencias",
                str,
                description="Lista separada por vírgulas (ex: React,SQL,Git)",
            )
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request) -> Response:
        bruto = request.query_params.get("competencias", "")
        competencias = separar_valores_lista(bruto)
        return Response({"recursos": obter_recursos_estudo(competencias)})


class FaixasCompatibilidadeReferenciaView(APIView):
    @extend_schema(
        summary="Listar faixas e pesos do motor de compatibilidade de vagas",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request) -> Response:
        return Response(
            {
                "faixas": FAIXAS_COMPATIBILIDADE,
                "pesos": PESOS_COMPATIBILIDADE,
            }
        )
