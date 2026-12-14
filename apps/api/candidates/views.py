"""DRF views and ViewSet for Candidate profiles, drafts, and form validation."""

from __future__ import annotations

from django.db.models import QuerySet
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.utils import get_client_id

from .models import CandidateProfile
from .serializers import CandidateProfileSerializer, CandidateProfileWriteSerializer
from .services import validar_candidato


class CandidateProfileViewSet(viewsets.ModelViewSet):
    """CRUD for candidate profiles and form drafts (replaces localStorage draftService)."""

    serializer_class = CandidateProfileSerializer
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def get_queryset(self) -> QuerySet[CandidateProfile]:
        qs = CandidateProfile.objects.all()
        client_id = get_client_id(self.request)
        if client_id:
            qs = qs.filter(client_id=client_id)
        draft_param = self.request.query_params.get("draft")
        if draft_param is not None:
            qs = qs.filter(is_draft=draft_param.lower() in {"1", "true", "sim"})
        return qs

    @extend_schema(
        summary="Criar perfil de candidato ou rascunho",
        request=CandidateProfileWriteSerializer,
        responses={201: CandidateProfileSerializer},
    )
    def create(self, request: Request, *args, **kwargs) -> Response:
        writer = CandidateProfileWriteSerializer(data=request.data)
        writer.is_valid(raise_exception=True)
        validated = writer.validated_data
        payload = validated["payload"]
        profile = CandidateProfile.objects.create(
            client_id=get_client_id(request),
            is_draft=validated["is_draft"],
            nome=payload.get("nome", ""),
            email=payload.get("email", ""),
            area_nome=(payload.get("areaInteresse") or {}).get("nome", ""),
            payload=payload,
        )
        return Response(CandidateProfileSerializer(profile).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="Atualizar perfil de candidato ou rascunho",
        request=CandidateProfileWriteSerializer,
        responses={200: CandidateProfileSerializer},
    )
    def update(self, request: Request, *args, **kwargs) -> Response:
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        incoming = request.data
        if partial and isinstance(incoming, dict):
            raw_cand = incoming.get("candidato") if isinstance(incoming.get("candidato"), dict) else {
                k: v for k, v in incoming.items() if k != "isDraft"
            }
            merged = {**instance.payload, **raw_cand}
            data_to_validate = {
                "isDraft": incoming.get("isDraft", instance.is_draft),
                "candidato": merged,
            }
        else:
            data_to_validate = incoming

        writer = CandidateProfileWriteSerializer(data=data_to_validate)
        writer.is_valid(raise_exception=True)
        validated = writer.validated_data
        payload = validated["payload"]
        instance.is_draft = validated["is_draft"]
        instance.nome = payload.get("nome", "")
        instance.email = payload.get("email", "")
        instance.area_nome = (payload.get("areaInteresse") or {}).get("nome", "")
        instance.payload = payload
        instance.save()
        return Response(CandidateProfileSerializer(instance).data)

    @extend_schema(
        summary="Listar perfis/rascunhos de candidato",
        parameters=[OpenApiParameter("draft", bool, description="Filtrar apenas rascunhos (true/false)")],
    )
    def list(self, request: Request, *args, **kwargs) -> Response:
        return super().list(request, *args, **kwargs)


class ValidateCandidateView(APIView):
    """Validates candidate form data mirroring validationService.ts."""

    @extend_schema(
        summary="Validar dados de formulário do candidato",
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        raw = request.data.get("candidato") if isinstance(request.data, dict) and isinstance(request.data.get("candidato"), dict) else request.data
        dados = raw if isinstance(raw, dict) else {}
        return Response(validar_candidato(dados))
