"""End-to-end tests for career analyses, anonymous mode (ADR 0005), and cross-user 404 isolation (ADR 0004)."""

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from candidates.tests import sample_candidate_payload
from core.tests import TEST_JWT_AUDIENCE, TEST_JWT_ISSUER, TEST_JWT_SECRET, make_auth_headers

from .models import CareerAnalysis


@override_settings(
    JWT_SECRET=TEST_JWT_SECRET,
    JWT_ISSUER=TEST_JWT_ISSUER,
    JWT_AUDIENCE=TEST_JWT_AUDIENCE,
    JSEARCH_API_KEY="",
)
class AnalysesAPITestCase(APITestCase):
    def setUp(self) -> None:
        cache.clear()

    def test_anonymous_analysis_runs_statelessly_without_server_persistence(self):
        cand = sample_candidate_payload()
        resp = self.client.post(
            "/api/v1/analises/",
            {
                "candidato": cand,
                "textoCurriculo": "Ana Souza\nana@example.com\nResumo\nFormação UFPB\nHabilidades React Git",
                "consultarGithub": False,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.data["persistido"])
        self.assertIsNone(resp.data["id"])
        self.assertEqual(resp.data["analise"]["versaoScore"], "v2")
        self.assertGreater(resp.data["analise"]["scoreEmpregabilidade"], 0)
        # ADR 0005: anonymous analysis must NOT persist anything on the server
        self.assertEqual(CareerAnalysis.objects.count(), 0)

        # Anonymous cannot list stored analyses or history
        self.assertEqual(self.client.get("/api/v1/analises/").status_code, 401)
        self.assertEqual(self.client.get("/api/v1/historico/").status_code, 401)

    def test_anonymous_cannot_reference_stored_candidate_id(self):
        headers_a = make_auth_headers("user-a")
        created_cand = self.client.post(
            "/api/v1/candidatos/",
            {"candidato": sample_candidate_payload()},
            format="json",
            **headers_a,
        )
        cand_id = created_cand.data["id"]

        resp = self.client.post(
            "/api/v1/analises/",
            {"candidatoId": cand_id, "consultarGithub": False},
            format="json",
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.data["erro"], "nao_autenticado")

    def test_full_authenticated_analysis_lifecycle(self):
        headers = make_auth_headers("user-e2e")
        cand = sample_candidate_payload()

        # 1. Create persisted analysis
        create_resp = self.client.post(
            "/api/v1/analises/",
            {
                "candidato": cand,
                "textoCurriculo": "Ana Souza\nana@example.com\nResumo\nExperiência\nFormação UFPB\nHabilidades React Git",
                "textosCertificados": {"cert-1": "Certificado React e TypeScript"},
                "consultarGithub": False,
            },
            format="json",
            **headers,
        )
        self.assertEqual(create_resp.status_code, 201)
        self.assertTrue(create_resp.data["persistido"])
        analysis_id = create_resp.data["id"]
        self.assertEqual(create_resp.data["analise"]["versaoScore"], "v2")
        self.assertGreater(create_resp.data["analise"]["scoreEmpregabilidade"], 0)
        self.assertEqual(len(create_resp.data["analise"]["checklistPerfil"]), 11)
        self.assertIn("react", create_resp.data["contextoExterno"]["competenciasPorCertificado"]["cert-1"])

        # 2. Retrieve analysis & history
        detail = self.client.get(f"/api/v1/analises/{analysis_id}/", **headers)
        self.assertEqual(detail.status_code, 200)

        history = self.client.get("/api/v1/historico/", **headers)
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.data["historico"]), 1)

        # 3. Toggle action-plan task completion
        first_task_id = create_resp.data["analise"]["planoAcao"][0]["idPlano"]
        toggle = self.client.patch(
            f"/api/v1/analises/{analysis_id}/plano-acao/{first_task_id}/",
            {"concluida": True},
            format="json",
            **headers,
        )
        self.assertEqual(toggle.status_code, 200)
        self.assertTrue(toggle.data["tarefasConcluidas"][first_task_id])
        self.assertEqual(toggle.data["totalConcluidas"], 1)

        # 4. Benchmark for analysis
        bench = self.client.get(f"/api/v1/analises/{analysis_id}/benchmark/", **headers)
        self.assertEqual(bench.status_code, 200)
        self.assertEqual(bench.data["mediaArea"], 65)
        self.assertGreaterEqual(bench.data["percentil"], 8)

        # 5. Edit, compare, and restore optimized resume
        curriculo = create_resp.data["curriculoOtimizado"]
        curriculo_editado = {**curriculo, "resumoProfissional": "Resumo revisado manualmente pela candidata."}
        put_curr = self.client.put(
            f"/api/v1/analises/{analysis_id}/curriculo/",
            {"curriculo": curriculo_editado},
            format="json",
            **headers,
        )
        self.assertEqual(put_curr.status_code, 200)
        self.assertTrue(put_curr.data["foiEditado"])
        self.assertIn("atsOtimizado", put_curr.data)

        comp = self.client.get(f"/api/v1/analises/{analysis_id}/curriculo/comparacao/", **headers)
        self.assertEqual(comp.status_code, 200)
        self.assertEqual(len(comp.data["comparacao"]["secoes"]), 8)
        self.assertIn("comparacaoNotasAts", comp.data)

        restore = self.client.delete(f"/api/v1/analises/{analysis_id}/curriculo/", **headers)
        self.assertEqual(restore.status_code, 200)
        self.assertFalse(restore.data["foiEditado"])

        # 6. Refresh jobs endpoint
        refresh = self.client.post(f"/api/v1/analises/{analysis_id}/atualizar-vagas/", {}, format="json", **headers)
        self.assertEqual(refresh.status_code, 200)
        self.assertIn("metaVagas", refresh.data)

    def test_cross_user_404_isolation_across_all_analysis_endpoints(self):
        headers_a = make_auth_headers("user-a")
        headers_b = make_auth_headers("user-b")

        # User A creates a candidate and an analysis
        cand_a = self.client.post(
            "/api/v1/candidatos/",
            {"candidato": sample_candidate_payload()},
            format="json",
            **headers_a,
        )
        cand_a_id = cand_a.data["id"]

        created = self.client.post(
            "/api/v1/analises/",
            {"candidatoId": cand_a_id, "consultarGithub": False},
            format="json",
            **headers_a,
        )
        self.assertEqual(created.status_code, 201)
        analysis_uuid = created.data["id"]
        analysis_code = created.data["idAnalise"]
        first_task_id = created.data["analise"]["planoAcao"][0]["idPlano"]

        # User B sees empty lists
        self.assertEqual(self.client.get("/api/v1/analises/", **headers_b).data["analises"], [])
        self.assertEqual(self.client.get("/api/v1/historico/", **headers_b).data["historico"], [])

        # User B gets 404 (never 403) on EVERY User A resource
        for resp in [
            self.client.get(f"/api/v1/analises/{analysis_uuid}/", **headers_b),
            self.client.get(f"/api/v1/analises/{analysis_code}/", **headers_b),
            self.client.post(f"/api/v1/analises/{analysis_uuid}/reanalisar/", {"consultarGithub": False}, format="json", **headers_b),
            self.client.post(f"/api/v1/analises/{analysis_uuid}/atualizar-vagas/", {}, format="json", **headers_b),
            self.client.patch(
                f"/api/v1/analises/{analysis_uuid}/plano-acao/{first_task_id}/",
                {"concluida": True},
                format="json",
                **headers_b,
            ),
            self.client.get(f"/api/v1/analises/{analysis_uuid}/benchmark/", **headers_b),
            self.client.get(f"/api/v1/analises/{analysis_uuid}/curriculo/", **headers_b),
            self.client.put(f"/api/v1/analises/{analysis_uuid}/curriculo/", {"curriculo": {}}, format="json", **headers_b),
            self.client.delete(f"/api/v1/analises/{analysis_uuid}/curriculo/", **headers_b),
            self.client.get(f"/api/v1/analises/{analysis_uuid}/curriculo/comparacao/", **headers_b),
            self.client.post(
                "/api/v1/analises/",
                {"candidatoId": cand_a_id, "consultarGithub": False},
                format="json",
                **headers_b,
            ),
        ]:
            self.assertEqual(resp.status_code, 404)
            self.assertEqual(resp.data["erro"], "nao_encontrado")

        # Anonymous gets 401 on all persisted detail endpoints
        for anon_resp in [
            self.client.get(f"/api/v1/analises/{analysis_uuid}/"),
            self.client.post(f"/api/v1/analises/{analysis_uuid}/reanalisar/", {}, format="json"),
            self.client.post(f"/api/v1/analises/{analysis_uuid}/atualizar-vagas/", {}, format="json"),
            self.client.patch(f"/api/v1/analises/{analysis_uuid}/plano-acao/{first_task_id}/", {"concluida": True}, format="json"),
            self.client.get(f"/api/v1/analises/{analysis_uuid}/benchmark/"),
            self.client.get(f"/api/v1/analises/{analysis_uuid}/curriculo/"),
            self.client.put(f"/api/v1/analises/{analysis_uuid}/curriculo/", {"curriculo": {}}, format="json"),
            self.client.delete(f"/api/v1/analises/{analysis_uuid}/curriculo/"),
            self.client.get(f"/api/v1/analises/{analysis_uuid}/curriculo/comparacao/"),
        ]:
            self.assertEqual(anon_resp.status_code, 401)
            self.assertEqual(anon_resp.data["erro"], "nao_autenticado")

    def test_exploration_suggestions_and_reanalyze_with_suggestion(self):
        headers = make_auth_headers("user-explore")
        cand = sample_candidate_payload(
            objetivoProfissional={
                "modo": "exploracao",
                "opcoes": [],
                "preferenciasExploracao": {"interesses": ["tecnologia", "dados", "programacao"]},
            }
        )
        # Stateless career suggestions work anonymously
        sugs_resp = self.client.post("/api/v1/analises/sugestoes-carreira/", {"candidato": cand}, format="json")
        self.assertEqual(sugs_resp.status_code, 200)
        self.assertTrue(len(sugs_resp.data["sugestoesCarreira"]) > 0)
        first_sug_id = sugs_resp.data["sugestoesCarreira"][0]["id"]

        created = self.client.post(
            "/api/v1/analises/",
            {"candidato": cand, "consultarGithub": False},
            format="json",
            **headers,
        )
        self.assertEqual(created.status_code, 201)
        self.assertTrue(len(created.data["sugestoesCarreira"]) > 0)

        reanalyzed = self.client.post(
            f"/api/v1/analises/{created.data['id']}/reanalisar/",
            {"sugestaoId": first_sug_id, "consultarGithub": False},
            format="json",
            **headers,
        )
        self.assertEqual(reanalyzed.status_code, 201)
        self.assertEqual(reanalyzed.data["candidato"]["objetivoProfissional"]["modo"], "definido")

    def test_score_simulator_works_anonymously(self):
        cand = sample_candidate_payload(competencias=[], links=[])
        resp = self.client.post(
            "/api/v1/analises/simular/",
            {"candidato": cand, "react": True, "evidencia": True, "curriculo": True, "competenciaExtra": "SQL"},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertGreater(resp.data["delta"], 0)
        self.assertEqual(resp.data["scoreSimulado"] - resp.data["scoreAtual"], resp.data["delta"])
