"""Pure domain services for candidates: normalization, inference, and validation.

Mirrors linksService, modalidadePreferenciaService, objetivoContratoService,
objetivoProfissionalService, escolaridadeService, nivelAtualService, draftService,
and validationService from the reference TypeScript implementation.
"""

from __future__ import annotations

import re
from typing import Any

from core.enums import Modalidade, NivelExperiencia, NomeArea, StatusCurso, TipoLink
from core.utils import calcular_duracao_meses, gerar_id, normalizar_texto, separar_valores_lista

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_URL_RE = re.compile(r"^https?://[^\s]+\.[^\s]+$")

_CONTRATOS_POR_NIVEL: dict[str, str] = {
    "Estágio": "Estágio",
    "Aprendiz": "Aprendiz",
    "Trainee": "Trainee",
}

_TERMOS_BUSCA_POR_NIVEL: dict[str, str] = {
    "Estágio": "estágio",
    "Aprendiz": "jovem aprendiz",
    "Trainee": "trainee",
}

_ORDEM_NIVEL_ESCOLARIDADE: dict[str, int] = {
    "nao_informado": 0,
    "fundamental_em_andamento": 1,
    "fundamental_completo": 2,
    "medio_em_andamento": 3,
    "medio_completo": 4,
    "tecnico_em_andamento": 5,
    "tecnico_completo": 6,
    "superior_em_andamento": 7,
    "superior_completo": 8,
    "pos_em_andamento": 9,
    "pos_completa": 10,
    "mestrado_em_andamento": 11,
    "mestrado_completo": 12,
    "doutorado_em_andamento": 13,
    "doutorado_completo": 14,
}

_ROTULOS_ESCOLARIDADE: dict[str, str] = {
    "fundamental_em_andamento": "Ensino Fundamental em andamento",
    "fundamental_completo": "Ensino Fundamental completo",
    "medio_em_andamento": "Ensino Médio em andamento",
    "medio_completo": "Ensino Médio completo",
    "tecnico_em_andamento": "Ensino Técnico em andamento",
    "tecnico_completo": "Ensino Técnico completo",
    "superior_em_andamento": "Ensino Superior em andamento",
    "superior_completo": "Ensino Superior completo",
    "pos_em_andamento": "Pós-graduação em andamento",
    "pos_completa": "Pós-graduação completa",
    "mestrado_em_andamento": "Mestrado em andamento",
    "mestrado_completo": "Mestrado completo",
    "doutorado_em_andamento": "Doutorado em andamento",
    "doutorado_completo": "Doutorado completo",
    "nao_informado": "Não informado",
}

_PALAVRAS_POR_AREA: dict[str, list[str]] = {
    NomeArea.SAUDE.value: ["saude", "paciente", "clinica", "hospital", "fisioterapia", "enfermagem", "farmacia"],
    NomeArea.TECNOLOGIA_DADOS.value: [
        "tecnologia",
        "dados",
        "desenvolvedor",
        "programador",
        "software",
        "sistema",
        "front",
        "back",
        "react",
        "python",
        "sql",
        "ti",
    ],
    NomeArea.GESTAO_NEGOCIOS.value: [
        "administrativo",
        "gestao",
        "negocios",
        "rh",
        "financeiro",
        "processos",
        "projeto",
        "operacoes",
    ],
    NomeArea.ENGENHARIA.value: ["engenharia", "obra", "projeto", "manutencao", "qualidade", "producao"],
    NomeArea.COMERCIO_ATENDIMENTO.value: ["atendimento", "cliente", "vendas", "comercial", "loja", "suporte"],
    NomeArea.OUTRO.value: [],
}

_FALLBACK_LEGADO: dict[str, str] = {
    NivelExperiencia.ESTAGIARIO.value: "estagiario",
    NivelExperiencia.JUNIOR.value: "junior",
    NivelExperiencia.PLENO.value: "pleno",
    NivelExperiencia.SENIOR.value: "senior",
    NivelExperiencia.ESPECIALISTA.value: "especialista",
}

