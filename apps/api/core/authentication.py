"""External Identity Provider JWT verification (ADR 0004).

CareerScore never stores passwords and never trusts user IDs from request bodies,
query parameters, or unverified headers. Authenticated requests carry a standard
Bearer JWT verified for signature, issuer, audience, expiry, and subject (`sub`).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

if TYPE_CHECKING:
    from rest_framework.request import Request


@dataclass(frozen=True)
class AuthenticatedUser:
    """Lightweight authenticated principal mapped from a verified external JWT `sub`."""

    id: str
    email: str = ""
    claims: dict[str, Any] = field(default_factory=dict)

    @property
    def pk(self) -> str:
        return self.id

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def is_anonymous(self) -> bool:
        return False

    @property
    def is_active(self) -> bool:
        return True


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    try:
        return base64.urlsafe_b64decode(segment + padding)
    except Exception as exc:
        raise AuthenticationFailed("Token de autenticação malformado.") from exc


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def encode_hs256_jwt(payload: dict[str, Any], secret: str) -> str:
    """Utility helper to create HS256 JWTs (primarily for local dev and automated tests)."""
    header = {"alg": "HS256", "typ": "JWT"}
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_and_verify_jwt(
    token: str,
    *,
    secret: str = "",
    jwks_url: str = "",
    public_key: str = "",
    issuer: str = "",
    audience: str = "",
    algorithms: tuple[str, ...] = ("HS256", "RS256"),
    leeway_seconds: int = 0,
    now: float | None = None,
) -> dict[str, Any]:
    """Verify JWT signature, expiry, issuer, audience, and subject claim."""
    parts = token.split(".")
    if len(parts) != 3 or not all(parts):
        raise AuthenticationFailed("Token de autenticação inválido.")

    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise AuthenticationFailed("Token de autenticação inválido.") from exc

    if not isinstance(header, dict) or not isinstance(payload, dict):
        raise AuthenticationFailed("Token de autenticação inválido.")

    alg = str(header.get("alg") or "")
    if not alg or alg.lower() == "none" or alg not in algorithms:
        raise AuthenticationFailed("Algoritmo de token não suportado.")

    if alg == "HS256":
        if not secret:
            raise AuthenticationFailed("Provedor de autenticação não configurado.")
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            raise AuthenticationFailed("Assinatura do token inválida.")
    else:
        payload = _verify_asymmetric_jwt(
            token,
            alg=alg,
            jwks_url=jwks_url,
            public_key=public_key,
            issuer=issuer,
            audience=audience,
            leeway_seconds=leeway_seconds,
        )

    current_ts = time.time() if now is None else now
    exp = payload.get("exp")
    if not isinstance(exp, (int, float)):
        raise AuthenticationFailed("Token sem data de expiração.")
    if current_ts > float(exp) + leeway_seconds:
        raise AuthenticationFailed("Token de autenticação expirado.")

    nbf = payload.get("nbf")
    if nbf is not None:
        if not isinstance(nbf, (int, float)) or current_ts + leeway_seconds < float(nbf):
            raise AuthenticationFailed("Token de autenticação ainda não está ativo.")

    if issuer:
        if payload.get("iss") != issuer:
            raise AuthenticationFailed("Emissor do token inválido.")

    if audience:
        token_aud = payload.get("aud")
        aud_matches = (
            token_aud == audience
            if isinstance(token_aud, str)
            else isinstance(token_aud, list) and audience in token_aud
        )
        if not aud_matches:
            raise AuthenticationFailed("Audiência do token inválida.")

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub.strip():
        raise AuthenticationFailed("Token sem identificador de usuário válido.")

    return payload


def _verify_asymmetric_jwt(
    token: str,
    *,
    alg: str,
    jwks_url: str,
    public_key: str,
    issuer: str,
    audience: str,
    leeway_seconds: int,
) -> dict[str, Any]:
    try:
        import jwt as pyjwt  # type: ignore[import-not-found]
    except ImportError as exc:
        raise AuthenticationFailed(
            "Verificação assimétrica de JWT requer PyJWT instalado no ambiente."
        ) from exc

    key: Any = public_key
    if not key and jwks_url:
        try:
            jwk_client = pyjwt.PyJWKClient(jwks_url)
            key = jwk_client.get_signing_key_from_jwt(token).key
        except Exception as exc:
            raise AuthenticationFailed("Não foi possível validar a chave pública do token.") from exc

    if not key:
        raise AuthenticationFailed("Chave pública ou JWKS do provedor não configurada.")

    try:
        decoded = pyjwt.decode(
            token,
            key=key,
            algorithms=[alg],
            issuer=issuer or None,
            audience=audience or None,
            leeway=leeway_seconds,
            options={"require": ["exp", "sub"]},
        )
    except Exception as exc:
        raise AuthenticationFailed("Token de autenticação inválido ou expirado.") from exc

    if not isinstance(decoded, dict):
        raise AuthenticationFailed("Token de autenticação inválido.")
    return decoded


class ExternalJWTAuthentication(BaseAuthentication):
    """DRF authentication backend verifying external identity provider Bearer JWTs."""

    keyword = "Bearer"

    def authenticate(self, request: Request) -> tuple[AuthenticatedUser, dict[str, Any]] | None:
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return None

        parts = auth_header.strip().split()
        if len(parts) != 2 or parts[0].lower() != self.keyword.lower():
            raise AuthenticationFailed("Cabeçalho Authorization deve usar o formato 'Bearer <token>'.")

        token = parts[1]
        claims = decode_and_verify_jwt(
            token,
            secret=getattr(settings, "JWT_SECRET", ""),
            jwks_url=getattr(settings, "JWT_JWKS_URL", ""),
            public_key=getattr(settings, "JWT_PUBLIC_KEY", ""),
            issuer=getattr(settings, "JWT_ISSUER", ""),
            audience=getattr(settings, "JWT_AUDIENCE", ""),
            algorithms=tuple(getattr(settings, "JWT_ALGORITHMS", ("HS256", "RS256"))),
            leeway_seconds=int(getattr(settings, "JWT_LEEWAY_SECONDS", 0)),
        )
        user = AuthenticatedUser(
            id=str(claims["sub"]).strip(),
            email=str(claims.get("email") or "").strip(),
            claims=claims,
        )
        return user, claims

    def authenticate_header(self, request: Request) -> str:
        return self.keyword


def get_authenticated_owner_id(request: Request) -> str | None:
    """Return the verified user ID for authenticated requests, or None for anonymous mode."""
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        owner_id = str(getattr(user, "id", "") or "").strip()
        return owner_id or None
    return None
