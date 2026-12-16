"""Domain services for Employability Score v2, Benchmark, What-If Simulator, and Career Suggestions.

Mirrors analysisService.ts, benchmarkService.ts, ScoreSimulator.tsx, and sugestaoCarreiraService.ts.
"""

from __future__ import annotations

import copy
import re
from datetime import datetime, timedelta, timezone
from typing import Any

from candidates.services import (
    inferir_maior_nivel_escolaridade,
    inferir_nivel_atual,
    modalidade_preferida_ativa,
    modalidades_aceitas_ativas,
    rotulo_maior_nivel_escolaridade,
    rotulo_nivel_atual,
)
from core.enums import FormatoCurriculo, Modalidade, NomeArea, StatusCurso, TipoCompetencia, TipoLink
from core.utils import calcular_duracao_meses, deduplicar_textos, gerar_id, js_round, normalizar_texto, now_iso
from references.services import competencias_referencia_da_area

CATEGORIAS_PONTUACAO: list[dict[str, Any]] = [
    {"chave": "competenciasRelevantes", "label": "Competências relevantes", "maximo": 30},
    {"chave": "experienciaEvidencias", "label": "Experiência e evidências práticas", "maximo": 25},
    {"chave": "projetosEntregas", "label": "Projetos e entregas demonstráveis", "maximo": 20},
    {"chave": "consistenciaPerfil", "label": "Consistência do perfil profissional", "maximo": 15},
    {"chave": "curriculoApresentacao", "label": "Currículo e apresentação profissional", "maximo": 10},
]

_MAXIMOS: dict[str, int] = {cat["chave"]: cat["maximo"] for cat in CATEGORIAS_PONTUACAO}

BENCHMARK_POR_AREA: dict[str, dict[str, int]] = {
    NomeArea.TECNOLOGIA_DADOS.value: {
        "competenciasRelevantes": 20,
        "experienciaEvidencias": 15,
        "projetosEntregas": 13,
        "consistenciaPerfil": 10,
        "curriculoApresentacao": 7,
    },
    NomeArea.SAUDE.value: {
        "competenciasRelevantes": 18,
        "experienciaEvidencias": 16,
        "projetosEntregas": 9,
        "consistenciaPerfil": 10,
        "curriculoApresentacao": 7,
    },
    NomeArea.GESTAO_NEGOCIOS.value: {
        "competenciasRelevantes": 19,
        "experienciaEvidencias": 16,
        "projetosEntregas": 10,
        "consistenciaPerfil": 10,
        "curriculoApresentacao": 7,
    },
    NomeArea.ENGENHARIA.value: {
        "competenciasRelevantes": 19,
        "experienciaEvidencias": 16,
        "projetosEntregas": 11,
        "consistenciaPerfil": 10,
        "curriculoApresentacao": 7,
    },
    NomeArea.COMERCIO_ATENDIMENTO.value: {
        "competenciasRelevantes": 16,
        "experienciaEvidencias": 15,
        "projetosEntregas": 8,
        "consistenciaPerfil": 9,
        "curriculoApresentacao": 7,
    },
    NomeArea.OUTRO.value: {
        "competenciasRelevantes": 17,
        "experienciaEvidencias": 14,
        "projetosEntregas": 9,
        "consistenciaPerfil": 9,
        "curriculoApresentacao": 7,
    },
}

_CAMINHOS_EXPLORACAO: list[dict[str, Any]] = [
    {
        "id": "atendimento",
        "area": "Atendimento",
        "cargosEntrada": ["Atendente", "Assistente de atendimento", "Suporte ao cliente"],
        "sinais": ["pessoas", "atendimento", "cliente", "comunicacao", "empatia", "resolver problemas", "negociacao"],
        "lacunas": ["ferramentas de CRM", "registro de atendimentos", "indicadores de satisfação"],
        "acaoPraticaInicial": "Comparar 5 vagas de atendimento de entrada e listar as rotinas mais repetidas.",
    },
    {
        "id": "administracao",
        "area": "Administração",
        "cargosEntrada": ["Auxiliar Administrativo", "Assistente Administrativo", "Recepcionista Administrativo"],
        "sinais": ["processos", "organizacao", "documentacao", "excel", "rotina", "planejamento", "administrativo"],
        "lacunas": ["Excel aplicado", "rotinas administrativas", "organização de documentos"],
        "acaoPraticaInicial": "Fazer uma atividade prática curta organizando uma planilha simples de controle.",
    },
    {
        "id": "recursos-humanos",
        "area": "Recursos Humanos",
        "cargosEntrada": ["Assistente de RH", "Auxiliar de RH", "Assistente de Departamento Pessoal"],
        "sinais": ["pessoas", "recrutamento", "treinamento", "comunicacao", "conflitos", "escuta", "documentacao"],
        "lacunas": ["triagem de currículos", "rotinas de recrutamento", "noções de departamento pessoal"],
        "acaoPraticaInicial": "Pesquisar a rotina de 3 vagas de Assistente de RH e montar uma lista de requisitos comuns.",
    },
    {
        "id": "tecnologia",
        "area": "Tecnologia",
        "cargosEntrada": ["Estágio em Tecnologia", "Suporte Técnico", "Assistente de Dados"],
        "sinais": ["tecnologia", "dados", "programacao", "excel", "power bi", "python", "react", "sistemas"],
        "lacunas": ["projeto prático", "ferramentas técnicas da área", "portfólio simples"],
        "acaoPraticaInicial": "Testar um projeto introdutório curto e documentar o resultado em uma página simples.",
    },
    {
        "id": "comercial-vendas",
        "area": "Comercial e Vendas",
        "cargosEntrada": ["Vendedor", "Assistente Comercial", "Consultor de Vendas Júnior"],
        "sinais": ["pessoas", "vendas", "negociacao", "cliente", "metas", "comercial", "comunicacao"],
        "lacunas": ["funil de vendas", "abordagem comercial", "registro de oportunidades"],
        "acaoPraticaInicial": "Observar 5 vagas comerciais de entrada e comparar metas, rotina e modelo de remuneração.",
    },
    {
        "id": "design",
        "area": "Design",
        "cargosEntrada": ["Assistente de Design", "Designer Júnior", "Estágio em Design"],
        "sinais": ["criatividade", "design", "figma", "visual", "detalhes", "produto", "pesquisa"],
        "lacunas": ["portfólio visual", "ferramenta de design", "processo de criação"],
        "acaoPraticaInicial": "Criar uma peça simples ou estudo visual e registrar o processo em portfólio.",
    },
    {
        "id": "logistica",
        "area": "Logística",
        "cargosEntrada": ["Auxiliar de Logística", "Assistente de Operações", "Conferente"],
        "sinais": ["processos", "operacoes", "logistica", "estoque", "tarefas praticas", "organizacao", "planejamento"],
        "lacunas": ["controle de estoque", "rotinas de expedição", "indicadores operacionais"],
        "acaoPraticaInicial": "Comparar vagas de auxiliar de logística e anotar ferramentas e turnos mais pedidos.",
    },
]