_SENIORIDADE_POR_NIVEL_ATUAL: dict[str, str] = {
    "aprendiz": "Aprendiz",
    "estagiario": "Estágio",
    "junior": "Júnior",
    "pleno": "Pleno",
    "senior": "Sênior",
    "especialista": "Especialista",
}

_ROTULOS_NIVEL_ATUAL: dict[str, str] = {
    "primeiro_emprego": "primeiro emprego",
    "aprendiz": "aprendiz",
    "estagiario": "estagiário",
    "junior": "júnior",
    "pleno": "pleno",
    "senior": "sênior",
    "especialista": "especialista",
    "nao_informado": "não informado",
}


# ---------------------------------------------------------------------------
# Links sanitization (linksService.ts)
# ---------------------------------------------------------------------------
def _limpar_url(url: str) -> str:
    return re.sub(r"/+$", "", (url or "").strip())


def sanitizar_links(links: list[dict[str, Any]]) -> list[dict[str, Any]]:
    por_chave: dict[str, dict[str, Any]] = {}
    por_tipo: dict[str, str] = {}

    for link in links:
        if not isinstance(link, dict):
            continue
        url = _limpar_url(str(link.get("url") or ""))
        if not url:
            continue
        tipo = str(link.get("tipo") or TipoLink.OUTRO.value)
        normalizado = {**link, "tipo": tipo, "url": url}
        chave = f"{tipo}:{url.lower()}"
        por_chave[chave] = normalizado
        por_tipo[tipo] = chave

    return [por_chave[chave] for chave in por_tipo.values() if chave in por_chave]


# ---------------------------------------------------------------------------
# Modalidade preference (modalidadePreferenciaService.ts)
# ---------------------------------------------------------------------------
def ajustar_modalidade_preferida(aceitas: list[str], preferida: str | None = None) -> str | None:
    if len(aceitas) == 1:
        return aceitas[0]
    if preferida and preferida in aceitas:
        return preferida
    return None


def modalidades_aceitas_ativas(candidato: dict[str, Any]) -> list[str]:
    objetivo = candidato.get("objetivoProfissional") or {}
    opcoes = objetivo.get("opcoes") or []
    if objetivo.get("modo") == "definido" and opcoes and opcoes[0].get("modalidadesAceitas"):
        return list(opcoes[0]["modalidadesAceitas"])
    return list(candidato.get("modalidadesPreferidas") or [])


def modalidade_preferida_ativa(candidato: dict[str, Any]) -> str | None:
    objetivo = candidato.get("objetivoProfissional") or {}
    opcoes = objetivo.get("opcoes") or []
    if objetivo.get("modo") == "definido" and opcoes:
        return ajustar_modalidade_preferida(
            list(opcoes[0].get("modalidadesAceitas") or []),
            opcoes[0].get("modalidadePreferida"),
        )
    return ajustar_modalidade_preferida(
        list(candidato.get("modalidadesPreferidas") or []),
        candidato.get("modalidadePreferida"),
    )


# ---------------------------------------------------------------------------
# Contract helpers (objetivoContratoService.ts)
# ---------------------------------------------------------------------------
def contrato_inferido_por_nivel(nivel: str | None) -> str | None:
    return _CONTRATOS_POR_NIVEL.get(nivel) if nivel else None


def contratos_visiveis_para_nivel(nivel: str | None) -> bool:
    return not bool(contrato_inferido_por_nivel(nivel))


def contratos_efetivos_da_opcao(opcao: dict[str, Any] | None) -> list[str]:
    if not opcao:
        return []
    inferido = contrato_inferido_por_nivel(opcao.get("nivelAlvo"))
    if inferido:
        return [inferido]
    return list(opcao.get("tiposContratoAceitos") or [])


def termo_busca_contrato_inferido(nivel: str | None) -> str | None:
    return _TERMOS_BUSCA_POR_NIVEL.get(nivel) if nivel else None


# ---------------------------------------------------------------------------
# Objetivo profissional normalization (objetivoProfissionalService.ts)
# ---------------------------------------------------------------------------
def _texto_limpo(valor: Any, fallback: str = "") -> str:
    if isinstance(valor, str):
        return re.sub(r"\s+", " ", valor.strip())
    return fallback


