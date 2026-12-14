"""Tests for Candidate profiles, drafts, client scoping, and validation."""

from rest_framework.test import APITestCase


def sample_candidate_payload(**overrides):
    base = {
        "nome": "Ana Souza",
        "email": "ana@example.com",
        "telefone": "(83) 99999-0000",
        "cidade": "João Pessoa",
        "estado": "PB",
        "areaInteresse": {"nome": "Tecnologia e Dados"},
        "objetivoProfissional": {
            "modo": "definido",
            "opcoes": [
                {
                    "cargoOuArea": "Desenvolvedor Front-end",
                    "nivelAlvo": "Estágio",
                    "tiposContratoAceitos": ["Estágio"],
                    "modalidadesAceitas": ["Remoto", "Híbrido"],
                    "modalidadePreferida": "Remoto",
                }
            ],
            "preferenciasExploracao": {"interesses": []},
        },
        "modalidadesPreferidas": ["Remoto", "Híbrido"],
        "disponibilidadeMudanca": "nao",
        "preferenciaVagasPcd": "nao",
        "escolaridades": [
            {
                "instituicao": "UFPB",
                "curso": "Ciência da Computação",
                "nivel": "Superior",
                "status": "Cursando",
                "dataInicio": "2024-02",
            }
        ],
        "experiencias": [],
        "competencias": [
            {"nome": "React", "tipo": "Técnica"},
            {"nome": "TypeScript", "tipo": "Técnica"},
            {"nome": "Git", "tipo": "Técnica"},
            {"nome": "Comunicação", "tipo": "Comportamental"},
        ],
        "certificados": [
            {"idCertificado": "cert-1", "titulo": "Curso React Moderno", "instituicao": "Alura"}
        ],
        "idiomas": [{"nome": "Inglês", "nivelProficiencia": "Intermediário"}],
        "links": [
            {"tipo": "GitHub", "url": "https://github.com/anasouza/"},
            {"tipo": "LinkedIn", "url": "https://linkedin.com/in/anasouza"},
        ],
    }
    base.update(overrides)
    return base


class CandidateAPITestCase(APITestCase):
    def test_crud_and_client_scoping(self):
        headers_a = {"HTTP_X_CLIENT_ID": "client-a"}
        headers_b = {"HTTP_X_CLIENT_ID": "client-b"}

        create_resp = self.client.post(
            "/api/v1/candidatos/",
            {"isDraft": True, "candidato": sample_candidate_payload()},
            format="json",
            **headers_a,
        )
        self.assertEqual(create_resp.status_code, 201)
        cand_id = create_resp.data["id"]
        self.assertTrue(create_resp.data["isDraft"])
        # Trailing slash stripped from links by sanitizar_links
        self.assertEqual(create_resp.data["candidato"]["links"][0]["url"], "https://github.com/anasouza")

        # Client B cannot see Client A's draft
        list_b = self.client.get("/api/v1/candidatos/?draft=true", **headers_b)
        self.assertEqual(list_b.status_code, 200)
        self.assertEqual(len(list_b.data), 0)

        # Client A sees and updates draft
        patch_resp = self.client.patch(
            f"/api/v1/candidatos/{cand_id}/",
            {"isDraft": False, "nome": "Ana Paula Souza"},
            format="json",
            **headers_a,
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertFalse(patch_resp.data["isDraft"])
        self.assertEqual(patch_resp.data["candidato"]["nome"], "Ana Paula Souza")

        # Delete
        del_resp = self.client.delete(f"/api/v1/candidatos/{cand_id}/", **headers_a)
        self.assertEqual(del_resp.status_code, 204)

    def test_validate_candidate_errors_and_success(self):
        ok_resp = self.client.post("/api/v1/candidatos/validar/", sample_candidate_payload(), format="json")
        self.assertEqual(ok_resp.status_code, 200)
        self.assertTrue(ok_resp.data["valido"])

        bad_resp = self.client.post(
            "/api/v1/candidatos/validar/",
            {"nome": "", "email": "invalido", "telefone": "123", "links": [{"tipo": "Outro", "url": "nao-e-url"}]},
            format="json",
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertFalse(bad_resp.data["valido"])
        self.assertIn("nome", bad_resp.data["erros"])
        self.assertIn("email", bad_resp.data["erros"])
        self.assertIn("link_0", bad_resp.data["erros"])
