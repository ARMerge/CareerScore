"""Tests for stateless ATS analysis, optimized resume generator, validator, and comparator."""

from rest_framework.test import APITestCase

from candidates.tests import sample_candidate_payload


class ResumesAPITestCase(APITestCase):
    def test_ats_analysis_with_and_without_text(self):
        cand = sample_candidate_payload()
        resp_no_text = self.client.post(
            "/api/v1/curriculo/ats/",
            {"candidato": cand, "textoCurriculo": None, "motivoTextoIndisponivel": "sem_arquivo"},
            format="json",
        )
        self.assertEqual(resp_no_text.status_code, 200)
        self.assertFalse(resp_no_text.data["baseadoEmTexto"])
        self.assertEqual(len(resp_no_text.data["categorias"]), 10)

        texto = (
            "Ana Souza\nana@example.com | (83) 99999-0000\n"
            "Resumo: Estudante de Ciência da Computação com foco em Tecnologia e Dados.\n"
            "Experiência profissional:\n- Desenvolvi projeto web com React, TypeScript e Git.\n"
            "Formação: UFPB - Ciência da Computação.\n"
            "Habilidades: React, TypeScript, JavaScript, Git, SQL, APIs REST.\n"
            "Idiomas: Inglês intermediário.\nLinks: https://github.com/anasouza"
        )
        resp_text = self.client.post(
            "/api/v1/curriculo/ats/",
            {"candidato": cand, "textoCurriculo": texto},
            format="json",
        )
        self.assertEqual(resp_text.status_code, 200)
        self.assertTrue(resp_text.data["baseadoEmTexto"])
        self.assertGreater(resp_text.data["notaGeral"], resp_no_text.data["notaGeral"])

    def test_generate_validate_and_compare_resume(self):
        cand = sample_candidate_payload()
        gen = self.client.post("/api/v1/curriculo/gerar/", {"candidato": cand}, format="json")
        self.assertEqual(gen.status_code, 200)
        curriculo = gen.data
        self.assertEqual(curriculo["contato"]["nome"], "Ana Souza")
        self.assertIn("React", curriculo["habilidadesTecnicas"])

        val_ok = self.client.post("/api/v1/curriculo/validar/", {"curriculo": curriculo}, format="json")
        self.assertEqual(val_ok.status_code, 200)
        self.assertTrue(val_ok.data["valido"])

        invalid_curr = {
            **curriculo,
            "contato": {**curriculo["contato"], "nome": ""},
            "habilidadesTecnicas": ["React", "react", ""],
            "links": [{"tipo": "Outro", "url": "link invalido"}],
        }
        val_bad = self.client.post("/api/v1/curriculo/validar/", {"curriculo": invalid_curr}, format="json")
        self.assertEqual(val_bad.status_code, 200)
        self.assertFalse(val_bad.data["valido"])
        self.assertEqual(val_bad.data["totalProblemas"], 4)

        comp = self.client.post(
            "/api/v1/curriculo/comparar/",
            {"candidato": cand, "curriculoOtimizado": curriculo},
            format="json",
        )
        self.assertEqual(comp.status_code, 200)
        self.assertEqual(len(comp.data["comparacao"]["secoes"]), 8)
        self.assertIn("atsOtimizado", comp.data)