def _array_texto(valor: Any) -> list[str]:
    if isinstance(valor, list):
        return [_texto_limpo(item) for item in valor if _texto_limpo(item)]
    if isinstance(valor, str):
        return separar_valores_lista(valor)
    return []


def _normalizar_opcao(valor: Any, indice: int) -> dict[str, Any] | None:
    dados = valor if isinstance(valor, dict) else {}
    cargo_ou_area = _texto_limpo(dados.get("cargoOuArea"))
    if not cargo_ou_area:
        return None
    padrao_modalidades = [Modalidade.REMOTO.value, Modalidade.HIBRIDO.value, Modalidade.PRESENCIAL.value]
    modalidades_raw = dados.get("modalidadesAceitas")
    modalidades_aceitas = (
        list(modalidades_raw) if isinstance(modalidades_raw, list) and modalidades_raw else padrao_modalidades
    )
    contratos_raw = dados.get("tiposContratoAceitos")
    tipos_contrato = list(contratos_raw) if isinstance(contratos_raw, list) and contratos_raw else ["Indiferente"]
    opcao: dict[str, Any] = {
        "id": _texto_limpo(dados.get("id"), f"objetivo-{indice + 1}"),
        "cargoOuArea": cargo_ou_area,
        "nivelAlvo": dados.get("nivelAlvo") or "Indiferente",
        "tiposContratoAceitos": tipos_contrato,
        "modalidadesAceitas": modalidades_aceitas,
    }
    preferida = ajustar_modalidade_preferida(modalidades_aceitas, dados.get("modalidadePreferida"))
    if preferida:
        opcao["modalidadePreferida"] = preferida
    return opcao


def normalizar_objetivo_profissional(valor: Any) -> dict[str, Any]:
    dados = valor if isinstance(valor, dict) else {}
    opcoes_raw = dados.get("opcoes")
    opcoes: list[dict[str, Any]] = []
    if isinstance(opcoes_raw, list):
        for idx, item in enumerate(opcoes_raw[:3]):
            normalizada = _normalizar_opcao(item, idx)
            if normalizada:
                opcoes.append(normalizada)

    cargo_legado = _texto_limpo(dados.get("cargoDesejado"))
    if not opcoes and cargo_legado:
        padrao_modalidades = [Modalidade.REMOTO.value, Modalidade.HIBRIDO.value, Modalidade.PRESENCIAL.value]
        modalidades_raw = dados.get("modalidadesAceitas")
        modalidades_aceitas = (
            list(modalidades_raw) if isinstance(modalidades_raw, list) and modalidades_raw else padrao_modalidades
        )
        contratos_raw = dados.get("tiposContratoAceitos")
        tipos_contrato = list(contratos_raw) if isinstance(contratos_raw, list) and contratos_raw else ["Indiferente"]
        opcao_legada: dict[str, Any] = {
            "id": "objetivo-1",
            "cargoOuArea": cargo_legado,
            "nivelAlvo": dados.get("nivelAlvo") or "Indiferente",
            "tiposContratoAceitos": tipos_contrato,
            "modalidadesAceitas": modalidades_aceitas,
        }
        preferida = ajustar_modalidade_preferida(modalidades_aceitas, dados.get("modalidadePreferida"))
        if preferida:
            opcao_legada["modalidadePreferida"] = preferida
        opcoes = [opcao_legada]

    modo_raw = dados.get("modo")
    if modo_raw == "exploracao":
        modo = "exploracao"
    elif modo_raw in ("definido", "multiplas_opcoes"):
        modo = "definido"
    else:
        modo = "definido" if opcoes else "exploracao"

    prefs_raw = dados.get("preferenciasExploracao")
    prefs = prefs_raw if isinstance(prefs_raw, dict) else {}
    return {
        "modo": modo,
        "opcoes": opcoes,
        "preferenciasExploracao": {"interesses": _array_texto(prefs.get("interesses"))},
    }