# ---------------------------------------------------------------------------
# Score v2 Engine (analysisService.ts)
# ---------------------------------------------------------------------------
def _limitar(pontos: float, maximo: int) -> int:
    return max(0, min(maximo, js_round(pontos)))


def _categoria(
    chave: str,
    titulo: str,
    pontos: float,
    justificativa: str,
    evidencias: list[str],
    como_melhorar: list[str],
) -> dict[str, Any]:
    return {
        "chave": chave,
        "titulo": titulo,
        "pontos": _limitar(pontos, _MAXIMOS[chave]),
        "maximo": _MAXIMOS[chave],
        "justificativa": justificativa,
        "evidencias": deduplicar_textos([e for e in evidencias if e])[:6],
        "comoMelhorar": deduplicar_textos(como_melhorar)[:4],
    }


def _texto_objetivo(candidato: dict[str, Any]) -> str:
    obj = candidato.get("objetivoProfissional") or {}
    if obj.get("modo") == "definido":
        return " ".join(o.get("cargoOuArea", "") for o in (obj.get("opcoes") or []))
    prefs = obj.get("preferenciasExploracao") or {}
    return " ".join(prefs.get("interesses") or [])


def _area_evidencia(candidato: dict[str, Any]) -> str:
    area = candidato.get("areaInteresse") or {}
    nome = area.get("nome", "")
    texto = normalizar_texto(f"{nome} {area.get('nomePersonalizado') or ''} {_texto_objetivo(candidato)}")
    if nome == NomeArea.TECNOLOGIA_DADOS.value or re.search(r"tecnologia|dados|desenvolv|software|front|back|dev", texto):
        return "tecnologia"
    if re.search(r"design|ux|ui|produto visual|visual", texto):
        return "design"
    if nome == NomeArea.SAUDE.value or re.search(r"saude|clinica|paciente|fisioterapia|enfermagem", texto):
        return "saude"
    if nome == NomeArea.GESTAO_NEGOCIOS.value or re.search(r"rh|recurso|administra|gestao|negocio|financeiro", texto):
        return "gestao"
    return "outra"


def _link_tem_tipo_ou_dominio(candidato: dict[str, Any], termos: list[str]) -> bool:
    for link in candidato.get("links") or []:
        url_raw = str(link.get("url") or "").strip()
        if not url_raw:
            continue
        tipo = normalizar_texto(link.get("tipo", ""))
        url = normalizar_texto(url_raw)
        if any(t in tipo or t in url for t in termos):
            return True
    return False


def _tem_linkedin(candidato: dict[str, Any]) -> bool:
    return _link_tem_tipo_ou_dominio(candidato, ["linkedin"])


def _tem_github(candidato: dict[str, Any]) -> bool:
    return _link_tem_tipo_ou_dominio(candidato, ["github"])


def _tem_portfolio(candidato: dict[str, Any]) -> bool:
    return _link_tem_tipo_ou_dominio(candidato, ["portfolio", "portf", "behance", "dribbble"])


def _obter_plataformas_evidencia(candidato: dict[str, Any]) -> str:
    area = _area_evidencia(candidato)
    if area == "tecnologia":
        return "GitHub, deploy ou portfólio técnico"
    if area == "design":
        return "Behance, Dribbble ou portfólio visual"
    if area == "saude":
        return "atividades práticas, extensão, registro ou formação aplicada"
    if area == "gestao":
        return "LinkedIn, projetos, cases ou estudos aplicados"
    return "portfólio, projetos ou links profissionais relevantes"


def _tem_evidencia_publica_adequada(candidato: dict[str, Any], github: dict[str, Any] | None = None) -> bool:
    area = _area_evidencia(candidato)
    if area == "tecnologia":
        return (
            _tem_github(candidato)
            or _tem_portfolio(candidato)
            or bool(github and github.get("encontrado") and (github.get("totalRepositoriosPublicos") or 0) > 0)
        )
    if area == "design":
        return _tem_portfolio(candidato)
    if area == "saude":
        return bool(candidato.get("escolaridades")) or bool(candidato.get("experiencias")) or _tem_portfolio(candidato)
    if area == "gestao":
        return _tem_linkedin(candidato) or _tem_portfolio(candidato) or bool(candidato.get("experiencias"))
    return _tem_portfolio(candidato) or _tem_linkedin(candidato) or bool(candidato.get("experiencias"))


def _candidato_inicio_carreira(candidato: dict[str, Any]) -> bool:
    nivel = inferir_nivel_atual(candidato)
    return (
        any(e.get("status") == StatusCurso.CURSANDO.value for e in (candidato.get("escolaridades") or []))
        or nivel in ("estagiario", "aprendiz", "primeiro_emprego")
        or (candidato.get("objetivoProfissional") or {}).get("modo") == "exploracao"
    )


def _referencias_da_area(candidato: dict[str, Any]) -> list[str]:
    area_nome = (candidato.get("areaInteresse") or {}).get("nome") or ""
    referencia = competencias_referencia_da_area(area_nome)
    objetivo_partes = [p for p in re.split(r"[\s,;/|-]+", _texto_objetivo(candidato)) if len(p.strip()) > 2]
    return deduplicar_textos([*referencia, *objetivo_partes])


