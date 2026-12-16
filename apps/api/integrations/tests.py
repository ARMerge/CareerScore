"""Tests for GitHub profile analysis and certificate skill detection."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from rest_framework.test import APITestCase


class IntegrationsAPITestCase(APITestCase):
    def test_certificate_competency_detection_single_and_batch(self):
        resp = self.client.post(
            "/api/v1/integracoes/certificados/competencias/",
            {"texto": "Certificado de conclusão em Node.js, React, TypeScript e SQL"},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        comps = resp.data["competencias"]
        self.assertIn("react", comps)
        self.assertIn("node.js", comps)
        self.assertNotIn("node", comps)

        batch = self.client.post(
            "/api/v1/integracoes/certificados/competencias/",
            {"textosPorCertificado": {"cert-1": "Curso prático de Python e Docker"}},
            format="json",
        )
        self.assertEqual(batch.status_code, 200)
        self.assertIn("python", batch.data["competenciasPorCertificado"]["cert-1"])
        self.assertIn("docker", batch.data["competenciasPorCertificado"]["cert-1"])

    def test_github_invalid_url(self):
        resp = self.client.post(
            "/api/v1/integracoes/github/",
            {"url": "https://example.com/not-github"},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.data["encontrado"])
        self.assertIn("erro", resp.data)

    @patch("integrations.services.requests.get")
    def test_github_profile_success(self, mock_get):
        now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

        def side_effect(url, **kwargs):
            r = MagicMock()
            r.ok = True
            r.status_code = 200
            if url.endswith("/users/anasouza"):
                r.json.return_value = {"public_repos": 4}
            elif "/repos?per_page=100" in url:
                r.json.return_value = [
                    {
                        "name": "careerscore-ui",
                        "description": "Aplicação web em React e TypeScript",
                        "html_url": "https://github.com/anasouza/careerscore-ui",
                        "language": "TypeScript",
                        "pushed_at": now_iso,
                        "stargazers_count": 5,
                        "size": 120,
                        "fork": False,
                    }
                ]
            else:
                r.json.return_value = {"name": "anasouza"}
            return r

        mock_get.side_effect = side_effect
        resp = self.client.post(
            "/api/v1/integracoes/github/",
            {"url": "https://github.com/anasouza"},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data["encontrado"])
        self.assertEqual(resp.data["totalRepositoriosPublicos"], 4)
        self.assertTrue(resp.data["temReadmePerfil"])
        self.assertEqual(len(resp.data["repositoriosDestaque"]), 1)