# ---------------------------------------------------------------------------
# Escolaridade inference (escolaridadeService.ts)
# ---------------------------------------------------------------------------
def inferir_tipo_formacao(escolaridade: dict[str, Any]) -> str | None:
    if escolaridade.get("tipoFormacao"):
        return str(escolaridade["tipoFormacao"])
    texto = normalizar_texto(f"{escolaridade.get('nivel', '')} {escolaridade.get('curso', '')}")
    if re.search(r"doutorado|doutor", texto):
        return "doutorado"
    if re.search(r"mestrado|mestre", texto):
        return "mestrado"
    if "mba" in texto:
        return "mba"
    if re.search(r"pos|especializacao", texto):
        return "pos_graduacao"
    if "tecnologo" in texto:
        return "tecnologo"
    if re.search(r"bacharel|graduacao|superior", texto):
        return "bacharelado"
    if "licenciatura" in texto:
        return "licenciatura"
    if "tecnico" in texto:
        return "ensino_tecnico"
    if "medio" in texto:
        return "ensino_medio"
    if "fundamental" in texto:
        return "ensino_fundamental"
    return None


def _nivel_por_formacao(tipo: str | None, concluida: bool) -> str:
    if tipo == "ensino_fundamental":
        return "fundamental_completo" if concluida else "fundamental_em_andamento"
    if tipo == "ensino_medio":
        return "medio_completo" if concluida else "medio_em_andamento"
    if tipo == "ensino_tecnico":
        return "tecnico_completo" if concluida else "tecnico_em_andamento"
    if tipo in ("tecnologo", "bacharelado", "licenciatura"):
        return "superior_completo" if concluida else "superior_em_andamento"
    if tipo in ("pos_graduacao", "mba"):
        return "pos_completa" if concluida else "pos_em_andamento"
    if tipo == "mestrado":
        return "mestrado_completo" if concluida else "mestrado_em_andamento"
    if tipo == "doutorado":
        return "doutorado_completo" if concluida else "doutorado_em_andamento"
    return "nao_informado"


def inferir_maior_nivel_escolaridade(escolaridades: list[dict[str, Any]]) -> str:
    maior = "nao_informado"
    for esc in escolaridades:
        tipo = inferir_tipo_formacao(esc)
        concluida = esc.get("status") == StatusCurso.CONCLUIDO.value
        nivel = _nivel_por_formacao(tipo, concluida)
        if _ORDEM_NIVEL_ESCOLARIDADE[nivel] > _ORDEM_NIVEL_ESCOLARIDADE[maior]:
            maior = nivel
    return maior


def rotulo_maior_nivel_escolaridade(nivel: str) -> str:
    return _ROTULOS_ESCOLARIDADE.get(nivel, "Não informado")


# ---------------------------------------------------------------------------
# Current seniority inference (nivelAtualService.ts)
# ---------------------------------------------------------------------------
def _contem_qualquer(texto: str, termos: list[str]) -> bool:
    return any(normalizar_texto(t) in texto for t in termos if t)


