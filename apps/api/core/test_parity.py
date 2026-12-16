"""Domain parity tests validating Python services against reference rules (ADR 0003)."""

from __future__ import annotations

from datetime import datetime, timezone

from django.test import SimpleTestCase

from analyses.services import calcular_benchmark, gerar_analise, simular_score
from candidates.services import normalizar_candidato
from core.utils import calcular_duracao_meses, normalizar_texto
from jobs.services.compatibility import calcular_compatibilidade
from jobs.services.normalizers import avaliar_localizacao_vaga, montar_query_jsearch
from references.data import FAIXAS_COMPATIBILIDADE, PESOS_COMPATIBILIDADE
from resumes.services import analisar_ats, gerar_curriculo_otimizado, validar_curriculo


def _fixture_candidato_estagio_tech():
    return normalizar_candidato(
        {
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
            "certificados": [],
            "idiomas": [{"nome": "Inglês", "nivelProficiencia": "Intermediário"}],
            "links": [{"tipo": "GitHub", "url": "https://github.com/anasouza/"}],
        }
    )


class DomainParityTests(SimpleTestCase):
    """Golden parity checks matching apps/web/src/services behavior (ADR 0003)."""

    def test_text_normalization_and_duration_parity(self):
        self.assertEqual(normalizar_texto("São Paulo — Ação & Gestão"), "sao paulo — acao & gestao")
        ref = datetime(2026, 6, 1, tzinfo=timezone.utc)
        self.assertEqual(calcular_duracao_meses("2025-06", "2026-06", referencia=ref), 12)
        self.assertEqual(calcular_duracao_meses("2026-01", None, referencia=ref), 5)

    def test_jsearch_query_never_embeds_city_or_state(self):
        query = montar_query_jsearch(
            cargo="Desenvolvedor Front-end",
            termo="estágio",
            area_nome="Tecnologia e Dados",
        )
        self.assertIn("Desenvolvedor Front-end", query)
        self.assertNotIn("João Pessoa", query)
        self.assertNotIn("PB", query)

    def test_location_filter_preserves_remote_and_matching_city(self):
        remote_job = {
            "modalidade": "Remoto",
            "modalidadeInformada": True,
            "localizacao": {"cidade": "São Paulo", "estado": "SP", "pais": "Brasil"},
        }
        self.assertTrue(avaliar_localizacao_vaga(remote_job, {"cidade": "João Pessoa", "estado": "PB"})["manter"])

        local_job = {
            "modalidade": "Presencial",
            "modalidadeInformada": True,
            "localizacao": {"cidade": "João Pessoa", "estado": "PB", "pais": "Brasil"},
        }
        self.assertTrue(avaliar_localizacao_vaga(local_job, {"cidade": "João Pessoa", "estado": "PB"})["manter"])

        other_state_job = {
            "modalidade": "Presencial",
            "modalidadeInformada": True,
            "localizacao": {"cidade": "Curitiba", "estado": "PR", "pais": "Brasil"},
        }
        self.assertFalse(avaliar_localizacao_vaga(other_state_job, {"cidade": "João Pessoa", "estado": "PB"})["manter"])

    def test_compatibility_weights_and_bands_parity(self):
        self.assertEqual(sum(PESOS_COMPATIBILIDADE.values()), 126)
        self.assertEqual(len(PESOS_COMPATIBILIDADE), 15)
        self.assertEqual(len(FAIXAS_COMPATIBILIDADE), 4)

        cand = _fixture_candidato_estagio_tech()
        vaga = {
            "id": "v-parity-1",
            "fonte": {"id": "mock", "nome": "Demo", "tipo": "demonstracao"},
            "titulo": "Estágio Front-end",
            "empresa": "Tech Co",
            "descricao": "React, TypeScript e Git",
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
                {"id": "r2", "nome": "TypeScript", "tipo": "competencia_tecnica", "obrigatorio": True},
            ],
            "requisitosDesejaveis": [],
            "formacaoRequerida": ["Ciência da Computação"],
            "experienciaMinimaMeses": 0,
            "idiomasExigidos": [{"idioma": "Inglês", "nivelMinimo": "Intermediário", "obrigatorio": False}],
            "consultadaEm": "2026-07-01T00:00:00Z",
            "status": "demonstracao",
            "confiabilidadeDados": {"nivel": "alta", "motivo": "ok"},
        }
        res = calcular_compatibilidade(cand, vaga)
        self.assertEqual(len(res["dimensoes"]), 15)
        self.assertEqual(res["recomendacaoCandidatura"], "recomendada")
        self.assertGreaterEqual(res["compatibilidadeGeral"], 80)

    def test_employability_score_v2_benchmark_and_simulator_parity(self):
        cand = _fixture_candidato_estagio_tech()
        analise = gerar_analise(cand, {})
        self.assertEqual(analise["versaoScore"], "v2")
        self.assertEqual(len(analise["checklistPerfil"]), 11)
        det = analise["pontuacaoDetalhes"]
        categorias = (
            "competenciasRelevantes",
            "experienciaEvidencias",
            "projetosEntregas",
            "consistenciaPerfil",
            "curriculoApresentacao",
        )
        for cat in categorias:
            self.assertIn(cat, det)
        soma = sum(det[cat]["pontos"] for cat in categorias)
        self.assertEqual(analise["scoreEmpregabilidade"], min(100, soma))

        bench = calcular_benchmark(analise, "Tecnologia e Dados")
        self.assertEqual(bench["mediaArea"], 65)
        self.assertGreaterEqual(bench["percentil"], 8)
        self.assertLessEqual(bench["percentil"], 95)

        sim = simular_score(cand, react=False, evidencia=True, curriculo=True, competencia_extra="SQL")
        self.assertEqual(sim["scoreSimulado"] - sim["scoreAtual"], sim["delta"])

    def test_optimized_resume_honesty_never_fabricates_candidate_data(self):
        cand = _fixture_candidato_estagio_tech()
        curriculo = gerar_curriculo_otimizado(cand, {})
        self.assertEqual(curriculo["contato"]["nome"], "Ana Souza")
        self.assertEqual(curriculo["experiencias"], [])
        self.assertEqual(curriculo["habilidadesTecnicas"], ["React", "TypeScript", "Git"])
        self.assertNotIn("Kubernetes", curriculo["habilidadesTecnicas"])
        self.assertTrue(validar_curriculo(curriculo)["valido"])

        ats = analisar_ats(cand, texto_curriculo=None, motivo_texto_indisponivel="sem_arquivo")
        self.assertFalse(ats["baseadoEmTexto"])
        self.assertEqual(len(ats["categorias"]), 10)
