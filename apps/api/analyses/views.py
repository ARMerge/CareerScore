"""DRF views for the full career analysis pipeline, history, benchmark, simulator, and edited resumes."""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from candidates.models import CandidateProfile
from candidates.services import normalizar_candidato
from core.exceptions import CareerScoreAPIError
from core.utils import get_client_id
from integrations.services import coletar_contexto_externo
from jobs.services.recommendations import calcular_padrao_mercado, gerar_recomendacoes
from resumes.services import (
    analisar_ats,
    comparar_curriculo,
    comparar_notas_ats,
    gerar_curriculo_otimizado,
    serializar_curriculo_para_texto,
    validar_curriculo,
)

from .models import CareerAnalysis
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
from .services import (
    calcular_benchmark,
    gerar_analise,
    gerar_sugestoes_carreira,
    simular_score,
    sugestao_para_objetivo,
)

LIMITE_HISTORICO = 12


def _scoped_analyses_qs(request: Request) -> QuerySet[CareerAnalysis]:
    qs = CareerAnalysis.objects.all()
    client_id = get_client_id(request)
    if client_id:
        qs = qs.filter(client_id=client_id)
    return qs


def _get_analysis_or_404(request: Request, analysis_id: str) -> CareerAnalysis:
    qs = _scoped_analyses_qs(request)
    try:
        return get_object_or_404(qs, pk=analysis_id)
    except ValueError:
        return get_object_or_404(qs, analysis_code=analysis_id)


def _executar_pipeline_analise(
    *,
    candidato: dict[str, Any],
    candidate_obj: CandidateProfile | None,
    client_id: str,
    texto_curriculo: str | None = None,
    motivo_texto_indisponivel: str | None = None,
    textos_certificados: dict[str, str] | None = None,
    contexto_precalculado: dict[str, Any] | None = None,
    consultar_github: bool = True,
    forcar_atualizacao_vagas: bool = False,
) -> CareerAnalysis:
    contexto = coletar_contexto_externo(
        candidato,
        textos_certificados=textos_certificados,
        contexto_precalculado=contexto_precalculado,
        consultar_github=consultar_github,
    )
    analise = gerar_analise(candidato, contexto)
    sugestoes_carreira = (
        gerar_sugestoes_carreira(candidato)
        if (candidato.get("objetivoProfissional") or {}).get("modo") == "exploracao"
        else []
    )
    vagas_res = gerar_recomendacoes(candidato, forcar_atualizacao=forcar_atualizacao_vagas)
    recomendacoes = vagas_res["recomendacoes"]
    meta_vagas = {k: v for k, v in vagas_res.items() if k != "recomendacoes"}
    padrao_mercado = calcular_padrao_mercado(candidato, [r["vaga"] for r in recomendacoes])
    ats_analise = analisar_ats(
        candidato,
        texto_curriculo=texto_curriculo,
        motivo_texto_indisponivel=motivo_texto_indisponivel,
    )
    curriculo_otimizado = gerar_curriculo_otimizado(candidato, contexto)

    return CareerAnalysis.objects.create(
        analysis_code=analise["idAnalise"],
        client_id=client_id,
        candidate=candidate_obj,
        candidate_snapshot=candidato,
        nome_candidato=candidato.get("nome", ""),
        area_nome=(candidato.get("areaInteresse") or {}).get("nome", ""),
        score_empregabilidade=analise["scoreEmpregabilidade"],
        versao_score=analise.get("versaoScore", "v2"),
        analise=analise,
        contexto_externo=contexto,
        ats_analise=ats_analise,
        curriculo_otimizado=curriculo_otimizado,
        recomendacoes=recomendacoes,
        padrao_mercado=padrao_mercado,
        meta_vagas=meta_vagas,
        sugestoes_carreira=sugestoes_carreira,
        tarefas_concluidas={},
    )


