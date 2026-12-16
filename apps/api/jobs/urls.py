from django.urls import path

from .views import VagasCompatibilidadeView, VagasProxyView, VagasRecomendacoesView

urlpatterns = [
    path("", VagasProxyView.as_view(), name="vagas-proxy"),
    path("recomendacoes/", VagasRecomendacoesView.as_view(), name="vagas-recomendacoes"),
    path("compatibilidade/", VagasCompatibilidadeView.as_view(), name="vagas-compatibilidade"),
]
