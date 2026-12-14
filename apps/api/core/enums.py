"""Domain enums mirroring src/types/enums.ts and src/types/vaga.ts."""

from __future__ import annotations

from enum import StrEnum


class NomeArea(StrEnum):
    SAUDE = "Saúde"
    TECNOLOGIA_DADOS = "Tecnologia e Dados"
    GESTAO_NEGOCIOS = "Gestão e Negócios"
    ENGENHARIA = "Engenharia"
    COMERCIO_ATENDIMENTO = "Comércio e Atendimento"
    OUTRO = "Outro"


class TipoLink(StrEnum):
    LINKEDIN = "LinkedIn"
    GITHUB = "GitHub"
    PORTFOLIO = "Portfólio"
    BEHANCE = "Behance"
    DRIBBBLE = "Dribbble"
    OUTRO = "Outro"


class StatusCurso(StrEnum):
    CONCLUIDO = "Concluído"
    CURSANDO = "Cursando"
    TRANCADO = "Trancado"
    NAO_CONCLUIDO = "Não concluído"


class TipoCompetencia(StrEnum):
    TECNICA = "Técnica"
    COMPORTAMENTAL = "Comportamental"


class NivelProficiencia(StrEnum):
    BASICO = "Básico"
    INTERMEDIARIO = "Intermediário"
    AVANCADO = "Avançado"
    FLUENTE = "Fluente"
    NATIVO = "Nativo"


class Modalidade(StrEnum):
    REMOTO = "Remoto"
    HIBRIDO = "Híbrido"
    PRESENCIAL = "Presencial"


class NivelExperiencia(StrEnum):
    ESTAGIARIO = "Estagiário"
    JUNIOR = "Júnior"
    PLENO = "Pleno"
    SENIOR = "Sênior"
    ESPECIALISTA = "Especialista"


class FormatoCurriculo(StrEnum):
    PDF = "PDF"
    DOCX = "DOCX"


NIVEL_SENIORIDADE_VAGA = (
    "Estágio",
    "Aprendiz",
    "Trainee",
    "Assistente",
    "Auxiliar",
    "Júnior",
    "Pleno",
    "Sênior",
    "Especialista",
    "Coordenação",
    "Gerência",
    "Diretoria",
)

ORDEM_SENIORIDADE_VAGA: dict[str, int] = {
    "Estágio": 0,
    "Aprendiz": 0,
    "Trainee": 1,
    "Assistente": 1,
    "Auxiliar": 1,
    "Júnior": 1,
    "Pleno": 2,
    "Sênior": 3,
    "Especialista": 3,
    "Coordenação": 4,
    "Gerência": 5,
    "Diretoria": 6,
}

TIPO_CONTRATO_VAGA = ("CLT", "PJ", "Estágio", "Freelance", "Temporário", "Aprendiz")
TIPO_CONTRATO_ACEITO = TIPO_CONTRATO_VAGA + ("Trainee", "Cooperado", "Indiferente")
NIVEL_SENIORIDADE_ALVO = NIVEL_SENIORIDADE_VAGA + ("Indiferente",)
