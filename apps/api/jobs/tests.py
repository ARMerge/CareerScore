"""Tests for JSearch proxy, 24h DB cache, MockJobProvider fallback, and 15-dim compatibility."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from candidates.tests import sample_candidate_payload
from jobs.models import JobSearchCache
from jobs.services.providers import JobAggregatorService, MockJobProvider


class JobsAPITestCase(APITestCase):
    def setUp(self) -> None:
        cache.clear()
    @override_settings(JSEARCH_API_KEY="")
    def test_vagas_proxy_missing_key_returns_503(self):
        resp = self.client.get("/api/v1/vagas/?area=tecnologia")
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.data["erro"], "chave_ausente")

    @override_settings(JSEARCH_API_KEY="fake-key")
    @patch("jobs.services.providers.requests.get")
    def test_vagas_proxy_quota_429(self, mock_get):
        r = MagicMock()
        r.status_code = 429
        r.ok = False
        mock_get.return_value = r

        resp = self.client.get("/api/v1/vagas/?cargo=Desenvolvedor")
        self.assertEqual(resp.status_code, 429)
        self.assertEqual(resp.data["erro"], "cota_excedida")

    @override_settings(JSEARCH_API_KEY="fake-key")
    @patch("jobs.services.providers.requests.get")
    def test_vagas_proxy_success_and_cache_control(self, mock_get):
        today_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        r = MagicMock()
        r.status_code = 200
        r.ok = True
        r.json.return_value = {
            "status": "OK",
            "data": [
                {
                    "job_id": "j1",
                    "job_title": "Estágio Front-end React",
                    "employer_name": "Acme Tech",
                    "job_description": "Atuação com React, TypeScript e Git.",
                    "job_is_remote": True,
                    "job_country": "BR",
                    "job_posted_at_datetime_utc": today_iso,
                    "job_apply_link": "https://example.com/j1",
                }
            ],
        }
        mock_get.return_value = r

        resp = self.client.get("/api/v1/vagas/?cargo=Front-end&modalidade=Remoto")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["vagas"]), 1)
        self.assertEqual(resp.data["diagnostico"]["finais"], 1)
        self.assertIn("s-maxage=86400", resp["Cache-Control"])

    @override_settings(JSEARCH_API_KEY="")
    def test_recomendacoes_falls_back_to_mock_without_caching(self):
        resp = self.client.post(
            "/api/v1/vagas/recomendacoes/",
            {"candidato": sample_candidate_payload()},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["metaVagas"]["statusFonteReal"], "falhou")
        self.assertIn("chave_ausente", resp.data["metaVagas"]["codigosErro"])
        self.assertEqual(JobSearchCache.objects.count(), 0)

    @override_settings(JSEARCH_API_KEY="fake-key")
    @patch("jobs.services.providers.requests.get")
    def test_recomendacoes_caches_non_empty_real_results(self, mock_get):
        today_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        r = MagicMock()
        r.status_code = 200
        r.ok = True
        r.json.return_value = {
            "status": "OK",
            "data": [
                {
                    "job_id": "real-1",
                    "job_title": "Estágio em Desenvolvimento Front-end",
                    "employer_name": "Tech BR",
                    "job_description": "Desenvolvimento de software com React, TypeScript e Git.",
                    "job_is_remote": True,
                    "job_country": "BR",
                    "job_posted_at_datetime_utc": today_iso,
                    "job_required_skills": ["React", "Git"],
                    "job_apply_link": "https://example.com/real-1",
                }
            ],
        }
        mock_get.return_value = r

        cand = sample_candidate_payload()
        first = self.client.post("/api/v1/vagas/recomendacoes/", {"candidato": cand}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertFalse(first.data["metaVagas"]["deCache"])
        self.assertEqual(len(first.data["recomendacoes"]), 1)
        self.assertEqual(JobSearchCache.objects.count(), 1)

        second = self.client.post("/api/v1/vagas/recomendacoes/", {"candidato": cand}, format="json")
        self.assertEqual(second.status_code, 200)
        self.assertTrue(second.data["metaVagas"]["deCache"])
        self.assertEqual(mock_get.call_count, 1)

    def test_standalone_compatibilidade_15_dimensions(self):
        cand = sample_candidate_payload()
        vaga = {
            "id": "v-test",
            "fonte": {"id": "mock", "nome": "Demo", "tipo": "demonstracao"},
            "titulo": "Estágio Front-end",
            "empresa": "Acme",
            "descricao": "React e Git",
            "areaId": "tecnologia",
            "cargoNormalizado": "Desenvolvedor Front-end",
            "senioridade": "Estágio",
            "senioridadesPossiveis": ["Estágio"],
            "senioridadeInformada": True,
            "tipoContrato": "Estágio",
            "localizacao": {"pais": "Brasil"},
            "modalidade": "Remoto",
            "modalidadeInformada": True,
            "publico": "geral",
            "beneficios": [],
            "requisitosObrigatorios": [
                {"id": "r1", "nome": "React", "tipo": "competencia_tecnica", "obrigatorio": True},
                {"id": "r2", "nome": "Comunicação", "tipo": "competencia_comportamental", "obrigatorio": True},
            ],
            "requisitosDesejaveis": [],
            "formacaoRequerida": ["Ciência da Computação"],
            "experienciaMinimaMeses": 0,
            "idiomasExigidos": [{"idioma": "Inglês", "nivelMinimo": "Intermediário", "obrigatorio": False}],
            "consultadaEm": "2026-07-01T00:00:00Z",
            "status": "demonstracao",
            "confiabilidadeDados": {"nivel": "alta", "motivo": "ok"},
        }
        resp = self.client.post(
            "/api/v1/vagas/compatibilidade/",
            {"candidato": cand, "vaga": vaga},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["dimensoes"]), 15)
        self.assertGreaterEqual(resp.data["compatibilidadeGeral"], 80)
        self.assertGreaterEqual(resp.data["confiabilidade"]["percentual"], 60)
        self.assertEqual(resp.data["recomendacaoCandidatura"], "recomendada")

    def test_aggregator_service_works_with_in_memory_cache_store(self):
        class InMemoryCache:
            def __init__(self):
                self.data = {}

            def get_valid(self, cache_key):
                return self.data.get(cache_key)

            def save(self, cache_key, *, filters, vagas, ttl_hours=24):
                self.data[cache_key] = {"vagas": vagas, "consultadoEm": "2026-12-16T00:00:00Z"}

        class FakeRealProvider:
            id = "real"
            nome = "Fake Real"
            tipo = "real"

            def __init__(self):
                self.calls = 0

            def buscar(self, filtros):
                self.calls += 1
                return {
                    "sucesso": True,
                    "vagas": [
                        {
                            "id": "r1",
                            "titulo": "Dev React",
                            "empresa": "Acme",
                            "areaId": "tecnologia",
                            "fonte": {"id": "real", "nome": "Fake Real", "tipo": "real"},
                            "status": "ativa",
                        }
                    ],
                }

        store = InMemoryCache()
        provider = FakeRealProvider()
        agg = JobAggregatorService(providers=[provider, MockJobProvider()], cache_store=store)

        first = agg.buscar({"areaId": "tecnologia"})
        self.assertFalse(first["deCache"])
        self.assertEqual(provider.calls, 1)
        self.assertEqual(len(store.data), 1)

        second = agg.buscar({"areaId": "tecnologia"})
        self.assertTrue(second["deCache"])
        self.assertEqual(provider.calls, 1)
