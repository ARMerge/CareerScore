"""End-to-end tests for career analyses, history, simulator, benchmark, suggestions, and edited resumes."""

from django.test import override_settings
from rest_framework.test import APITestCase

from candidates.tests import sample_candidate_payload


class AnalysesAPITestCase(APITestCase):
    @override_settings(JSEARCH_API_KEY="")
    def test_full_analysis_lifecycle(self):
        headers = {"HTTP_X_CLIENT_ID": "client-e2e"}
        cand = sample_candidate_payload()

        # 1. Create full analysis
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

    @override_settings(JSEARCH_API_KEY="")
    def test_exploration_suggestions_and_reanalyze_with_suggestion(self):
        cand = sample_candidate_payload(
            objetivoProfissional={
                "modo": "exploracao",
                "opcoes": [],
                "preferenciasExploracao": {"interesses": ["tecnologia", "dados", "programacao"]},
            }
        )
        sugs_resp = self.client.post("/api/v1/analises/sugestoes-carreira/", {"candidato": cand}, format="json")
        self.assertEqual(sugs_resp.status_code, 200)
        self.assertTrue(len(sugs_resp.data["sugestoesCarreira"]) > 0)
        first_sug_id = sugs_resp.data["sugestoesCarreira"][0]["id"]

        created = self.client.post(
            "/api/v1/analises/",
            {"candidato": cand, "consultarGithub": False},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertTrue(len(created.data["sugestoesCarreira"]) > 0)

        reanalyzed = self.client.post(
            f"/api/v1/analises/{created.data['id']}/reanalisar/",
            {"sugestaoId": first_sug_id, "consultarGithub": False},
            format="json",
        )
        self.assertEqual(reanalyzed.status_code, 201)
        self.assertEqual(reanalyzed.data["candidato"]["objetivoProfissional"]["modo"], "definido")

    def test_score_simulator(self):
        cand = sample_candidate_payload(competencias=[], links=[])
        resp = self.client.post(
            "/api/v1/analises/simular/",
            {"candidato": cand, "react": True, "evidencia": True, "curriculo": True, "competenciaExtra": "SQL"},
            format="json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertGreater(resp.data["delta"], 0)
        self.assertEqual(resp.data["scoreSimulado"] - resp.data["scoreAtual"], resp.data["delta"])
