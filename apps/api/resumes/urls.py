from django.urls import path

from .views import (
    AtsAnalyzeView,
    CurriculoCompareView,
    CurriculoGenerateView,
    CurriculoValidateView,
)

urlpatterns = [
    path("ats/", AtsAnalyzeView.as_view(), name="curriculo-ats"),
    path("gerar/", CurriculoGenerateView.as_view(), name="curriculo-gerar"),
    path("validar/", CurriculoValidateView.as_view(), name="curriculo-validar"),
    path("comparar/", CurriculoCompareView.as_view(), name="curriculo-comparar"),
]
