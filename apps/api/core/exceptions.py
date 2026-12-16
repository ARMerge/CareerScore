"""Uniform DRF exception handling for CareerScore API."""

from __future__ import annotations

from typing import Any

from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler


class CareerScoreAPIError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "requisicao_invalida"
    default_detail = "Não foi possível processar a requisição."

    def __init__(
        self,
        erro: str,
        mensagem: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        detalhes: Any = None,
    ) -> None:
        self.erro = erro
        self.mensagem = mensagem
        self.status_code = status_code
        self.detalhes = detalhes
        super().__init__(detail=mensagem, code=erro)


def erro_response(
    erro: str,
    mensagem: str,
    status_code: int = status.HTTP_400_BAD_REQUEST,
    detalhes: Any = None,
) -> Response:
    payload: dict[str, Any] = {"erro": erro, "mensagem": mensagem}
    if detalhes is not None:
        payload["detalhes"] = detalhes
    return Response(payload, status=status_code)


def careerscore_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, CareerScoreAPIError):
        return erro_response(exc.erro, exc.mensagem, exc.status_code, exc.detalhes)

    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, ValidationError):
        return erro_response(
            erro="dados_invalidos",
            mensagem="Os dados enviados contêm erros de validação.",
            status_code=response.status_code,
            detalhes=response.data,
        )

    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)) or response.status_code == status.HTTP_401_UNAUTHORIZED:
        detail = response.data.get("detail") if isinstance(response.data, dict) else None
        return erro_response(
            erro="nao_autenticado",
            mensagem=str(detail) if isinstance(exc, AuthenticationFailed) and detail else "Autenticação necessária para acessar este recurso.",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    if isinstance(exc, PermissionDenied) or response.status_code == status.HTTP_403_FORBIDDEN:
        return erro_response(
            erro="acesso_negado",
            mensagem="Você não tem permissão para executar esta ação.",
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if isinstance(exc, NotFound) or response.status_code == status.HTTP_404_NOT_FOUND:
        return erro_response(
            erro="nao_encontrado",
            mensagem="Recurso não encontrado.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if isinstance(exc, Throttled) or response.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
        wait = getattr(exc, "wait", None)
        mensagem = (
            f"Limite de requisições excedido. Tente novamente em {int(wait)} segundos."
            if isinstance(wait, (int, float)) and wait > 0
            else "Limite de requisições excedido. Tente novamente em instantes."
        )
        return erro_response(
            erro="limite_requisicoes",
            mensagem=mensagem,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    if response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED:
        return erro_response(
            erro="metodo_nao_permitido",
            mensagem="Método HTTP não permitido para este endpoint.",
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    detail = response.data.get("detail") if isinstance(response.data, dict) else None
    return erro_response(
        erro="erro_requisicao",
        mensagem=str(detail) if detail else "Erro ao processar a requisição.",
        status_code=response.status_code,
    )