class AnalysisListCreateView(APIView):
    @extend_schema(summary="Listar análises realizadas", responses={200: CareerAnalysisListSerializer(many=True)})
    def get(self, request: Request) -> Response:
        qs = _scoped_analyses_qs(request)[:50]
        return Response({"analises": CareerAnalysisListSerializer(qs, many=True).data})

    @extend_schema(
        summary="Executar pipeline completo de análise de carreira",
        request=RunAnalysisRequestSerializer,
        responses={201: CareerAnalysisDetailSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = RunAnalysisRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        client_id = get_client_id(request)

        candidate_obj = None
        if data.get("candidatoId"):
            qs = CandidateProfile.objects.all()
            if client_id:
                qs = qs.filter(client_id=client_id)
            candidate_obj = get_object_or_404(qs, pk=data["candidatoId"])
            candidato = normalizar_candidato(data.get("candidato") or candidate_obj.payload)
        else:
            candidato = normalizar_candidato(data["candidato"])

        record = _executar_pipeline_analise(
            candidato=candidato,
            candidate_obj=candidate_obj,
            client_id=client_id,
            texto_curriculo=data.get("textoCurriculo"),
            motivo_texto_indisponivel=data.get("motivoTextoIndisponivel"),
            textos_certificados=data.get("textosCertificados"),
            contexto_precalculado=data.get("contextoExterno"),
            consultar_github=data["consultarGithub"],
            forcar_atualizacao_vagas=data["forcarAtualizacaoVagas"],
        )
        return Response(CareerAnalysisDetailSerializer(record).data, status=status.HTTP_201_CREATED)


class AnalysisDetailView(APIView):
    @extend_schema(summary="Obter relatório completo de uma análise", responses={200: CareerAnalysisDetailSerializer})
    def get(self, request: Request, analysis_id: str) -> Response:
        record = _get_analysis_or_404(request, analysis_id)
        return Response(CareerAnalysisDetailSerializer(record).data)


class AnalysisReanalyzeView(APIView):
    @extend_schema(
        summary="Recalcular análise (opcionalmente adotando uma sugestão de carreira como objetivo)",
        request=ReanalyzeRequestSerializer,
        responses={201: CareerAnalysisDetailSerializer},
    )
    def post(self, request: Request, analysis_id: str) -> Response:
        original = _get_analysis_or_404(request, analysis_id)
        serializer = ReanalyzeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        candidato = normalizar_candidato(original.candidate_snapshot)
        sugestao_id = data.get("sugestaoId")
        if sugestao_id:
            sugestoes = original.sugestoes_carreira or gerar_sugestoes_carreira(candidato)
            escolhida = next((s for s in sugestoes if s.get("id") == sugestao_id), None)
            if not escolhida:
                raise CareerScoreAPIError(
                    erro="sugestao_nao_encontrada",
                    mensagem=f"Sugestão de carreira '{sugestao_id}' não encontrada para esta análise.",
                    status_code=status.HTTP_404_NOT_FOUND,
                )
            candidato = sugestao_para_objetivo(candidato, escolhida)

        novo = _executar_pipeline_analise(
            candidato=candidato,
            candidate_obj=original.candidate,
            client_id=get_client_id(request) or original.client_id,
            texto_curriculo=data.get("textoCurriculo"),
            motivo_texto_indisponivel=data.get("motivoTextoIndisponivel"),
            consultar_github=data["consultarGithub"],
            forcar_atualizacao_vagas=data["forcarAtualizacaoVagas"],
        )
        return Response(CareerAnalysisDetailSerializer(novo).data, status=status.HTTP_201_CREATED)


class AnalysisRefreshJobsView(APIView):
    """Force-refreshes jobs and market patterns for an existing analysis (bypasses 24h cache)."""

    @extend_schema(
        summary="Atualizar vagas de uma análise existente (ignora cache)",
        request=None,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request, analysis_id: str) -> Response:
        record = _get_analysis_or_404(request, analysis_id)
        candidato = normalizar_candidato(record.candidate_snapshot)
        vagas_res = gerar_recomendacoes(candidato, forcar_atualizacao=True)
        recomendacoes = vagas_res["recomendacoes"]
        meta_vagas = {k: v for k, v in vagas_res.items() if k != "recomendacoes"}
        padrao_mercado = calcular_padrao_mercado(candidato, [r["vaga"] for r in recomendacoes])

        record.recomendacoes = recomendacoes
        record.meta_vagas = meta_vagas
        record.padrao_mercado = padrao_mercado
        record.save(update_fields=["recomendacoes", "meta_vagas", "padrao_mercado", "updated_at"])

        return Response(
            {
                "recomendacoes": recomendacoes,
                "padraoMercado": padrao_mercado,
                "metaVagas": meta_vagas,
            }
        )


class ActionPlanToggleView(APIView):
    """Persists completion status of an action-plan task (replaces localStorage careerscore:plano:{id})."""

    @extend_schema(
        summary="Marcar/desmarcar tarefa do plano de ação",
        request=ActionPlanToggleSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def patch(self, request: Request, analysis_id: str, id_plano: str) -> Response:
        record = _get_analysis_or_404(request, analysis_id)
        serializer = ActionPlanToggleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        plano_ids = {t.get("idPlano") for t in ((record.analise or {}).get("planoAcao") or [])}
        if id_plano not in plano_ids:
            raise CareerScoreAPIError(
                erro="tarefa_nao_encontrada",
                mensagem=f"Tarefa '{id_plano}' não encontrada no plano de ação desta análise.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        concluidas = dict(record.tarefas_concluidas or {})
        concluidas[id_plano] = serializer.validated_data["concluida"]
        record.tarefas_concluidas = concluidas
        record.save(update_fields=["tarefas_concluidas", "updated_at"])
        total_concluidas = sum(1 for v in concluidas.values() if v)
        return Response(
            {
                "idAnalise": record.analysis_code,
                "tarefasConcluidas": concluidas,
                "totalConcluidas": total_concluidas,
                "totalTarefas": len(plano_ids),
            }
        )


class AnalysisBenchmarkView(APIView):
    @extend_schema(
        summary="Calcular benchmark heurístico da área para uma análise existente",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request, analysis_id: str) -> Response:
        record = _get_analysis_or_404(request, analysis_id)
        return Response(calcular_benchmark(record.analise, record.area_nome))


class StatelessBenchmarkView(APIView):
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
    @extend_schema(
        summary="Simulador 'e se' de score de empregabilidade",
        request=ScoreSimulateRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = ScoreSimulateRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        candidato = normalizar_candidato(data["candidato"])
        resultado = simular_score(
            candidato,
            react=data["react"],
            evidencia=data["evidencia"],
            curriculo=data["curriculo"],
            competencia_extra=data["competenciaExtra"],
            competencias_extras=data["competenciasExtras"],
            score_atual=data.get("scoreAtual"),
            contexto=data.get("contextoExterno"),
        )
        return Response(resultado)


class CareerSuggestionsView(APIView):
    @extend_schema(
        summary="Gerar sugestões cautelosas de carreira para exploração",
        request=CareerSuggestionsRequestSerializer,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        serializer = CareerSuggestionsRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        candidato = normalizar_candidato(serializer.validated_data["candidato"])
        return Response({"sugestoesCarreira": gerar_sugestoes_carreira(candidato)})


class AnalysisResumeView(APIView):
    """Get, save manual edits, or restore the generated optimized ATS resume for an analysis."""

    @extend_schema(
        summary="Obter currículo ATS otimizado (com edições manuais, se houver)",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request, analysis_id: str) -> Response:
        record = _get_analysis_or_404(request, analysis_id)
        atual = record.curriculo_editado if record.curriculo_editado is not None else record.curriculo_otimizado
        validacao = validar_curriculo(atual) if atual else {"valido": False, "totalProblemas": 0, "erros": {}}
        return Response(
            {
                "curriculo": atual,
                "original": record.curriculo_otimizado,
                "foiEditado": record.curriculo_editado is not None,
                "validacao": validacao,
            }
        )

    @extend_schema(
        summary="Salvar edição manual do currículo ATS otimizado",
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT},
    )
    def put(self, request: Request, analysis_id: str) -> Response:
        record = _get_analysis_or_404(request, analysis_id)
        body = request.data
        curriculo = body.get("curriculo") if isinstance(body, dict) and isinstance(body.get("curriculo"), dict) else body
        if not isinstance(curriculo, dict):
            raise CareerScoreAPIError(
                erro="curriculo_invalido",
                mensagem="Envie um objeto JSON de currículo válido.",
            )
        record.curriculo_editado = curriculo
        record.save(update_fields=["curriculo_editado", "updated_at"])

        candidato = normalizar_candidato(record.candidate_snapshot)
        texto = serializar_curriculo_para_texto(curriculo)
        ats_otimizado = analisar_ats(candidato, texto_curriculo=texto)
        validacao = validar_curriculo(curriculo)
        return Response(
            {
                "curriculo": curriculo,
                "foiEditado": True,
                "validacao": validacao,
                "atsOtimizado": ats_otimizado,
            }
        )

    @extend_schema(
        summary="Restaurar versão original gerada do currículo ATS (descarta edições manuais)",
        responses={200: OpenApiTypes.OBJECT},
    )
    def delete(self, request: Request, analysis_id: str) -> Response:
        record = _get_analysis_or_404(request, analysis_id)
        record.curriculo_editado = None
        record.save(update_fields=["curriculo_editado", "updated_at"])
        return Response(
            {
                "curriculo": record.curriculo_otimizado,
                "foiEditado": False,
                "validacao": validar_curriculo(record.curriculo_otimizado or {}),
            }
        )


class AnalysisResumeComparisonView(APIView):
    """Returns section-by-section comparison (registered profile vs generated ATS resume) and ATS score delta."""

    @extend_schema(
        summary="Comparar perfil cadastrado × currículo ATS e evolução da nota ATS",
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request: Request, analysis_id: str) -> Response:
        record = _get_analysis_or_404(request, analysis_id)
        candidato = normalizar_candidato(record.candidate_snapshot)
        gerado = record.curriculo_otimizado
        atual = record.curriculo_editado if record.curriculo_editado is not None else gerado
        if not gerado:
            raise CareerScoreAPIError(
                erro="curriculo_indisponivel",
                mensagem="Currículo otimizado não disponível para esta análise.",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        comparacao = comparar_curriculo(candidato, gerado)
        texto_atual = serializar_curriculo_para_texto(atual)
        ats_otimizado = analisar_ats(candidato, texto_curriculo=texto_atual)
        payload: dict[str, Any] = {
            "comparacao": comparacao,
            "atsOriginal": record.ats_analise,
            "atsOtimizado": ats_otimizado,
        }
        if record.ats_analise:
            payload["comparacaoNotasAts"] = comparar_notas_ats(record.ats_analise, ats_otimizado)
        return Response(payload)


class ScoreHistoryView(APIView):
    """Returns the latest 12 score entries ordered chronologically (replaces historyService.ts)."""

    @extend_schema(
        summary="Listar histórico de evolução do score (últimas 12 análises)",
        parameters=[OpenApiParameter("candidatoId", str, description="Filtrar histórico por UUID de candidato")],
        responses={200: CareerAnalysisListSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        qs = _scoped_analyses_qs(request)
        candidato_id = request.query_params.get("candidatoId")
        if candidato_id:
            qs = qs.filter(candidate_id=candidato_id)
        ultimos = list(qs.order_by("-created_at")[:LIMITE_HISTORICO])
        ultimos.reverse()
        return Response({"historico": CareerAnalysisListSerializer(ultimos, many=True).data})