def _competencia_relevante(nome: str, referencias: list[str], contexto: dict[str, Any] | None) -> bool:
    comp = normalizar_texto(nome)
    if any((normalizar_texto(r) in comp or comp in normalizar_texto(r)) for r in referencias):
        return True
    github = (contexto or {}).get("github") or {}
    if any(normalizar_texto(lang) == comp for lang in (github.get("linguagens") or [])):
        return True
    comp_cert = (contexto or {}).get("competenciasPorCertificado") or {}
    return any(normalizar_texto(item) == comp for lista in comp_cert.values() for item in lista)


def _calcular_competencias_relevantes(candidato: dict[str, Any], contexto: dict[str, Any] | None) -> dict[str, Any]:
    referencias = _referencias_da_area(candidato)
    comps_raw = candidato.get("competencias") or []
    competencias = deduplicar_textos([c.get("nome", "") for c in comps_raw])
    tecnicas = [
        nome
        for nome in competencias
        if any(
            normalizar_texto(c.get("nome", "")) == normalizar_texto(nome)
            and c.get("tipo") == TipoCompetencia.TECNICA.value
            for c in comps_raw
        )
    ]
    comportamentais = [
        nome
        for nome in competencias
        if any(
            normalizar_texto(c.get("nome", "")) == normalizar_texto(nome)
            and c.get("tipo") == TipoCompetencia.COMPORTAMENTAL.value
            for c in comps_raw
        )
    ]
    relevantes = [nome for nome in competencias if _competencia_relevante(nome, referencias, contexto)]
    github_langs = ((contexto or {}).get("github") or {}).get("linguagens") or []
    comp_certs = (contexto or {}).get("competenciasPorCertificado") or {}

    evidencias = [
        f"{len(relevantes)} competência(s) alinhada(s) ao objetivo ou área." if relevantes else "",
        f"{len(tecnicas)} competência(s) técnica(s) declarada(s)." if tecnicas else "",
        f"{len(comportamentais)} competência(s) comportamental(is) declarada(s)." if comportamentais else "",
        f"GitHub reforça: {', '.join(github_langs[:3])}." if github_langs else "",
    ]
    pontos = (
        min(len(relevantes) * 4, 18)
        + min(len(tecnicas) * 1.5, 5)
        + min(len(comportamentais) * 1.5, 4)
        + (2 if (tecnicas and comportamentais) else 0)
        + (1 if (github_langs or comp_certs) else 0)
    )
    return _categoria(
        "competenciasRelevantes",
        "Competências relevantes",
        pontos,
        (
            "Ainda há poucas competências declaradas para avaliar aderência com segurança."
            if not competencias
            else "A nota considera relevância, variedade e evidências; duplicatas e habilidades sem relação não inflam o score."
        ),
        evidencias,
        [
            "Priorizar competências centrais do objetivo.",
            "Evitar listas longas sem evidência prática.",
            "Conectar habilidades a projetos, experiências ou certificados relevantes.",
        ],
    )


def _experiencia_relacionada(exp_texto: str, candidato: dict[str, Any]) -> bool:
    texto = normalizar_texto(exp_texto)
    return any(len(normalizar_texto(r)) > 3 and normalizar_texto(r) in texto for r in _referencias_da_area(candidato))


def _experiencia_tem_transferiveis(exp_texto: str) -> bool:
    return bool(
        re.search(
            r"atendimento|cliente|comunic|lideran|organiz|planej|negocia|conflito|document|meta|treinamento|equipe|analise|resolver|projeto",
            normalizar_texto(exp_texto),
        )
    )


def _menciona_projeto(texto: str) -> bool:
    return bool(
        re.search(
            r"projeto|portfolio|case|campanha|extensao|prototipo|publicado|deploy|github|behance|dribbble",
            normalizar_texto(texto),
        )
    )


def _calcular_experiencia_evidencias(candidato: dict[str, Any], contexto: dict[str, Any] | None) -> dict[str, Any]:
    inicio = _candidato_inicio_carreira(candidato)
    exps = candidato.get("experiencias") or []
    evidencias: list[str] = []
    pontos = 0.0

    if exps:
        meses = sum(
            calcular_duracao_meses(
                e.get("dataInicio"),
                None if e.get("empregoAtual") else (e.get("dataFim") or e.get("dataInicio")),
            )
            for e in exps
        )
        diretas = [e for e in exps if _experiencia_relacionada(f"{e.get('cargo', '')} {e.get('descricao', '')}", candidato)]
        transferiveis = [
            e
            for e in exps
            if not _experiencia_relacionada(f"{e.get('cargo', '')} {e.get('descricao', '')}", candidato)
            and _experiencia_tem_transferiveis(f"{e.get('cargo', '')} {e.get('descricao', '')}")
        ]
        pontos += min(len(diretas) * 7, 14)
        pontos += min(len(transferiveis) * 3, 6)
        pontos += min(meses / 6, 5)
        evidencias.append(f"{len(exps)} experiência(s) cadastrada(s).")
        if diretas:
            evidencias.append(f"{len(diretas)} experiência(s) com relação direta ou textual com a área.")
        if transferiveis:
            evidencias.append(f"{len(transferiveis)} experiência(s) com competências transferíveis identificáveis.")
    elif inicio:
        pontos += 8
        evidencias.append("Perfil de início de carreira não foi tratado como ausência total de evidência.")

    if any(e.get("status") == StatusCurso.CURSANDO.value for e in (candidato.get("escolaridades") or [])):
        pontos += 4
        evidencias.append("Formação em andamento pode substituir parcialmente a falta de vínculo formal.")
    if _tem_evidencia_publica_adequada(candidato, (contexto or {}).get("github")):
        pontos += 5 if inicio else 3
        evidencias.append(f"Há evidência prática adequada à área ({_obter_plataformas_evidencia(candidato)}).")

    return _categoria(
        "experienciaEvidencias",
        "Experiência e evidências práticas",
        pontos,
        "A dimensão pondera experiência direta, relacionada e transferível; não pontua apenas por meses ou quantidade de cargos.",
        evidencias,
        [
            "Descrever responsabilidades e resultados nas experiências.",
            "Adicionar projetos acadêmicos, voluntários ou autônomos quando não houver experiência formal.",
            "Explicar competências transferíveis na transição de carreira.",
        ],
    )


