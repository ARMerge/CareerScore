"""Thin DRF views for career analyses, history, benchmark, simulator, and edited resumes.

All orchestration lives in `analyses/use_cases.py` and all ORM access lives in
`analyses/repositories.py` (skills/api/SKILL.md, ADR 0011).
"""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.authentication import get_authenticated_owner_id

from .serializers import (
    ActionPlanToggleSerializer,
    BenchmarkRequestSerializer,
    CareerAnalysisDetailSerializer,
    CareerAnalysisListSerializer,
    CareerSuggestionsRequestSerializer,
    ReanalyzeRequestSerializer,
    RunAnalysisRequestSerializer,
    ScoreSimulateRequestSerializer,
)
from .services import calcular_benchmark
from .use_cases import (
    alternar_tarefa_plano_acao,
    atualizar_vagas_da_analise,
    comparar_curriculo_da_analise,
    executar_analise_completa,
    executar_simulacao_score,
    executar_sugestoes_carreira,
    listar_analises,
    listar_historico_score,
    obter_analise,
    obter_benchmark_da_analise,
    obter_curriculo_da_analise,
    reanalisar_carreira,
    restaurar_curriculo_da_analise,
    salvar_edicao_curriculo_da_analise,
)


class AnalysisListCreateView(APIView):
    """GET requires authentication (ADR 0004); POST supports both anonymous (ephemeral) and authenticated (persisted) modes (ADR 0005)."""

    permission_classes = [AllowAny]

    @extend_schema(summary="Listar análises do usuário autenticado", responses={200: CareerAnalysisListSerializer(many=True)})
    def get(self, request: Request) -> Response:
        owner_id = get_authenticated_owner_id(request)
        if not owner_id:
            raise NotAuthenticated()
        records = listar_analises(owner_id=owner_id)
        return Response({"analises": CareerAnalysisListSerializer(records, many=True).data})

    @extend_schema(
        summary="Executar pipeline completo de análise de carreira (persiste se autenticado; efêmero se anônimo)",
        request=RunAnalysisRequestSerializer,
        responses={200: CareerAnalysisDetailSerializer, 201: CareerAnalysisDetailSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = RunAnalysisRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        owner_id = get_authenticated_owner_id(request)

        resultado, persistido = executar_analise_completa(
            owner_id=owner_id,
            candidato_raw=data.get("candidato"),
            candidato_id=data.get("candidatoId"),
            texto_curriculo=data.get("textoCurriculo"),
            motivo_texto_indisponivel=data.get("motivoTextoIndisponivel"),
            textos_certificados=data.get("textosCertificados"),
            contexto_precalculado=data.get("contextoExterno"),
            consultar_github=data["consultarGithub"],
            forcar_atualizacao_vagas=data["forcarAtualizacaoVagas"],
        )
        if persistido:
            return Response(CareerAnalysisDetailSerializer(resultado).data, status=status.HTTP_201_CREATED)
        return Response(resultado, status=status.HTTP_200_OK)


class AnalysisDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(summary="Obter relatório completo de uma análise", responses={200: CareerAnalysisDetailSerializer})
    def get(self, request: Request, analysis_id: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        record = obter_analise(owner_id=owner_id, analysis_id=analysis_id)
        return Response(CareerAnalysisDetailSerializer(record).data)


class AnalysisReanalyzeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Recalcular análise (opcionalmente adotando uma sugestão de carreira como objetivo)",
        request=ReanalyzeRequestSerializer,
        responses={201: CareerAnalysisDetailSerializer},
    )
    def post(self, request: Request, analysis_id: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        serializer = ReanalyzeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        novo = reanalisar_carreira(
            owner_id=owner_id,
            analysis_id=analysis_id,
            sugestao_id=data.get("sugestaoId"),
            texto_curriculo=data.get("textoCurriculo"),
            motivo_texto_indisponivel=data.get("motivoTextoIndisponivel"),
            consultar_github=data["consultarGithub"],
            forcar_atualizacao_vagas=data["forcarAtualizacaoVagas"],
        )
        return Response(CareerAnalysisDetailSerializer(novo).data, status=status.HTTP_201_CREATED)


class AnalysisRefreshJobsView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Atualizar vagas de uma análise existente (ignora cache)",
        request=None,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request, analysis_id: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        return Response(atualizar_vagas_da_analise(owner_id=owner_id, analysis_id=analysis_id))


class ActionPlanToggleView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Marcar/desmarcar tarefa do plano de ação",
        request=ActionPlanToggleSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def patch(self, request: Request, analysis_id: str, id_plano: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        serializer = ActionPlanToggleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            alternar_tarefa_plano_acao(
                owner_id=owner_id,
                analysis_id=analysis_id,
                id_plano=id_plano,
                concluida=serializer.validated_data["concluida"],
            )
        )


class AnalysisBenchmarkView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Calcular benchmark heurístico da área para uma análise existente",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request, analysis_id: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        return Response(obter_benchmark_da_analise(owner_id=owner_id, analysis_id=analysis_id))


class StatelessBenchmarkView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Calcular benchmark heurístico da área (stateless)",
        request=BenchmarkRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = BenchmarkRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(calcular_benchmark(serializer.validated_data["analise"], serializer.validated_data["area"]))


class ScoreSimulateView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Simulador 'e se' de score de empregabilidade",
        request=ScoreSimulateRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = ScoreSimulateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        return Response(
            executar_simulacao_score(
                data["candidato"],
                react=data["react"],
                evidencia=data["evidencia"],
                curriculo=data["curriculo"],
                competencia_extra=data["competenciaExtra"],
                competencias_extras=data["competenciasExtras"],
                score_atual=data.get("scoreAtual"),
                contexto=data.get("contextoExterno"),
            )
        )


class CareerSuggestionsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Gerar sugestões cautelosas de carreira para exploração",
        request=CareerSuggestionsRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = CareerSuggestionsRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(executar_sugestoes_carreira(serializer.validated_data["candidato"]))


class AnalysisResumeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Obter currículo ATS otimizado (com edições manuais, se houver)",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request, analysis_id: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        return Response(obter_curriculo_da_analise(owner_id=owner_id, analysis_id=analysis_id))

    @extend_schema(
        summary="Salvar edição manual do currículo ATS otimizado",
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT},
    )
    def put(self, request: Request, analysis_id: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        return Response(
            salvar_edicao_curriculo_da_analise(
                owner_id=owner_id,
                analysis_id=analysis_id,
                body=request.data,
            )
        )

    @extend_schema(
        summary="Restaurar versão original gerada do currículo ATS (descarta edições manuais)",
        responses={200: OpenApiTypes.OBJECT},
    )
    def delete(self, request: Request, analysis_id: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        return Response(restaurar_curriculo_da_analise(owner_id=owner_id, analysis_id=analysis_id))


class AnalysisResumeComparisonView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Comparar perfil cadastrado × currículo ATS e evolução da nota ATS",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request, analysis_id: str) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        return Response(comparar_curriculo_da_analise(owner_id=owner_id, analysis_id=analysis_id))


class ScoreHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Listar histórico de evolução do score (últimas 12 análises do usuário autenticado)",
        parameters=[OpenApiParameter("candidatoId", str, description="Filtrar histórico por UUID de candidato")],
        responses={200: CareerAnalysisListSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        candidato_id = request.query_params.get("candidatoId")
        ultimos = listar_historico_score(owner_id=owner_id, candidate_id=candidato_id)
        return Response({"historico": CareerAnalysisListSerializer(ultimos, many=True).data})
