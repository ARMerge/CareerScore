from django.contrib import admin

from .models import CareerAnalysis


@admin.register(CareerAnalysis)
class CareerAnalysisAdmin(admin.ModelAdmin):
    list_display = (
        "analysis_code",
        "nome_candidato",
        "area_nome",
        "score_empregabilidade",
        "versao_score",
        "client_id",
        "created_at",
    )
    list_filter = ("versao_score", "area_nome")
    search_fields = ("analysis_code", "nome_candidato", "client_id")