def _calcular_projetos_entregas(candidato: dict[str, Any], contexto: dict[str, Any] | None) -> dict[str, Any]:
    area = _area_evidencia(candidato)
    github = (contexto or {}).get("github") or {}
    evidencias: list[str] = []
    pontos = 0.0

    if _tem_portfolio(candidato):
        pontos += 10 if area == "design" else 7
        evidencias.append(
            "Portfólio/Behance/Dribbble reconhecido como evidência principal para Design."
            if area == "design"
            else "Portfólio ou link profissional cadastrado."
        )
    if area == "tecnologia" and (_tem_github(candidato) or github.get("encontrado")):
        pontos += 5
        evidencias.append("GitHub considerado como evidência relevante para Tecnologia.")
        repos_pub = int(github.get("totalRepositoriosPublicos") or 0)
        if repos_pub:
            pontos += min(repos_pub, 4)
            evidencias.append(f"{repos_pub} repositório(s) público(s) no GitHub.")
        if github.get("temReadmePerfil"):
            pontos += 1
            evidencias.append("README de perfil no GitHub.")
    if any(_menciona_projeto(f"{e.get('cargo', '')} {e.get('descricao', '')}") for e in (candidato.get("experiencias") or [])):
        pontos += 4
        evidencias.append("Experiências mencionam projetos, cases ou entregas.")
    if any(e.get("status") == StatusCurso.CURSANDO.value for e in (candidato.get("escolaridades") or [])):
        pontos += 2
        evidencias.append("Formação em andamento pode gerar projetos acadêmicos ou de extensão.")

    return _categoria(
        "projetosEntregas",
        "Projetos e entregas demonstráveis",
        pontos,
        (
            "Para tecnologia, GitHub e portfólio técnico contam como evidências fortes."
            if area == "tecnologia"
            else "A evidência foi adaptada à área; GitHub não é exigido fora de contextos técnicos."
        ),
        evidencias,
        [
            "Publicar pelo menos uma entrega revisável.",
            "Documentar objetivo, ferramentas, resultados e contribuição individual.",
            f"Usar evidências adequadas à área: {_obter_plataformas_evidencia(candidato)}.",
        ],
    )


def _calcular_consistencia_perfil(
    candidato: dict[str, Any],
    comp_det: dict[str, Any],
    exp_det: dict[str, Any],
    proj_det: dict[str, Any],
) -> dict[str, Any]:
    obj = candidato.get("objetivoProfissional") or {}
    modo = obj.get("modo")
    opcoes = obj.get("opcoes") or []
    evidencias: list[str] = []
    pontos = 5 if modo == "exploracao" else 0

    if modo == "definido" and any(str(o.get("cargoOuArea") or "").strip() for o in opcoes):
        pontos += 4
        evidencias.append("Objetivo profissional definido sem repetir localização.")
    elif modo == "exploracao":
        evidencias.append("Modo exploração avaliado pela consistência interna dos dados, não pela ausência de cargo.")

    if comp_det["pontos"] >= 12:
        pontos += 4
        evidencias.append("Competências têm relação perceptível com área ou objetivo.")
    if exp_det["pontos"] >= 10 or proj_det["pontos"] >= 8:
        pontos += 4
        evidencias.append("Experiências ou projetos sustentam a direção profissional.")
    if _tem_linkedin(candidato) or _tem_portfolio(candidato) or _tem_github(candidato):
        pontos += 2
        evidencias.append("Links profissionais ajudam a confirmar a narrativa do perfil.")

    return _categoria(
        "consistenciaPerfil",
        "Consistência do perfil profissional",
        pontos,
        "A dimensão observa coerência entre objetivo, competências, experiências, formação, projetos e links.",
        evidencias,
        [
            "Alinhar o resumo profissional ao objetivo.",
            "Remover sinais contraditórios ou explicar transição de carreira.",
            "Conectar formação, experiências e projetos à mesma narrativa.",
        ],
    )


def _calcular_curriculo_apresentacao(candidato: dict[str, Any]) -> dict[str, Any]:
    evidencias: list[str] = []
    pontos = 1

    if str(candidato.get("nome") or "").strip() and str(candidato.get("email") or "").strip() and str(candidato.get("telefone") or "").strip():
        pontos += 2
        evidencias.append("Contato principal preenchido.")
    if str(candidato.get("cidade") or "").strip() and str(candidato.get("estado") or "").strip():
        pontos += 1
        evidencias.append("Cidade e estado estruturados no cadastro.")
    if candidato.get("competencias"):
        pontos += 2
        evidencias.append("Dados estruturados de competências disponíveis.")
    if candidato.get("experiencias") or candidato.get("escolaridades"):
        pontos += 2
        evidencias.append("Formação ou experiência estruturada disponível.")
    if any(str(l.get("url") or "").strip() for l in (candidato.get("links") or [])):
        pontos += 1
        evidencias.append("Links profissionais cadastrados.")
    if candidato.get("curriculo"):
        pontos += 1
        evidencias.append("Currículo anexado melhora a confiança da análise.")
    else:
        evidencias.append("Sem currículo anexado; o score usa dados estruturados do formulário.")

    return _categoria(
        "curriculoApresentacao",
        "Currículo e apresentação profissional",
        pontos,
        "Currículo anexado não é binário: dados estruturados suficientes mantêm a dimensão avaliada.",
        evidencias,
        [
            "Anexar currículo quando quiser refinar a análise.",
            "Manter contato, formação, experiências e links coerentes.",
            "Evitar divergência entre formulário e currículo.",
        ],
    )


def _calcular_pontuacao(candidato: dict[str, Any], contexto: dict[str, Any] | None = None) -> dict[str, Any]:
    comp = _calcular_competencias_relevantes(candidato, contexto)
    exp = _calcular_experiencia_evidencias(candidato, contexto)
    proj = _calcular_projetos_entregas(candidato, contexto)
    cons = _calcular_consistencia_perfil(candidato, comp, exp, proj)
    curr = _calcular_curriculo_apresentacao(candidato)
    detalhes = {
        "competenciasRelevantes": comp,
        "experienciaEvidencias": exp,
        "projetosEntregas": proj,
        "consistenciaPerfil": cons,
        "curriculoApresentacao": curr,
    }
    total = sum(detalhes[c["chave"]]["pontos"] for c in CATEGORIAS_PONTUACAO)
    return {"total": _limitar(total, 100), "detalhes": detalhes}


