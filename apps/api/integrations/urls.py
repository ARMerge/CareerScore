from django.urls import path

from .views import CertificateSkillsView, GithubAnalyzeView

urlpatterns = [
    path("github/", GithubAnalyzeView.as_view(), name="integracoes-github"),
    path(
        "certificados/competencias/",
        CertificateSkillsView.as_view(),
        name="integracoes-certificados-competencias",
    ),
]
