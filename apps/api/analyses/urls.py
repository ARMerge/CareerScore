from django.urls import path

from .views import (
    ActionPlanToggleView,
    AnalysisBenchmarkView,
    AnalysisDetailView,
    AnalysisListCreateView,
    AnalysisReanalyzeView,
    AnalysisRefreshJobsView,
    AnalysisResumeComparisonView,
    AnalysisResumeView,
    CareerSuggestionsView,
    ScoreHistoryView,
    ScoreSimulateView,
    StatelessBenchmarkView,
)

urlpatterns = [
    path("analises/", AnalysisListCreateView.as_view(), name="analises-list-create"),
    path("analises/simular/", ScoreSimulateView.as_view(), name="analises-simular"),
    path("analises/benchmark/", StatelessBenchmarkView.as_view(), name="analises-benchmark-stateless"),
    path("analises/sugestoes-carreira/", CareerSuggestionsView.as_view(), name="analises-sugestoes-carreira"),
    path("analises/<str:analysis_id>/", AnalysisDetailView.as_view(), name="analises-detail"),
    path("analises/<str:analysis_id>/reanalisar/", AnalysisReanalyzeView.as_view(), name="analises-reanalisar"),
    path("analises/<str:analysis_id>/atualizar-vagas/", AnalysisRefreshJobsView.as_view(), name="analises-atualizar-vagas"),
    path("analises/<str:analysis_id>/benchmark/", AnalysisBenchmarkView.as_view(), name="analises-benchmark"),
    path("analises/<str:analysis_id>/plano-acao/<str:id_plano>/", ActionPlanToggleView.as_view(), name="analises-plano-toggle"),
    path("analises/<str:analysis_id>/curriculo/", AnalysisResumeView.as_view(), name="analises-curriculo"),
    path(
        "analises/<str:analysis_id>/curriculo/comparacao/",
        AnalysisResumeComparisonView.as_view(),
        name="analises-curriculo-comparacao",
    ),
    path("historico/", ScoreHistoryView.as_view(), name="historico-list"),
]