def inferir_nivel_atual(candidato: dict[str, Any]) -> str:
    experiencias = candidato.get("experiencias") or []
    escolaridades = candidato.get("escolaridades") or []
    competencias = candidato.get("competencias") or []
    certificados = candidato.get("certificados") or []
    links = candidato.get("links") or []

    texto_exp = normalizar_texto(
        " ".join(f"{e.get('cargo', '')} {e.get('descricao', '')}" for e in experiencias)
    )
    if _contem_qualquer(texto_exp, ["aprendiz", "jovem aprendiz"]):
        return "aprendiz"
    if _contem_qualquer(texto_exp, ["estagio", "estagiario", "estagiaria"]):
        return "estagiario"

    if not experiencias:
        if any(e.get("status") == StatusCurso.CURSANDO.value for e in escolaridades):
            return "estagiario"
        tem_projeto = any(
            l.get("tipo")
            in (TipoLink.GITHUB.value, TipoLink.PORTFOLIO.value, TipoLink.BEHANCE.value, TipoLink.DRIBBBLE.value)
            and str(l.get("url") or "").strip()
            for l in links
        )
        if tem_projeto or competencias or certificados:
            return "primeiro_emprego"
        legado = candidato.get("nivelExperiencia")
        return _FALLBACK_LEGADO.get(legado, "nao_informado") if legado else "nao_informado"

    area_info = candidato.get("areaInteresse") or {}
    area_nome = area_info.get("nome") or NomeArea.OUTRO.value
    termos_area = [
        *_PALAVRAS_POR_AREA.get(area_nome, []),
        area_info.get("nomePersonalizado") or "",
        *[c.get("nome", "") for c in competencias],
    ]
    termos_area = [t for t in termos_area if t]
    relacionada = bool(termos_area) and _contem_qualquer(texto_exp, termos_area)

    meses = sum(
        calcular_duracao_meses(
            e.get("dataInicio"),
            None if e.get("empregoAtual") else (e.get("dataFim") or e.get("dataInicio")),
        )
        for e in experiencias
    )

    if not relacionada:
        legado = candidato.get("nivelExperiencia")
        mapped = _FALLBACK_LEGADO.get(legado) if legado else None
        if mapped and mapped not in ("pleno", "senior"):
            return mapped
        return "junior"

    if _contem_qualquer(texto_exp, ["especialista"]):
        return "especialista"
    if _contem_qualquer(texto_exp, ["senior", "sr"]) and meses >= 60:
        return "senior"
    if _contem_qualquer(texto_exp, ["pleno"]) and meses >= 36:
        return "pleno"
    if meses >= 96:
        return "senior"
    if meses >= 48:
        return "pleno"
    return "junior"


def senioridade_atual_inferida(candidato: dict[str, Any]) -> str | None:
    return _SENIORIDADE_POR_NIVEL_ATUAL.get(inferir_nivel_atual(candidato))


def rotulo_nivel_atual(candidato: dict[str, Any]) -> str:
    return _ROTULOS_NIVEL_ATUAL.get(inferir_nivel_atual(candidato), "não informado")


