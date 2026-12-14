"""Root URL configuration for the CareerScore API."""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/v1/", include("core.urls")),
    path("api/v1/referencias/", include("references.urls")),
    path("api/v1/candidatos/", include("candidates.urls")),
    path("api/v1/integracoes/", include("integrations.urls")),
    path("api/v1/curriculo/", include("resumes.urls")),
    path("api/v1/vagas/", include("jobs.urls")),
    path("api/v1/", include("analyses.urls")),
]