def calcular_score(candidato: dict[str, Any], contexto: dict[str, Any] | None = None) -> int:
    return _calcular_pontuacao(candidato, contexto)["total"]


def _identificar_competencias_faltantes(candidato: dict[str, Any], contexto: dict[str, Any] | None = None) -> list[str]:
    area_nome = (candidato.get("areaInteresse") or {}).get("nome") or ""
    referencia = competencias_referencia_da_area(area_nome)
    nomes_atuais = {normalizar_texto(c.get("nome", "")) for c in (candidato.get("competencias") or [])}
    for lang in ((contexto or {}).get("github") or {}).get("linguagens") or []:
        nomes_atuais.add(normalizar_texto(lang))
    for lista in ((contexto or {}).get("competenciasPorCertificado") or {}).values():
        for item in lista:
            nomes_atuais.add(normalizar_texto(item))
    return [c for c in referencia if normalizar_texto(c) not in nomes_atuais][:5]


def _certificado_relevante(candidato: dict[str, Any], contexto: dict[str, Any] | None = None) -> bool:
    referencias = _referencias_da_area(candidato)
    comp_cert = (contexto or {}).get("competenciasPorCertificado") or {}
    for cert in candidato.get("certificados") or []:
        titulo = normalizar_texto(cert.get("titulo", ""))
        if any(normalizar_texto(r) in titulo for r in referencias):
            return True
        if comp_cert.get(cert.get("idCertificado", "")):
            return True
    return False


