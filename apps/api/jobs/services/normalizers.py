"""Job normalization, seniority/audience inference, location filtering, query building, and deduplication.

Mirrors classificacaoRequisitoService, publicoVagaService, senioridadeVagaService,
confiabilidadeDadosService, jSearchJobNormalizer, mockJobNormalizer,
filtroLocalizacaoService, jsearchQueryService, and deduplicacaoVagasService.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from core.enums import Modalidade
from core.utils import gerar_id, normalizar_texto, now_iso
from references.data import COMPETENCIAS_REFERENCIA_VAGAS
from references.services import encontrar_area_por_texto

_LICENCAS_CONHECIDAS = ["oab", "crea", "crefito", "crm", "cnh", "coren", "crn", "crc", "cref"]
_IDIOMAS_CONHECIDOS = ["ingles", "espanhol", "frances", "alemao", "italiano", "mandarim", "japones"]

_PADROES_EXCLUSIVA_PCD = [
    re.compile(r"\bexclusiv[ao]s?\s+para\s+(pcd|pessoas?\s+com\s+deficiencia|profissionais?\s+com\s+deficiencia)\b"),
    re.compile(r"\bvaga\s+exclusiva\s+(pcd|para\s+pessoas?\s+com\s+deficiencia)\b"),
    re.compile(r"\boportunidade\s+exclusiva\s+para\s+(pcd|pessoas?\s+com\s+deficiencia)\b"),
    re.compile(r"\bdestinad[ao]\s+exclusivamente\s+a\s+pessoas?\s+com\s+deficiencia\b"),
]

_PADROES_AFIRMATIVA = [
    re.compile(r"\bpessoas?\s+com\s+deficiencia\s+sao\s+bem-vindas\b"),
    re.compile(r"\bcandidaturas?\s+pcd\s+sao\s+incentivadas\b"),
    re.compile(r"\bvalorizamos\s+a\s+diversidade\b"),
    re.compile(r"\bempresa\s+inclusiva\b"),
    re.compile(r"\bprograma\s+de\s+diversidade\b"),
    re.compile(r"\boportunidade\s+afirmativa\b"),
]

_ORDEM_SENIORIDADE_INFERIDA = [
    "Estágio",
    "Aprendiz",
    "Trainee",
    "Auxiliar",
    "Assistente",
    "Júnior",
    "Pleno",
    "Sênior",
    "Especialista",
    "Coordenação",
    "Gerência",
    "Diretoria",
]

_PADROES_SENIORIDADE: list[tuple[str, list[str]]] = [
    ("Aprendiz", ["jovem aprendiz", "aprendiz"]),
    ("Estágio", ["estagio", "estagiario", "intern", "internship"]),
    ("Trainee", ["trainee"]),
    ("Júnior", ["junior", "jr", "jr.", "nivel inicial", "entry level"]),
    ("Pleno", ["pleno", "pl", "pl.", "mid level", "mid-level"]),
    ("Sênior", ["senior", "sr", "sr.", "senior level", "senior-level"]),
    ("Especialista", ["especialista", "specialist", "tech lead", "lider tecnico", "lead"]),
    ("Coordenação", ["coordenacao", "coordenador"]),
    ("Gerência", ["gerente", "manager"]),
    ("Diretoria", ["head"]),
]


def classificar_tipo_requisito(nome_requisito: str) -> str:
    norm = normalizar_texto(nome_requisito)
    if any(lic in norm for lic in _LICENCAS_CONHECIDAS):
        return "licenca"
    if any(idi in norm for idi in _IDIOMAS_CONHECIDOS):
        return "idioma"
    if re.search(r"certificad|certificacao", norm):
        return "certificado"
    if re.search(
        r"graduac|ensino medio|ensino superior|tecnico em|pos[- ]graduac|mestrado|doutorado|formacao em",
        norm,
    ):
        return "formacao"
    for comp in COMPETENCIAS_REFERENCIA_VAGAS:
        if normalizar_texto(comp["nome"]) == norm or any(
            normalizar_texto(s) == norm for s in comp.get("sinonimos", [])
        ):
            return "competencia_comportamental" if comp["tipo"] == "comportamental" else "competencia_tecnica"
    return "competencia_tecnica"


def classificar_publico_vaga(titulo: str, descricao: str) -> str:
    texto = normalizar_texto(f"{titulo} {descricao}")
    if any(p.search(texto) for p in _PADROES_EXCLUSIVA_PCD):
        return "exclusiva_pcd"
    if any(p.search(texto) for p in _PADROES_AFIRMATIVA):
        return "afirmativa_nao_exclusiva"
    return "geral" if texto.strip() else "nao_identificado"


def candidato_elegivel_para_publico(candidato: dict[str, Any], vaga: dict[str, Any]) -> bool:
    if vaga.get("publico") != "exclusiva_pcd":
        return True
    return candidato.get("preferenciaVagasPcd") == "sim"


def _contem_padrao_senioridade(texto_norm: str, padrao: str) -> bool:
    norm = normalizar_texto(padrao)
    sem_ponto = norm[:-1] if norm.endswith(".") else norm
    partes = r"[\s-]+".join(re.escape(p) for p in re.split(r"[\s-]+", sem_ponto) if p)
    regex = re.compile(rf"(^|[^a-z0-9]){partes}\.?($|[^a-z0-9])", flags=re.IGNORECASE)
    return bool(regex.search(texto_norm))


def inferir_senioridade_vaga(titulo: str = "", descricao: str = "") -> dict[str, Any]:
    texto_analisado = f"{titulo} {descricao}".strip()
    texto_norm = normalizar_texto(texto_analisado)
    encontrados: set[str] = set()
    for nivel, padroes in _PADROES_SENIORIDADE:
        if any(_contem_padrao_senioridade(texto_norm, p) for p in padroes):
            encontrados.add(nivel)
    possiveis = [n for n in _ORDEM_SENIORIDADE_INFERIDA if n in encontrados]
    return {
        "senioridade": possiveis[0] if possiveis else None,
        "senioridadesPossiveis": possiveis,
        "textoAnalisado": texto_analisado,
    }


def formatar_senioridade_vaga(vaga: dict[str, Any]) -> str:
    if not vaga.get("senioridadeInformada"):
        return "A empresa não informou a senioridade. Confirme antes de se candidatar."
    senioridades = vaga.get("senioridadesPossiveis") or ([vaga["senioridade"]] if vaga.get("senioridade") else [])
    if len(senioridades) > 1:
        return " ou ".join(senioridades)
    return senioridades[0] if senioridades else "A empresa não informou a senioridade. Confirme antes de se candidatar."


def senioridade_incompativel_com_objetivo(nivel_alvo: str | None, senioridades_possiveis: list[str]) -> bool:
    if not nivel_alvo or nivel_alvo == "Indiferente" or not senioridades_possiveis:
        return False
    if nivel_alvo == "Estágio":
        return "Estágio" not in senioridades_possiveis
    if nivel_alvo == "Aprendiz":
        return "Aprendiz" not in senioridades_possiveis
    if nivel_alvo == "Trainee":
        return "Trainee" not in senioridades_possiveis
    if nivel_alvo == "Júnior":
        superiores = {"Pleno", "Sênior", "Especialista", "Coordenação", "Gerência", "Diretoria"}
        return any(s in superiores for s in senioridades_possiveis)
    if nivel_alvo in ("Auxiliar", "Assistente"):
        entrada = {"Estágio", "Aprendiz", "Trainee", "Auxiliar", "Assistente", "Júnior"}
        return any(s not in entrada for s in senioridades_possiveis)
    if nivel_alvo == "Pleno":
        superiores = {"Sênior", "Especialista", "Coordenação", "Gerência", "Diretoria"}
        return any(s in superiores for s in senioridades_possiveis)
    return False


def calcular_confiabilidade_dados(vaga: dict[str, Any]) -> dict[str, str]:
    loc = vaga.get("localizacao") or {}
    checklist = [
        ("descrição", bool(str(vaga.get("descricao") or "").strip())),
        ("localização", bool(loc.get("cidade") or loc.get("estado"))),
        ("modalidade", bool(vaga.get("modalidadeInformada"))),
        ("senioridade", bool(vaga.get("senioridadeInformada"))),
        (
            "requisitos estruturados",
            len(vaga.get("requisitosObrigatorios") or []) + len(vaga.get("requisitosDesejaveis") or []) > 0,
        ),
        ("data de publicação", bool(vaga.get("dataPublicacao"))),
        ("data de expiração", bool(vaga.get("dataExpiracao"))),
        ("salário", bool(vaga.get("salario"))),
        ("URL de candidatura", bool(vaga.get("urlOriginal"))),
    ]
    presentes = sum(1 for _, ok in checklist if ok)
    ausentes = [label for label, ok in checklist if not ok]
    proporcao = presentes / len(checklist)
    nivel = "alta" if proporcao >= 0.75 else ("media" if proporcao >= 0.5 else "baixa")
    motivo = (
        "Todos os principais campos foram informados pela fonte."
        if not ausentes
        else f"Campos não informados pela fonte: {', '.join(ausentes)}."
    )
    return {"nivel": nivel, "motivo": motivo}


def _para_data_iso(valor: str | None) -> str | None:
    if not valor:
        return None
    try:
        dt = datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
        return dt.date().isoformat()
    except ValueError:
        return None


def _extrair_requisitos_descricao(descricao: str) -> list[dict[str, Any]]:
    texto_norm = normalizar_texto(descricao)
    encontrados = [
        comp
        for comp in COMPETENCIAS_REFERENCIA_VAGAS
        if any(normalizar_texto(t) in texto_norm for t in [comp["nome"], *comp.get("sinonimos", [])])
    ]
    return [
        {
            "id": f"jsearch-inferido-{comp['id']}",
            "nome": comp["nome"],
            "tipo": classificar_tipo_requisito(comp["nome"]),
            "obrigatorio": False,
            "inferido": True,
        }
        for comp in encontrados[:12]
    ]


def normalizar_vaga_jsearch(bruta: dict[str, Any]) -> dict[str, Any]:
    descricao = bruta.get("job_description") or ""
    titulo = bruta.get("job_title") or "Título não informado"
    area = encontrar_area_por_texto(f"{bruta.get('job_title') or ''} {descricao}")
    senioridade_inf = inferir_senioridade_vaga(titulo, descricao)

    required_skills = bruta.get("job_required_skills") or []
    if required_skills:
        requisitos = [
            {
                "id": f"jsearch-skill-{idx}-{str(nome)[:3]}",
                "nome": str(nome),
                "tipo": classificar_tipo_requisito(str(nome)),
                "obrigatorio": True,
            }
            for idx, nome in enumerate(required_skills)
        ]
    elif descricao:
        requisitos = _extrair_requisitos_descricao(descricao)
    else:
        requisitos = []

    data_expiracao = _para_data_iso(bruta.get("job_offer_expiration_datetime_utc"))
    expirada = False
    if data_expiracao:
        try:
            exp_dt = datetime.fromisoformat(f"{data_expiracao}T00:00:00+00:00")
            expirada = exp_dt < datetime.now(timezone.utc)
        except ValueError:
            expirada = False

    modalidade_informada = bruta.get("job_is_remote") is True
    salario_informado = bruta.get("job_min_salary") is not None or bruta.get("job_max_salary") is not None

    educacao = bruta.get("job_required_education") or {}
    formacao_req: list[str] = []
    if isinstance(educacao, dict):
        if educacao.get("postgraduate_degree"):
            formacao_req.append("Pós-graduação")
        if educacao.get("bachelors_degree"):
            formacao_req.append("Graduação")
        if educacao.get("associates_degree"):
            formacao_req.append("Tecnólogo")
        if educacao.get("high_school"):
            formacao_req.append("Ensino médio")
        if educacao.get("professional_certification"):
            formacao_req.append("Certificação profissional")

    exp_obj = bruta.get("job_required_experience") or {}
    exp_meses = None
    if isinstance(exp_obj, dict):
        if exp_obj.get("no_experience_required"):
            exp_meses = 0
        elif exp_obj.get("required_experience_in_months") is not None:
            exp_meses = exp_obj.get("required_experience_in_months")

    highlights = bruta.get("job_highlights") or {}
    beneficios = list(highlights.get("Benefits") or []) if isinstance(highlights, dict) else []

    base: dict[str, Any] = {
        "id": f"jsearch-{bruta.get('job_id') or gerar_id('vaga')}",
        "idExterno": bruta.get("job_id"),
        "fonte": {
            "id": "jsearch",
            "nome": "JSearch (LinkedIn, Indeed, Glassdoor e outros)",
            "tipo": "real",
        },
        "titulo": titulo,
        "empresa": bruta.get("employer_name") or "Empresa não informada",
        "descricao": descricao,
        "areaId": area["id"] if area else "outro",
        "senioridadeInformada": bool(senioridade_inf["senioridadesPossiveis"]),
        "localizacao": {
            "pais": bruta.get("job_country") or "Não informado",
        },
        "modalidadeInformada": modalidade_informada,
        "publico": classificar_publico_vaga(bruta.get("job_title") or "", descricao),
        "beneficios": beneficios,
        "requisitosObrigatorios": [r for r in requisitos if r["obrigatorio"]],
        "requisitosDesejaveis": [r for r in requisitos if not r["obrigatorio"]],
        "idiomasExigidos": [],
        "consultadaEm": now_iso(),
        "status": "encerrada" if expirada else "aberta",
    }
    if senioridade_inf["senioridade"]:
        base["senioridade"] = senioridade_inf["senioridade"]
    if senioridade_inf["senioridadesPossiveis"]:
        base["senioridadesPossiveis"] = senioridade_inf["senioridadesPossiveis"]
    if bruta.get("job_city"):
        base["localizacao"]["cidade"] = bruta["job_city"]
    if bruta.get("job_state"):
        base["localizacao"]["estado"] = bruta["job_state"]
    if modalidade_informada:
        base["modalidade"] = Modalidade.REMOTO.value
    if salario_informado:
        salario: dict[str, Any] = {
            "moeda": bruta.get("job_salary_currency") or "Não informado",
            "estimado": bool(bruta.get("job_salary_is_predicted")),
        }
        if bruta.get("job_min_salary") is not None:
            salario["minimo"] = bruta["job_min_salary"]
        if bruta.get("job_max_salary") is not None:
            salario["maximo"] = bruta["job_max_salary"]
        if bruta.get("job_salary_period"):
            salario["periodicidade"] = str(bruta["job_salary_period"]).lower()
        base["salario"] = salario
    if formacao_req:
        base["formacaoRequerida"] = formacao_req
    if exp_meses is not None:
        base["experienciaMinimaMeses"] = exp_meses
    data_pub = _para_data_iso(bruta.get("job_posted_at_datetime_utc"))
    if data_pub:
        base["dataPublicacao"] = data_pub
    if data_expiracao:
        base["dataExpiracao"] = data_expiracao
    if bruta.get("job_apply_link"):
        base["urlOriginal"] = bruta["job_apply_link"]

    base["confiabilidadeDados"] = calcular_confiabilidade_dados(base)
    return base


def normalizar_vaga_mock(bruta: dict[str, Any]) -> dict[str, Any]:
    area = encontrar_area_por_texto(bruta.get("areaTexto"))
    senioridade_inf = inferir_senioridade_vaga(bruta.get("titulo", ""), bruta.get("descricao", ""))
    possiveis = [bruta["senioridadeTexto"]] if bruta.get("senioridadeTexto") else senioridade_inf["senioridadesPossiveis"]

    def _reqs(textos: list[str], obrigatorio: bool) -> list[dict[str, Any]]:
        prefix = "req-obr" if obrigatorio else "req-des"
        return [
            {
                "id": f"{prefix}-{idx}-{t[:3]}",
                "nome": t,
                "tipo": classificar_tipo_requisito(t),
                "obrigatorio": obrigatorio,
            }
            for idx, t in enumerate(textos)
        ]

    loc: dict[str, Any] = {"pais": bruta.get("pais", "Brasil")}
    if bruta.get("cidade"):
        loc["cidade"] = bruta["cidade"]
    if bruta.get("estado"):
        loc["estado"] = bruta["estado"]
    if bruta.get("aceitaCandidatosDe"):
        loc["aceitaCandidatosDe"] = list(bruta["aceitaCandidatosDe"])

    base: dict[str, Any] = {
        "id": f"mock-{bruta['id']}",
        "idExterno": bruta["id"],
        "fonte": {"id": "mock", "nome": "Vagas de demonstração", "tipo": "demonstracao"},
        "titulo": bruta["titulo"],
        "empresa": bruta["empresa"],
        "descricao": bruta["descricao"],
        "areaId": area["id"] if area else "outro",
        "senioridadeInformada": bool(possiveis),
        "localizacao": loc,
        "modalidadeInformada": bool(bruta.get("modalidade")),
        "publico": classificar_publico_vaga(bruta["titulo"], bruta["descricao"]),
        "beneficios": list(bruta.get("beneficios") or []),
        "requisitosObrigatorios": _reqs(bruta.get("requisitosObrigatoriosTexto") or [], True),
        "requisitosDesejaveis": _reqs(bruta.get("requisitosDesejaveisTexto") or [], False),
        "idiomasExigidos": list(bruta.get("idiomasExigidos") or []),
        "consultadaEm": now_iso(),
        "status": "encerrada" if bruta.get("statusBruto") == "encerrada" else "demonstracao",
    }
    if bruta.get("cargoTexto"):
        base["cargoNormalizado"] = bruta["cargoTexto"]
    if possiveis:
        base["senioridade"] = possiveis[0]
        base["senioridadesPossiveis"] = possiveis
    if bruta.get("tipoContrato"):
        base["tipoContrato"] = bruta["tipoContrato"]
    if bruta.get("modalidade"):
        base["modalidade"] = bruta["modalidade"]
    if bruta.get("salarioMin") or bruta.get("salarioMax"):
        sal: dict[str, Any] = {"moeda": bruta.get("moeda") or "BRL", "periodicidade": "mes"}
        if bruta.get("salarioMin") is not None:
            sal["minimo"] = bruta["salarioMin"]
        if bruta.get("salarioMax") is not None:
            sal["maximo"] = bruta["salarioMax"]
        base["salario"] = sal
    if bruta.get("formacaoRequerida"):
        base["formacaoRequerida"] = list(bruta["formacaoRequerida"])
    if bruta.get("experienciaMinimaMeses") is not None:
        base["experienciaMinimaMeses"] = bruta["experienciaMinimaMeses"]
    if bruta.get("dataPublicacao"):
        base["dataPublicacao"] = bruta["dataPublicacao"]
    if bruta.get("dataExpiracao"):
        base["dataExpiracao"] = bruta["dataExpiracao"]
    if bruta.get("urlOriginal"):
        base["urlOriginal"] = bruta["urlOriginal"]

    base["confiabilidadeDados"] = calcular_confiabilidade_dados(base)
    return base


def avaliar_localizacao_vaga(vaga: dict[str, Any], candidato_loc: dict[str, Any]) -> dict[str, Any]:
    if not vaga.get("modalidadeInformada") or not vaga.get("modalidade"):
        return {
            "manter": True,
            "confiancaReduzida": True,
            "motivo": "Modalidade não informada pela fonte; confirme a localização no anúncio original.",
        }
    if vaga["modalidade"] == Modalidade.REMOTO.value:
        return {
            "manter": True,
            "confiancaReduzida": False,
            "motivo": "Vaga remota; localização do candidato não se aplica.",
        }

    cand_cidade = candidato_loc.get("cidade")
    cand_estado = candidato_loc.get("estado")
    if not cand_cidade or not cand_estado:
        return {
            "manter": True,
            "confiancaReduzida": True,
            "motivo": "Cidade/estado do candidato não preenchidos; não foi possível confirmar compatibilidade geográfica.",
        }

    loc = vaga.get("localizacao") or {}
    vaga_cidade = loc.get("cidade")
    vaga_estado = loc.get("estado")
    if not vaga_cidade or not vaga_estado:
        return {
            "manter": True,
            "confiancaReduzida": True,
            "motivo": "A vaga não informou cidade/estado; a localização precisa ser confirmada.",
        }

    if normalizar_texto(vaga_cidade) == normalizar_texto(cand_cidade) and normalizar_texto(vaga_estado) == normalizar_texto(cand_estado):
        return {
            "manter": True,
            "confiancaReduzida": False,
            "motivo": "Cidade e estado compatíveis com a vaga presencial/híbrida.",
        }

    disp = candidato_loc.get("disponibilidadeMudanca")
    if disp == "sim":
        return {
            "manter": True,
            "confiancaReduzida": False,
            "motivo": "Vaga em outra cidade mantida porque o candidato informou disponibilidade para mudança.",
        }
    if disp == "depende":
        return {
            "manter": True,
            "confiancaReduzida": True,
            "motivo": "Vaga em outra cidade mantida com confiança reduzida porque a mudança depende da oportunidade.",
        }
    return {
        "manter": False,
        "confiancaReduzida": False,
        "motivo": "Localização presencial/híbrida incompatível; cidade ou estado diferentes dos do candidato.",
    }


def montar_query_jsearch(cargo: str | None = None, termo: str | None = None, area_nome: str | None = None) -> str:
    partes = [p.strip() for p in (termo, cargo, area_nome) if p and p.strip()]
    vistas: set[str] = set()
    texto_final: list[str] = []
    for parte in partes:
        palavras_novas = []
        for palavra in parte.split():
            chave = palavra.lower()
            if chave not in vistas:
                vistas.add(chave)
                palavras_novas.append(palavra)
        if palavras_novas:
            texto_final.append(" ".join(palavras_novas))
    return " ".join(texto_final).strip() or "vaga"


def deduplicar_vagas(vagas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    vistas: set[str] = set()
    resultado: list[dict[str, Any]] = []
    for vaga in vagas:
        if vaga.get("urlOriginal"):
            chave = f"url:{vaga['urlOriginal']}"
        elif vaga.get("idExterno"):
            fonte_id = (vaga.get("fonte") or {}).get("id", "unknown")
            chave = f"id:{fonte_id}:{vaga['idExterno']}"
        else:
            loc = vaga.get("localizacao") or {}
            chave = ":".join(
                [
                    "assinatura",
                    normalizar_texto(vaga.get("empresa", "")),
                    normalizar_texto(vaga.get("titulo", "")),
                    normalizar_texto(loc.get("cidade") or ""),
                    normalizar_texto(loc.get("estado") or ""),
                ]
            )
        if chave in vistas:
            continue
        vistas.add(chave)
        resultado.append(vaga)
    return resultado
