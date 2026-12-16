"""Tests for external JWT authentication (ADR 0004), rate throttling (ADR 0005), and layering rules."""

from __future__ import annotations

import ast
import base64
import json
import time
from pathlib import Path

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APITestCase

from core.authentication import encode_hs256_jwt

TEST_JWT_SECRET = "test-jwt-secret-key-for-careerscore"
TEST_JWT_ISSUER = "https://auth.careerscore.test"
TEST_JWT_AUDIENCE = "careerscore-api"


def make_auth_headers(
    sub: str,
    *,
    secret: str = TEST_JWT_SECRET,
    issuer: str = TEST_JWT_ISSUER,
    audience: str = TEST_JWT_AUDIENCE,
    exp_offset_seconds: int = 3600,
    email: str = "",
) -> dict[str, str]:
    payload: dict[str, object] = {
        "sub": sub,
        "iss": issuer,
        "aud": audience,
        "exp": int(time.time()) + exp_offset_seconds,
    }
    if email:
        payload["email"] = email
    token = encode_hs256_jwt(payload, secret)
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}


@override_settings(
    JWT_SECRET=TEST_JWT_SECRET,
    JWT_ISSUER=TEST_JWT_ISSUER,
    JWT_AUDIENCE=TEST_JWT_AUDIENCE,
)
class ExternalJWTAuthenticationTests(APITestCase):
    def setUp(self) -> None:
        cache.clear()

    def test_valid_jwt_authenticates_user(self):
        resp = self.client.get("/api/v1/candidatos/", **make_auth_headers("user-1"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data, [])

    def test_missing_jwt_returns_401_uniform_envelope(self):
        resp = self.client.get("/api/v1/candidatos/")
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.data["erro"], "nao_autenticado")
        self.assertIn("mensagem", resp.data)

    def test_expired_jwt_returns_401(self):
        resp = self.client.get("/api/v1/candidatos/", **make_auth_headers("user-1", exp_offset_seconds=-10))
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.data["erro"], "nao_autenticado")

    def test_invalid_signature_returns_401(self):
        resp = self.client.get("/api/v1/candidatos/", **make_auth_headers("user-1", secret="wrong-secret"))
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.data["erro"], "nao_autenticado")

    def test_wrong_issuer_and_audience_return_401(self):
        bad_iss = self.client.get("/api/v1/candidatos/", **make_auth_headers("user-1", issuer="https://evil.test"))
        self.assertEqual(bad_iss.status_code, 401)
        self.assertEqual(bad_iss.data["erro"], "nao_autenticado")

        bad_aud = self.client.get("/api/v1/candidatos/", **make_auth_headers("user-1", audience="other-api"))
        self.assertEqual(bad_aud.status_code, 401)
        self.assertEqual(bad_aud.data["erro"], "nao_autenticado")

    def test_alg_none_token_is_rejected(self):
        header = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        payload = (
            base64.urlsafe_b64encode(
                json.dumps({"sub": "attacker", "exp": int(time.time()) + 3600}).encode()
            )
            .rstrip(b"=")
            .decode()
        )
        fake_token = f"{header}.{payload}.sig"
        resp = self.client.get("/api/v1/candidatos/", HTTP_AUTHORIZATION=f"Bearer {fake_token}")
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.data["erro"], "nao_autenticado")

    def test_malformed_authorization_header_returns_401(self):
        resp = self.client.get("/api/v1/candidatos/", HTTP_AUTHORIZATION="Basic dXNlcjpwYXNz")
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.data["erro"], "nao_autenticado")


class RateThrottlingTests(APITestCase):
    def setUp(self) -> None:
        cache.clear()

    def tearDown(self) -> None:
        cache.clear()

    @override_settings(
        REST_FRAMEWORK={
            "DEFAULT_AUTHENTICATION_CLASSES": ["core.authentication.ExternalJWTAuthentication"],
            "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
            "DEFAULT_THROTTLE_CLASSES": [
                "core.throttling.AnonIPRateThrottle",
                "core.throttling.AuthenticatedUserRateThrottle",
            ],
            "DEFAULT_THROTTLE_RATES": {
                "anon": "2/minute",
                "user": "5/minute",
                "jsearch": "1/minute",
            },
            "EXCEPTION_HANDLER": "core.exceptions.careerscore_exception_handler",
            "UNAUTHENTICATED_USER": None,
        },
        JSEARCH_API_KEY="",
    )
    def test_anonymous_ip_throttle_and_jsearch_throttle(self):
        # First 2 calls succeed on /health/
        self.assertEqual(self.client.get("/api/v1/health/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/health/").status_code, 200)
        # 3rd call hits anon IP limit
        throttled = self.client.get("/api/v1/health/")
        self.assertEqual(throttled.status_code, 429)
        self.assertEqual(throttled.data["erro"], "limite_requisicoes")

        cache.clear()
        # JSearch proxy allows 1/minute
        first_vagas = self.client.get("/api/v1/vagas/?area=tecnologia")
        self.assertEqual(first_vagas.status_code, 503)
        second_vagas = self.client.get("/api/v1/vagas/?area=tecnologia")
        self.assertEqual(second_vagas.status_code, 429)
        self.assertEqual(second_vagas.data["erro"], "limite_requisicoes")


class LayeringArchitectureTests(SimpleTestCase):
    """Architectural guard enforcing skills/api/SKILL.md layering boundaries."""

    API_ROOT = Path(__file__).resolve().parent.parent

    def test_domain_services_have_no_django_or_orm_imports(self):
        service_files = [
            self.API_ROOT / "analyses" / "services.py",
            self.API_ROOT / "candidates" / "services.py",
            self.API_ROOT / "integrations" / "services.py",
            self.API_ROOT / "resumes" / "services.py",
            self.API_ROOT / "references" / "services.py",
            self.API_ROOT / "jobs" / "services" / "compatibility.py",
            self.API_ROOT / "jobs" / "services" / "normalizers.py",
            self.API_ROOT / "jobs" / "services" / "providers.py",
            self.API_ROOT / "jobs" / "services" / "recommendations.py",
            self.API_ROOT / "core" / "utils.py",
        ]
        for path in service_files:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertFalse(
                            alias.name.startswith(("django", "rest_framework")),
                            f"{path.relative_to(self.API_ROOT)} must not import {alias.name}",
                        )
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    self.assertFalse(
                        mod.startswith(("django", "rest_framework")) or mod.endswith(".models") or mod == "models",
                        f"{path.relative_to(self.API_ROOT)} must not import from {mod}",
                    )

    def test_views_do_not_access_django_orm_directly(self):
        view_files = list(self.API_ROOT.glob("*/views.py"))
        self.assertTrue(len(view_files) >= 6)
        for path in view_files:
            source = path.read_text(encoding="utf-8")
            self.assertNotIn(".objects", source, f"{path.relative_to(self.API_ROOT)} must use repositories, not .objects")
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    self.assertFalse(
                        mod == "models" or mod.endswith(".models"),
                        f"{path.relative_to(self.API_ROOT)} must not import ORM models directly ({mod})",
                    )