# ---------------------------------------------------------------------------
# Candidate normalization (draftService.ts)
# ---------------------------------------------------------------------------
def normalizar_candidato(dados: dict[str, Any]) -> dict[str, Any]:
    raw = dados if isinstance(dados, dict) else {}
    area_raw = raw.get("areaInteresse") if isinstance(raw.get("areaInteresse"), dict) else {}
    area_interesse: dict[str, Any] = {
        "idArea": str(area_raw.get("idArea") or gerar_id("area")),
        "nome": str(area_raw.get("nome") or NomeArea.OUTRO.value),
    }
    if area_raw.get("nomePersonalizado"):
        area_interesse["nomePersonalizado"] = str(area_raw["nomePersonalizado"])

    modalidades_raw = raw.get("modalidadesPreferidas")
    modalidades_preferidas = list(modalidades_raw) if isinstance(modalidades_raw, list) else []
    modalidade_preferida = ajustar_modalidade_preferida(modalidades_preferidas, raw.get("modalidadePreferida"))

    escolaridades: list[dict[str, Any]] = []
    for esc in raw.get("escolaridades") or []:
        if not isinstance(esc, dict):
            continue
        item = {
            "idEscolaridade": str(esc.get("idEscolaridade") or gerar_id("esc")),
            "instituicao": str(esc.get("instituicao") or ""),
            "curso": str(esc.get("curso") or ""),
            "nivel": str(esc.get("nivel") or ""),
            "status": str(esc.get("status") or StatusCurso.CURSANDO.value),
            "dataInicio": str(esc.get("dataInicio") or ""),
        }
        if esc.get("dataFim"):
            item["dataFim"] = str(esc["dataFim"])
        tipo_formacao = esc.get("tipoFormacao") or inferir_tipo_formacao(item)
        if tipo_formacao:
            item["tipoFormacao"] = tipo_formacao
        escolaridades.append(item)

    experiencias: list[dict[str, Any]] = []
    for exp in raw.get("experiencias") or []:
        if not isinstance(exp, dict):
            continue
        item = {
            "idExperiencia": str(exp.get("idExperiencia") or gerar_id("exp")),
            "empresa": str(exp.get("empresa") or ""),
            "cargo": str(exp.get("cargo") or ""),
            "descricao": str(exp.get("descricao") or ""),
            "dataInicio": str(exp.get("dataInicio") or ""),
            "empregoAtual": bool(exp.get("empregoAtual", False)),
        }
        if exp.get("dataFim"):
            item["dataFim"] = str(exp["dataFim"])
        experiencias.append(item)

    competencias: list[dict[str, Any]] = []
    for comp in raw.get("competencias") or []:
        if not isinstance(comp, dict):
            continue
        competencias.append(
            {
                "idCompetencia": str(comp.get("idCompetencia") or gerar_id("comp")),
                "nome": str(comp.get("nome") or ""),
                "tipo": str(comp.get("tipo") or "Técnica"),
            }
        )

    certificados: list[dict[str, Any]] = []
    for cert in raw.get("certificados") or []:
        if not isinstance(cert, dict):
            continue
        item = {
            "idCertificado": str(cert.get("idCertificado") or gerar_id("cert")),
            "titulo": str(cert.get("titulo") or ""),
            "instituicao": str(cert.get("instituicao") or ""),
        }
        for opt_key in ("cargaHoraria", "dataEmissao", "nomeArquivo", "tipoArquivo"):
            if cert.get(opt_key):
                item[opt_key] = str(cert[opt_key])
        certificados.append(item)

    idiomas: list[dict[str, Any]] = []
    for idioma in raw.get("idiomas") or []:
        if not isinstance(idioma, dict):
            continue
        idiomas.append(
            {
                "idIdioma": str(idioma.get("idIdioma") or gerar_id("idi")),
                "nome": str(idioma.get("nome") or ""),
                "nivelProficiencia": str(idioma.get("nivelProficiencia") or "Básico"),
            }
        )

    links_raw = [
        {
            "idLink": str(link.get("idLink") or gerar_id("link")),
            "tipo": str(link.get("tipo") or TipoLink.OUTRO.value),
            "url": str(link.get("url") or ""),
        }
        for link in (raw.get("links") or [])
        if isinstance(link, dict)
    ]

    candidato: dict[str, Any] = {
        "idCandidato": str(raw.get("idCandidato") or gerar_id("cand")),
        "nome": str(raw.get("nome") or ""),
        "email": str(raw.get("email") or ""),
        "telefone": str(raw.get("telefone") or ""),
        "cidade": str(raw.get("cidade") or ""),
        "estado": str(raw.get("estado") or ""),
        "areaInteresse": area_interesse,
        "objetivoProfissional": normalizar_objetivo_profissional(raw.get("objetivoProfissional")),
        "modalidadesPreferidas": modalidades_preferidas,
        "disponibilidadeMudanca": str(raw.get("disponibilidadeMudanca") or "prefiro_nao_informar"),
        "preferenciaVagasPcd": str(raw.get("preferenciaVagasPcd") or "prefiro_nao_informar"),
        "escolaridades": escolaridades,
        "experiencias": experiencias,
        "competencias": competencias,
        "certificados": certificados,
        "idiomas": idiomas,
        "links": sanitizar_links(links_raw),
    }
    if modalidade_preferida:
        candidato["modalidadePreferida"] = modalidade_preferida
    if raw.get("nivelExperiencia"):
        candidato["nivelExperiencia"] = str(raw["nivelExperiencia"])
    if isinstance(raw.get("curriculo"), dict):
        curr = raw["curriculo"]
        candidato["curriculo"] = {
            "idCurriculo": str(curr.get("idCurriculo") or gerar_id("curr")),
            "nomeArquivo": str(curr.get("nomeArquivo") or ""),
            "formato": str(curr.get("formato") or "PDF"),
            "dataUpload": str(curr.get("dataUpload") or ""),
        }
    return candidato


# ---------------------------------------------------------------------------
# Candidate validation (validationService.ts)
# ---------------------------------------------------------------------------
def validar_email(email: str) -> bool:
    return bool(_EMAIL_RE.match((email or "").strip()))


def validar_url(url: str) -> bool:
    return bool(_URL_RE.match((url or "").strip()))


def validar_telefone(telefone: str) -> bool:
    digitos = re.sub(r"\D", "", telefone or "")
    return 10 <= len(digitos) <= 11


