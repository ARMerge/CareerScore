"""Tests for Candidate profiles, drafts, JWT auth, cross-user 404 isolation, and validation."""

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from core.tests import TEST_JWT_AUDIENCE, TEST_JWT_ISSUER, TEST_JWT_SECRET, make_auth_headers

from .repositories import CandidateRepository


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


@override_settings(
    JWT_SECRET=TEST_JWT_SECRET,
    JWT_ISSUER=TEST_JWT_ISSUER,
    JWT_AUDIENCE=TEST_JWT_AUDIENCE,
)
class CandidateAPITestCase(APITestCase):
    def setUp(self) -> None:
        cache.clear()

    def test_anonymous_cannot_access_persisted_candidate_endpoints(self):
        self.assertEqual(self.client.get("/api/v1/candidatos/").status_code, 401)
        self.assertEqual(
            self.client.post("/api/v1/candidatos/", {"candidato": sample_candidate_payload()}, format="json").status_code,
            401,
        )

    def test_crud_and_cross_user_404_isolation(self):
        headers_a = make_auth_headers("user-a")
        headers_b = make_auth_headers("user-b")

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

        # User B cannot list, read, update, or delete User A's profile (404, never 403)
        list_b = self.client.get("/api/v1/candidatos/?draft=true", **headers_b)
        self.assertEqual(list_b.status_code, 200)
        self.assertEqual(len(list_b.data), 0)

        get_b = self.client.get(f"/api/v1/candidatos/{cand_id}/", **headers_b)
        self.assertEqual(get_b.status_code, 404)
        self.assertEqual(get_b.data["erro"], "nao_encontrado")

        put_b = self.client.put(
            f"/api/v1/candidatos/{cand_id}/",
            {"isDraft": False, "candidato": sample_candidate_payload(nome="Hack")},
            format="json",
            **headers_b,
        )
        self.assertEqual(put_b.status_code, 404)

        patch_b = self.client.patch(
            f"/api/v1/candidatos/{cand_id}/",
            {"nome": "Hack"},
            format="json",
            **headers_b,
        )
        self.assertEqual(patch_b.status_code, 404)

        del_b = self.client.delete(f"/api/v1/candidatos/{cand_id}/", **headers_b)
        self.assertEqual(del_b.status_code, 404)

        # User A sees and updates draft
        patch_resp = self.client.patch(
            f"/api/v1/candidatos/{cand_id}/",
            {"isDraft": False, "nome": "Ana Paula Souza"},
            format="json",
            **headers_a,
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertFalse(patch_resp.data["isDraft"])
        self.assertEqual(patch_resp.data["candidato"]["nome"], "Ana Paula Souza")

        # Delete by owner succeeds
        del_resp = self.client.delete(f"/api/v1/candidatos/{cand_id}/", **headers_a)
        self.assertEqual(del_resp.status_code, 204)

    def test_repository_rejects_empty_owner_id(self):
        with self.assertRaises(ValueError):
            CandidateRepository.list_for_owner(owner_id="")

    def test_validate_candidate_errors_and_success_works_anonymously(self):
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