def _gerar_checklist_perfil(candidato: dict[str, Any], contexto: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    area = _area_evidencia(candidato)
    obj = candidato.get("objetivoProfissional") or {}
    objetivo_estagio = obj.get("modo") == "definido" and any(
        "estagio" in normalizar_texto(o.get("nivelAlvo") or "") for o in (obj.get("opcoes") or [])
    )
    escs = candidato.get("escolaridades") or []
    tem_formacao = bool(escs)
    maior_nivel = inferir_maior_nivel_escolaridade(escs)
    maior_nivel_rotulo = rotulo_maior_nivel_escolaridade(maior_nivel)
    tem_cert_rel = _certificado_relevante(candidato, contexto)
    tem_idioma_est = any(not re.search(r"portugu[eê]s", i.get("nome", ""), flags=re.IGNORECASE) for i in (candidato.get("idiomas") or []))
    github_aplicavel = area == "tecnologia"
    portfolio_rec = area in ("tecnologia", "design")
    registro_obrig = area == "saude"
    preferida = modalidade_preferida_ativa(candidato)
    aceitas = modalidades_aceitas_ativas(candidato)
    github_ctx = (contexto or {}).get("github") or {}
    disp = candidato.get("disponibilidadeMudanca")

    disp_msg = (
        "Disponibilidade para mudança informada."
        if disp == "sim"
        else (
            "Disponibilidade para mudança depende da oportunidade."
            if disp == "depende"
            else (
                "Aceita vagas presenciais/híbridas apenas compatíveis com sua cidade."
                if disp == "nao"
                else "Disponibilidade para mudança não informada."
            )
        )
    )
    mod_msg = (
        f"Modalidade preferida: {preferida}."
        if preferida
        else f"Modalidades aceitas: {', '.join(aceitas) if aceitas else 'não informadas'}."
    )

    return [
        {
            "id": "escolaridade",
            "titulo": "Escolaridade",
            "importancia": "recomendado" if tem_formacao else "opcional",
            "status": "atendido" if tem_formacao else "opcional",
            "explicacao": (
                "Não informado; não reduz o score, mas pode limitar a precisão da compatibilidade."
                if maior_nivel == "nao_informado"
                else (
                    "Ensino Superior em andamento; adequado para vagas de estágio."
                    if (maior_nivel == "superior_em_andamento" and objetivo_estagio)
                    else f"{maior_nivel_rotulo}; compatível como informação factual do perfil, sem nota parcial de escolaridade."
                )
            ),
        },
        {
            "id": "certificados",
            "titulo": "Certificados",
            "importancia": "opcional",
            "status": "atendido" if tem_cert_rel else "opcional",
            "explicacao": (
                "Certificado relevante aparece como diferencial de aprendizado, sem substituir experiência ou projeto."
                if tem_cert_rel
                else "Certificados podem fortalecer seu perfil, mas não são obrigatórios para uma boa avaliação."
            ),
        },
        {
            "id": "idiomas",
            "titulo": "Idiomas",
            "importancia": "recomendado" if area in ("tecnologia", "gestao") else "opcional",
            "status": "atendido" if tem_idioma_est else "opcional",
            "explicacao": (
                "Idioma informado pode ampliar oportunidades quando a vaga exigir ou valorizar esse requisito."
                if tem_idioma_est
                else "Ausência de segundo idioma não reduz o score global automaticamente; vagas específicas ainda podem exigir idioma."
            ),
        },
        {
            "id": "curriculo",
            "titulo": "Currículo",
            "importancia": "recomendado",
            "status": "atendido" if candidato.get("curriculo") else "opcional",
            "explicacao": (
                "Currículo anexado melhora a confiança e permite cruzar dados com o formulário."
                if candidato.get("curriculo")
                else "O formulário contém dados estruturados suficientes; anexar currículo melhora a análise, mas não zera a dimensão."
            ),
        },
        {
            "id": "linkedin",
            "titulo": "LinkedIn",
            "importancia": "recomendado" if area in ("tecnologia", "gestao") else "opcional",
            "status": "atendido" if _tem_linkedin(candidato) else "opcional",
            "explicacao": (
                "LinkedIn cadastrado como apoio de apresentação profissional."
                if _tem_linkedin(candidato)
                else "Pode ajudar na visibilidade, mas não é tratado como requisito universal."
            ),
        },
        {
            "id": "github",
            "titulo": "GitHub",
            "importancia": "recomendado" if github_aplicavel else "nao_aplicavel",
            "status": (
                ("atendido" if (_tem_github(candidato) or github_ctx.get("encontrado")) else "opcional")
                if github_aplicavel
                else "nao_aplicavel"
            ),
            "explicacao": (
                "GitHub é recomendado para tecnologia quando há projetos técnicos revisáveis."
                if github_aplicavel
                else "Esta evidência não é esperada para sua área e não gera ponto negativo."
            ),
        },
        {
            "id": "portfolio",
            "titulo": "Portfólio",
            "importancia": "recomendado" if portfolio_rec else "opcional",
            "status": "atendido" if _tem_portfolio(candidato) else "opcional",
            "explicacao": (
                "Portfólio reconhecido como evidência pública adequada ao perfil."
                if _tem_portfolio(candidato)
                else (
                    f"Recomendado para comprovar entregas: {_obter_plataformas_evidencia(candidato)}."
                    if portfolio_rec
                    else "Opcional para esta área, mas pode reforçar cases ou resultados."
                )
            ),
        },
        {
            "id": "registro_profissional",
            "titulo": "Registro profissional/licença",
            "importancia": "obrigatorio" if registro_obrig else "nao_aplicavel",
            "status": "pendente" if registro_obrig else "nao_aplicavel",
            "explicacao": (
                "Pode ser obrigatório em determinadas vagas de saúde; a exigência continua sendo avaliada na compatibilidade da vaga."
                if registro_obrig
                else "Não aplicável como requisito geral para o objetivo informado."
            ),
        },
        {
            "id": "formacao_complementar",
            "titulo": "Formação complementar",
            "importancia": "opcional",
            "status": "atendido" if candidato.get("certificados") else "opcional",
            "explicacao": "Cursos complementares reforçam aprendizado, mas quantidade de certificados não mede empregabilidade por si só.",
        },
        {
            "id": "projetos_evidencias",
            "titulo": "Projetos/evidências",
            "importancia": "recomendado",
            "status": "atendido" if _tem_evidencia_publica_adequada(candidato, github_ctx) else "opcional",
            "explicacao": (
                "Há evidência prática compatível com a área."
                if _tem_evidencia_publica_adequada(candidato, github_ctx)
                else f"Adicionar evidências ajuda recrutadores a avaliar entregas reais: {_obter_plataformas_evidencia(candidato)}."
            ),
        },
        {
            "id": "modalidade_localizacao",
            "titulo": "Modalidade/localização",
            "importancia": "recomendado",
            "status": "atendido",
            "explicacao": f"{mod_msg} {disp_msg}",
        },
    ]


def gerar_analise(candidato: dict[str, Any], contexto: dict[str, Any] | None = None) -> dict[str, Any]:
    pontuacao = _calcular_pontuacao(candidato, contexto)
    det = pontuacao["detalhes"]
    total = pontuacao["total"]

    # Pontos fortes
    fortes: list[str] = []
    if det["competenciasRelevantes"]["pontos"] >= 18:
        fortes.append("Competências declaradas têm boa relação com o objetivo profissional.")
    if det["experienciaEvidencias"]["pontos"] >= 14:
        fortes.append("Experiências ou evidências práticas sustentam a candidatura sem depender apenas de tempo de carreira.")
    elif _candidato_inicio_carreira(candidato) and det["experienciaEvidencias"]["pontos"] >= 10:
        fortes.append("Perfil de início de carreira avaliado com peso justo para formação, projetos e evidências práticas.")
    if det["projetosEntregas"]["pontos"] >= 10:
        fortes.append(f"Há entregas demonstráveis adequadas à área ({_obter_plataformas_evidencia(candidato)}).")
    github = (contexto or {}).get("github") or {}
    if _area_evidencia(candidato) == "tecnologia" and github.get("encontrado") and (github.get("totalRepositoriosPublicos") or 0) > 0:
        fortes.append(f"GitHub com {github['totalRepositoriosPublicos']} repositório(s) público(s) reforça evidências técnicas.")
    if _certificado_relevante(candidato, contexto):
        fortes.append("Certificado relevante aparece como diferencial, sem substituir experiência ou projetos.")
    if not fortes:
        fortes.append("Perfil em construção, com potencial claro de evolução rápida.")

    # Pontos a melhorar
    melhorar: list[str] = []
    if det["competenciasRelevantes"]["pontos"] < 12:
        melhorar.append("Declarar competências mais específicas e relacionadas ao objetivo profissional.")
    if det["projetosEntregas"]["pontos"] < 8:
        melhorar.append(f"Adicionar evidências públicas adequadas à área ({_obter_plataformas_evidencia(candidato)}).")
    if det["experienciaEvidencias"]["pontos"] < 10 and not _candidato_inicio_carreira(candidato):
        melhorar.append("Descrever melhor responsabilidades, entregas e resultados das experiências.")
    if not candidato.get("curriculo"):
        melhorar.append("Anexar currículo pode aumentar a confiança da análise, mas não é obrigatório para boa pontuação.")
    if not melhorar:
        melhorar.append("Perfil sólido: foco agora deve ser aprofundar especialização e evidências de resultado.")

    # Sugestões para o currículo
    sugestoes_curr: list[str] = []
    if not candidato.get("curriculo"):
        sugestoes_curr.append("Anexe um currículo em PDF quando quiser aumentar a confiança da análise.")
    if 0 < det["experienciaEvidencias"]["pontos"] < 14:
        sugestoes_curr.append("Descreva resultados quantificáveis nas experiências, como redução de tempo, volume atendido ou entregas concluídas.")
    if det["competenciasRelevantes"]["pontos"] < 12:
        sugestoes_curr.append("Liste competências específicas usadas no dia a dia e conecte-as a experiências ou projetos.")
    if det["projetosEntregas"]["pontos"] < 8:
        sugestoes_curr.append(f"Inclua {_obter_plataformas_evidencia(candidato)} para reforçar evidências práticas.")
    sugestoes_curr.append("Mantenha o currículo em uma página, com hierarquia visual clara.")

    # Resumo profissional
    nivel = rotulo_nivel_atual(candidato)
    area_nome = (candidato.get("areaInteresse") or {}).get("nome") or NomeArea.OUTRO.value
    obj = candidato.get("objetivoProfissional") or {}
    opcoes = obj.get("opcoes") or []
    opcao = opcoes[0] if obj.get("modo") == "definido" and opcoes else None
    faixa = "muito competitivo" if total >= 80 else ("competitivo" if total >= 60 else ("em desenvolvimento" if total >= 40 else "inicial"))
    if obj.get("modo") == "exploracao":
        resumo = (
            f"Perfil de nível {nivel} em fase de exploração profissional, com base inicial em {area_nome}. "
            "A análise usa dados declarados para sugerir caminhos possíveis, sem definir uma carreira única como certa."
        )
    else:
        alvo = (opcao.get("cargoOuArea") if opcao else None) or area_nome
        resumo = (
            f"Perfil de nível {nivel} voltado para {alvo}, atualmente em estágio {faixa} de empregabilidade. "
            "A avaliação separa preparo profissional real de itens opcionais do checklist."
        )

    # Plano de ação
    hoje = datetime.now(timezone.utc).date()

    def _daqui(dias: int) -> str:
        return (hoje + timedelta(days=dias)).isoformat()

    faltantes = _identificar_competencias_faltantes(candidato, contexto)
    tarefas: list[dict[str, Any]] = []
    if obj.get("modo") == "exploracao":
        tarefas.append(
            {
                "idPlano": gerar_id("plano"),
                "titulo": "Testar caminhos profissionais por 30 dias",
                "descricao": "Pesquise rotinas de 3 áreas sugeridas, converse com profissionais e compare vagas de entrada antes de escolher um objetivo principal.",
                "prioridade": "Alta",
                "prazo": _daqui(7),
            }
        )
    elif opcao and str(opcao.get("cargoOuArea") or "").strip():
        cargo_txt = opcao["cargoOuArea"]
        tarefas.append(
            {
                "idPlano": gerar_id("plano"),
                "titulo": f"Preparar candidatura para {cargo_txt}",
                "descricao": f"Adapte seu currículo e busque vagas alinhadas ao objetivo {cargo_txt}, usando as competências já cadastradas como base.",
                "prioridade": "Alta",
                "prazo": _daqui(7),
            }
        )

    if det["competenciasRelevantes"]["pontos"] < 12:
        tarefas.append(
            {
                "idPlano": gerar_id("plano"),
                "titulo": f"Estudar {faltantes[0] if faltantes else 'competências centrais da área'}",
                "descricao": f"Aprofunde-se em {' e '.join(faltantes[:2]) if faltantes else 'competências centrais da área'} para se destacar nas vagas monitoradas.",
                "prioridade": "Alta",
                "prazo": _daqui(30),
            }
        )
    if det["projetosEntregas"]["pontos"] < 8:
        tarefas.append(
            {
                "idPlano": gerar_id("plano"),
                "titulo": "Adicionar evidências públicas da área",
                "descricao": f"Inclua {_obter_plataformas_evidencia(candidato)} para comprovar projetos, trabalhos ou estudos aplicados.",
                "prioridade": "Média",
                "prazo": _daqui(21),
            }
        )
    if det["curriculoApresentacao"]["pontos"] < 8:
        tarefas.append(
            {
                "idPlano": gerar_id("plano"),
                "titulo": "Organizar apresentação profissional",
                "descricao": "Complete dados estruturados, revise links e anexe currículo se quiser aumentar a confiança da análise.",
                "prioridade": "Média",
                "prazo": _daqui(14),
            }
        )
    tarefas.append(
        {
            "idPlano": gerar_id("plano"),
            "titulo": "Aprofundar conhecimentos na área de interesse",
            "descricao": "Escolha um curso, projeto ou entrega prática reconhecida na área e conclua nas próximas semanas.",
            "prioridade": "Baixa",
            "prazo": _daqui(45),
        }
    )

    return {
        "idAnalise": gerar_id("analise"),
        "versaoScore": "v2",
        "scoreEmpregabilidade": total,
        "pontuacaoDetalhes": det,
        "checklistPerfil": _gerar_checklist_perfil(candidato, contexto),
        "resumoProfissional": resumo,
        "pontosFortes": fortes,
        "pontosMelhorar": melhorar,
        "competenciasFaltantes": faltantes,
        "sugestoesCurriculo": sugestoes_curr,
        "dataAnalise": now_iso(),
        "planoAcao": tarefas,
    }


# ---------------------------------------------------------------------------
# Area Benchmark (benchmarkService.ts)
# ---------------------------------------------------------------------------
def calcular_benchmark(analise: dict[str, Any], area: str) -> dict[str, Any]:
    referencia = BENCHMARK_POR_AREA.get(area) or BENCHMARK_POR_AREA[NomeArea.OUTRO.value]
    media_area = sum(referencia[c["chave"]] for c in CATEGORIAS_PONTUACAO)
    score = analise.get("scoreEmpregabilidade", 0)
    percentil = max(8, min(94, js_round(50 + (score - media_area) * 1.35)))
    detalhes = analise.get("pontuacaoDetalhes") or {}

    comparacoes = [
        {
            **cat,
            "diferenca": ((detalhes.get(cat["chave"]) or {}).get("pontos", 0)) - referencia[cat["chave"]],
        }
        for cat in CATEGORIAS_PONTUACAO
    ]
    comparacoes.sort(key=lambda item: item["diferenca"], reverse=True)

    return {
        "referencia": referencia,
        "mediaArea": media_area,
        "percentil": percentil,
        "categoriaMaisForte": comparacoes[0],
        "observacao": "Referência heurística local: não representa estatística externa de mercado.",
    }


# ---------------------------------------------------------------------------
# What-If Score Simulator (ScoreSimulator.tsx)
# ---------------------------------------------------------------------------
def simular_score(
    candidato: dict[str, Any],
    *,
    react: bool = False,
    evidencia: bool = False,
    curriculo: bool = True,
    competencia_extra: str = "",
    competencias_extras: list[str] | None = None,
    score_atual: int | None = None,
    contexto: dict[str, Any] | None = None,
) -> dict[str, Any]:
    base_score = score_atual if score_atual is not None else calcular_score(candidato, contexto)
    simulado = copy.deepcopy(candidato)
    competencias = list(simulado.get("competencias") or [])

    def _adicionar_comp(nome: str) -> None:
        limpo = (nome or "").strip()
        if not limpo:
            return
        if any(c.get("nome", "").lower() == limpo.lower() for c in competencias):
            return
        competencias.append(
            {
                "idCompetencia": gerar_id("sim-comp"),
                "nome": limpo,
                "tipo": TipoCompetencia.TECNICA.value,
            }
        )

    if react:
        _adicionar_comp("React")
    if competencia_extra:
        _adicionar_comp(competencia_extra)
    for extra in competencias_extras or []:
        _adicionar_comp(extra)
    simulado["competencias"] = competencias

    links = list(simulado.get("links") or [])
    if evidencia and not any(
        re.search(r"github|portfolio|portf|behance|dribbble", f"{l.get('tipo', '')} {l.get('url', '')}", flags=re.IGNORECASE)
        for l in links
    ):
        links.append(
            {
                "idLink": gerar_id("sim-link"),
                "tipo": TipoLink.PORTFOLIO.value,
                "url": "https://portfolio.example.com",
            }
        )
    simulado["links"] = links

    if curriculo:
        if not simulado.get("curriculo"):
            simulado["curriculo"] = {
                "idCurriculo": gerar_id("sim-curr"),
                "nomeArquivo": "Curriculo_simulado.pdf",
                "formato": FormatoCurriculo.PDF.value,
                "dataUpload": now_iso(),
            }
    else:
        simulado.pop("curriculo", None)

    pontuacao_sim = _calcular_pontuacao(simulado, contexto)
    score_sim = pontuacao_sim["total"]
    return {
        "scoreAtual": base_score,
        "scoreSimulado": score_sim,
        "delta": score_sim - base_score,
        "pontuacaoDetalhes": pontuacao_sim["detalhes"],
    }


# ---------------------------------------------------------------------------
# Career Exploration Suggestions (sugestaoCarreiraService.ts)
# ---------------------------------------------------------------------------
def _textos_do_candidato(candidato: dict[str, Any]) -> list[str]:
    area = candidato.get("areaInteresse") or {}
    obj = candidato.get("objetivoProfissional") or {}
    prefs = obj.get("preferenciasExploracao") or {}
    itens = [
        area.get("nome", ""),
        area.get("nomePersonalizado") or "",
        *(prefs.get("interesses") or []),
        *[c.get("nome", "") for c in (candidato.get("competencias") or [])],
        *[val for e in (candidato.get("experiencias") or []) for val in (e.get("cargo", ""), e.get("descricao", ""))],
        *[e.get("curso", "") for e in (candidato.get("escolaridades") or [])],
        *[c.get("titulo", "") for c in (candidato.get("certificados") or [])],
        *[i.get("nome", "") for i in (candidato.get("idiomas") or [])],
        *[f"{l.get('tipo', '')} {l.get('url', '')}" for l in (candidato.get("links") or [])],
    ]
    return [t for t in itens if t]


def gerar_sugestoes_carreira(candidato: dict[str, Any]) -> list[dict[str, Any]]:
    tecnicas = [
        c.get("nome", "")
        for c in (candidato.get("competencias") or [])
        if c.get("tipo") == TipoCompetencia.TECNICA.value
    ]
    comportamentais = [
        c.get("nome", "")
        for c in (candidato.get("competencias") or [])
        if c.get("tipo") == TipoCompetencia.COMPORTAMENTAL.value
    ]
    textos = _textos_do_candidato(candidato)
    prefs_count = len(textos)
    texto_unificado = normalizar_texto(" ".join(textos))

    sugestoes: list[dict[str, Any]] = []
    for caminho in _CAMINHOS_EXPLORACAO:
        sinais = caminho["sinais"]
        evidencias = [
            f"Há evidência declarada relacionada a {s}."
            for s in sinais
            if normalizar_texto(s) in texto_unificado
        ]
        if not evidencias:
            continue
        afinidade = min(95, js_round((len(evidencias) / max(len(sinais), 1)) * 100))
        conf_base = 0.65 if prefs_count >= 8 else (0.5 if prefs_count >= 4 else 0.35)
        confianca = min(0.8, conf_base + len(evidencias) * 0.03)
        sinais_texto = normalizar_texto(" ".join(sinais))
        sugestoes.append(
            {
                "id": caminho["id"],
                "area": caminho["area"],
                "cargosEntrada": list(caminho["cargosEntrada"]),
                "afinidadeEstimada": afinidade,
                "confianca": round(confianca, 2),
                "evidencias": evidencias,
                "competenciasAtuaisRelacionadas": [
                    c for c in tecnicas if any(normalizar_texto(s) in normalizar_texto(c) for s in sinais)
                ],
                "competenciasTransferiveis": [
                    c for c in comportamentais if normalizar_texto(c) in sinais_texto
                ],
                "lacunas": list(caminho["lacunas"]),
                "pontosFavoraveis": evidencias[:3],
                "pontosAtencao": ["A sugestão indica afinidade inicial, mas não substitui teste prático da rotina."],
                "acaoPraticaInicial": caminho["acaoPraticaInicial"],
                "mensagemCautelosa": "Esta área pode combinar com seu perfil atual, com base nos dados declarados.",
            }
        )

    sugestoes.sort(key=lambda s: (s["afinidadeEstimada"], s["confianca"]), reverse=True)
    return sugestoes[:5]


def sugestao_para_objetivo(candidato: dict[str, Any], sugestao: dict[str, Any]) -> dict[str, Any]:
    atualizado = copy.deepcopy(candidato)
    cargos = sugestao.get("cargosEntrada") or []
    cargo_ou_area = cargos[0] if cargos else sugestao.get("area", "")
    modalidades = [Modalidade.REMOTO.value, Modalidade.HIBRIDO.value, Modalidade.PRESENCIAL.value]
    opcao = {
        "id": f"sugestao-{sugestao['id']}",
        "cargoOuArea": cargo_ou_area,
        "nivelAlvo": "Auxiliar",
        "tiposContratoAceitos": ["Indiferente"],
        "modalidadesAceitas": modalidades,
    }
    prefs = (atualizado.get("objetivoProfissional") or {}).get("preferenciasExploracao") or {"interesses": []}
    atualizado["modalidadesPreferidas"] = modalidades
    atualizado["objetivoProfissional"] = {
        "modo": "definido",
        "opcoes": [opcao],
        "preferenciasExploracao": prefs,
    }
    return atualizado
