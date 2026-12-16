from django.urls import path

from .views import (
    AreasReferenciaView,
    CompetenciasReferenciaView,
    FaixasCompatibilidadeReferenciaView,
    PlataformasReferenciaView,
    RecursosEstudoReferenciaView,
)

urlpatterns = [
    path("areas/", AreasReferenciaView.as_view(), name="referencias-areas"),
    path("competencias/", CompetenciasReferenciaView.as_view(), name="referencias-competencias"),
    path("plataformas/", PlataformasReferenciaView.as_view(), name="referencias-plataformas"),
    path("recursos-estudo/", RecursosEstudoReferenciaView.as_view(), name="referencias-recursos-estudo"),
    path(
        "faixas-compatibilidade/",
        FaixasCompatibilidadeReferenciaView.as_view(),
        name="referencias-faixas-compatibilidade",
    ),
]
