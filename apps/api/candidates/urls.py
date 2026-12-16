from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CandidateProfileViewSet, ValidateCandidateView

router = DefaultRouter()
router.register("", CandidateProfileViewSet, basename="candidatos")

urlpatterns = [
    path("validar/", ValidateCandidateView.as_view(), name="candidatos-validar"),
    path("", include(router.urls)),
]