def validar_dados_pessoais(dados: dict[str, Any]) -> dict[str, str]:
    erros: dict[str, str] = {}
    if not str(dados.get("nome") or "").strip():
        erros["nome"] = "Informe seu nome completo."
    email = str(dados.get("email") or "").strip()
    if not email:
        erros["email"] = "Informe seu e-mail."
    elif not validar_email(email):
        erros["email"] = "Informe um e-mail válido."
    telefone = str(dados.get("telefone") or "").strip()
    if not telefone:
        erros["telefone"] = "Informe seu telefone."
    elif not validar_telefone(telefone):
        erros["telefone"] = "Informe um telefone válido com DDD."
    if not str(dados.get("cidade") or "").strip():
        erros["cidade"] = "Informe sua cidade."
    if not str(dados.get("estado") or "").strip():
        erros["estado"] = "Informe seu estado."
    return erros


def validar_area_interesse(dados: dict[str, Any]) -> dict[str, str]:
    erros: dict[str, str] = {}
    area = dados.get("areaInteresse") or {}
    if not area.get("nome"):
        erros["areaInteresse"] = "Selecione uma área de interesse."
    if area.get("nome") == "Outro" and not str(area.get("nomePersonalizado") or "").strip():
        erros["areaInteressePersonalizada"] = "Descreva sua área de interesse."
    return erros


def validar_objetivo_profissional(dados: dict[str, Any]) -> dict[str, str]:
    erros: dict[str, str] = {}
    objetivo = dados.get("objetivoProfissional") or {}
    modo = objetivo.get("modo")
    if not modo:
        erros["modo"] = "Escolha como quer orientar sua busca profissional."
        return erros

    if modo == "definido":
        opcoes = objetivo.get("opcoes") or []
        if not opcoes:
            erros["opcoes"] = "Informe pelo menos um objetivo."
        if len(opcoes) > 3:
            erros["opcoes"] = "Informe no máximo 3 objetivos."
        for idx, opcao in enumerate(opcoes):
            if not str(opcao.get("cargoOuArea") or "").strip():
                erros[f"opcao_{idx}"] = "Informe o cargo ou área deste objetivo."
            modalidades = opcao.get("modalidadesAceitas") or []
            if not modalidades:
                erros[f"modalidades_{idx}"] = "Selecione pelo menos uma modalidade."
            preferida = opcao.get("modalidadePreferida")
            if preferida and preferida not in modalidades:
                erros[f"modalidadePreferida_{idx}"] = "A modalidade preferida precisa estar entre as modalidades aceitas."
            if contratos_visiveis_para_nivel(opcao.get("nivelAlvo")) and not (opcao.get("tiposContratoAceitos") or []):
                erros[f"contratos_{idx}"] = "Selecione pelo menos um tipo de contrato."

    if modo == "exploracao":
        preferencias = objetivo.get("preferenciasExploracao") or {}
        sinais = (
            len(preferencias.get("interesses") or [])
            + len(dados.get("competencias") or [])
            + len(dados.get("escolaridades") or [])
            + len(dados.get("experiencias") or [])
            + len(dados.get("certificados") or [])
            + len(dados.get("idiomas") or [])
        )
        if sinais == 0:
            erros["preferenciasExploracao"] = (
                "Conte ao menos alguns interesses ou preencha competências, formação, "
                "experiências, certificados ou idiomas."
            )
    return erros


def validar_links(links: list[dict[str, Any]]) -> dict[str, str]:
    erros: dict[str, str] = {}
    for idx, link in enumerate(links):
        url = str(link.get("url") or "")
        if url and not validar_url(url):
            erros[f"link_{idx}"] = "URL inválida. Use o formato https://..."
    return erros


def validar_candidato(dados: dict[str, Any]) -> dict[str, Any]:
    erros: dict[str, str] = {}
    erros.update(validar_dados_pessoais(dados))
    erros.update(validar_area_interesse(dados))
    erros.update(validar_objetivo_profissional(dados))
    erros.update(validar_links(dados.get("links") or []))
    return {"valido": len(erros) == 0, "erros": erros}
