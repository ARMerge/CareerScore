"""Thin DRF views and ViewSet for Candidate profiles, drafts, and form validation."""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.authentication import get_authenticated_owner_id

from .serializers import CandidateProfileSerializer, CandidateProfileWriteSerializer
from .use_cases import (
    atualizar_perfil_candidato,
    criar_perfil_candidato,
    listar_perfis_candidato,
    obter_perfil_candidato,
    remover_perfil_candidato,
    validar_dados_candidato,
)


class CandidateProfileViewSet(viewsets.ViewSet):
    """CRUD for authenticated user candidate profiles and form drafts (ADR 0004/0005)."""

    permission_classes = [IsAuthenticated]
    serializer_class = CandidateProfileSerializer

    @extend_schema(
        summary="Listar perfis/rascunhos do usuário autenticado",
        parameters=[OpenApiParameter("draft", bool, description="Filtrar apenas rascunhos (true/false)")],
        responses={200: CandidateProfileSerializer(many=True)},
    )
    def list(self, request: Request) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        draft_param = request.query_params.get("draft")
        is_draft = draft_param.lower() in {"1", "true", "sim"} if draft_param is not None else None
        profiles = listar_perfis_candidato(owner_id=owner_id, is_draft=is_draft)
        return Response(CandidateProfileSerializer(profiles, many=True).data)

    @extend_schema(
        summary="Obter perfil de candidato ou rascunho por ID",
        parameters=[OpenApiParameter("id", OpenApiTypes.UUID, OpenApiParameter.PATH)],
        responses={200: CandidateProfileSerializer},
    )
    def retrieve(self, request: Request, pk: str = "") -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        profile = obter_perfil_candidato(owner_id=owner_id, candidate_id=pk)
        return Response(CandidateProfileSerializer(profile).data)

    @extend_schema(
        summary="Criar perfil de candidato ou rascunho",
        request=CandidateProfileWriteSerializer,
        responses={201: CandidateProfileSerializer},
    )
    def create(self, request: Request) -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        writer = CandidateProfileWriteSerializer(data=request.data)
        writer.is_valid(raise_exception=True)
        validated = writer.validated_data
        profile = criar_perfil_candidato(
            owner_id=owner_id,
            is_draft=validated["is_draft"],
            payload=validated["payload"],
        )
        return Response(CandidateProfileSerializer(profile).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        summary="Substituir perfil de candidato ou rascunho",
        parameters=[OpenApiParameter("id", OpenApiTypes.UUID, OpenApiParameter.PATH)],
        request=CandidateProfileWriteSerializer,
        responses={200: CandidateProfileSerializer},
    )
    def update(self, request: Request, pk: str = "") -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        writer = CandidateProfileWriteSerializer(data=request.data)
        writer.is_valid(raise_exception=True)
        validated = writer.validated_data
        profile = atualizar_perfil_candidato(
            owner_id=owner_id,
            candidate_id=pk,
            incoming={"isDraft": validated["is_draft"], "candidato": validated["payload"]},
            partial=False,
        )
        return Response(CandidateProfileSerializer(profile).data)

    @extend_schema(
        summary="Atualizar parcialmente perfil de candidato ou rascunho",
        parameters=[OpenApiParameter("id", OpenApiTypes.UUID, OpenApiParameter.PATH)],
        request=CandidateProfileWriteSerializer,
        responses={200: CandidateProfileSerializer},
    )
    def partial_update(self, request: Request, pk: str = "") -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        incoming = request.data if isinstance(request.data, dict) else {}
        profile = atualizar_perfil_candidato(
            owner_id=owner_id,
            candidate_id=pk,
            incoming=incoming,
            partial=True,
        )
        return Response(CandidateProfileSerializer(profile).data)

    @extend_schema(
        summary="Remover perfil de candidato ou rascunho",
        parameters=[OpenApiParameter("id", OpenApiTypes.UUID, OpenApiParameter.PATH)],
        responses={204: None},
    )
    def destroy(self, request: Request, pk: str = "") -> Response:
        owner_id = get_authenticated_owner_id(request) or ""
        remover_perfil_candidato(owner_id=owner_id, candidate_id=pk)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ValidateCandidateView(APIView):
    """Stateless candidate form validation mirroring apps/web/src/services/validationService.ts."""

    permission_classes = [AllowAny]

    @extend_schema(
        summary="Validar dados de formulário do candidato",
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT},
    )
    def post(self, request: Request) -> Response:
        return Response(validar_dados_candidato(request.data))
