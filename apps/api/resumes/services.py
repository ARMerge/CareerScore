"""Domain services for ATS analysis, optimized ATS resume generation, comparison, and validation.

Mirrors atsAnalyzer.ts, curriculoGenerator.ts, curriculoComparadorService.ts,
and curriculoValidacaoService.ts.
"""

from __future__ import annotations

import re
from typing import Any

from candidates.services import rotulo_nivel_atual, sanitizar_links, validar_url
from core.enums import NomeArea, StatusCurso, TipoCompetencia
from core.utils import calcular_duracao_meses, formatar_data, js_round, normalizar_texto, now_iso
from references.services import competencias_referencia_da_area

_JUSTIFICATIVA_SEM_TEXTO_GENERICA = (
    "Sem o texto do currículo, esta categoria foi estimada apenas com os dados do formulário — a nota é menos precisa."
)


# ---------------------------------------------------------------------------
# ATS Compatibility Analyzer (atsAnalyzer.ts)
# ---------------------------------------------------------------------------
def _descrever_motivo(motivo: str | None) -> str:
    mapa = {
        "sem_arquivo": "Nenhum currículo foi anexado.",
        "formato_nao_suportado": "O formato do arquivo anexado não é suportado para leitura de texto nesta versão.",
        "documento_sem_texto": (
            "Não conseguimos extrair texto do arquivo enviado — ele pode ser um PDF escaneado "
            "(imagem, sem OCR) ou o conteúdo está vazio."
        ),
        "falha_na_leitura": "Houve uma falha ao tentar ler o arquivo — ele pode estar corrompido ou protegido.",
    }
    return mapa.get(motivo or "", "Não foi possível ler o conteúdo do currículo.")


def _recomendacoes_por_motivo(motivo: str | None) -> list[str]:
    mapa = {
        "sem_arquivo": ["Anexe seu currículo em PDF ou DOCX para permitir a leitura do conteúdo."],
        "formato_nao_suportado": ["Envie o currículo em PDF ou DOCX."],
        "documento_sem_texto": [
            "Se o PDF foi gerado a partir de uma digitalização/foto, exporte uma versão com texto selecionável (ex: a partir do Word ou Google Docs)."
        ],
        "falha_na_leitura": ["Tente reexportar o arquivo e enviar novamente — ele pode estar corrompido."],
    }
    return mapa.get(motivo or "", [])


def _termo_no_texto(texto_norm: str, termo: str) -> bool:
    norm = normalizar_texto(termo)
    return bool(norm) and norm in texto_norm


def _analisar_estrutura(texto: str | None, motivo: str | None) -> dict[str, Any]:
    base = {"chave": "estrutura", "nome": "Estrutura"}
    if not texto:
        nota = 2 if motivo == "documento_sem_texto" else (0 if motivo == "sem_arquivo" else 4)
        return {
            **base,
            "nota": nota,
            "justificativa": _descrever_motivo(motivo),
            "recomendacoes": _recomendacoes_por_motivo(motivo),
        }

    texto_norm = normalizar_texto(texto)
    secoes = {
        "contato": ["email", "@", "telefone", "contato"],
        "objetivo": ["objetivo", "resumo", "sobre mim", "perfil profissional"],
        "experiencia": ["experiencia", "experiencia profissional", "historico profissional"],
        "formacao": ["formacao", "educacao", "escolaridade", "graduacao"],
        "habilidades": ["habilidades", "competencias", "skills", "tecnologias"],
    }
    encontradas = [
        chave for chave, termos in secoes.items() if any(_termo_no_texto(texto_norm, t) for t in termos)
    ]
    faltantes = [chave for chave in secoes if chave not in encontradas]
    nota = js_round((len(encontradas) / len(secoes)) * 10)
    return {
        **base,
        "nota": nota,
        "justificativa": (
            "Currículo contém as seções básicas esperadas (contato, objetivo, experiência, formação e habilidades)."
            if not faltantes
            else f"Não foi possível identificar claramente: {', '.join(faltantes)}."
        ),
        "recomendacoes": [f'Inclua uma seção clara de "{s}" no currículo.' for s in faltantes],
    }


def _analisar_organizacao(texto: str | None) -> dict[str, Any]:
    base = {"chave": "organizacao", "nome": "Organização"}
    if not texto:
        return {**base, "nota": 5, "justificativa": _JUSTIFICATIVA_SEM_TEXTO_GENERICA, "recomendacoes": []}

    palavras = [p for p in texto.strip().split() if p]
    total_palavras = len(palavras)
    tem_marcadores = bool(re.search(r"[•●▪‣]|(^|\n)\s*-\s", texto))
    sem_espacos = re.sub(r"\s+", "", texto)
    comp_medio = (len(sem_espacos) / total_palavras) if total_palavras > 0 else 0

    pontos = 0
    recomendacoes: list[str] = []
    if 150 <= total_palavras <= 900:
        pontos += 4
    elif total_palavras < 150:
        pontos += 1
        recomendacoes.append("Currículo muito curto — detalhe mais suas experiências e competências.")
    else:
        pontos += 2
        recomendacoes.append("Currículo extenso — para o início de carreira, tente manter em 1 página.")

    if tem_marcadores:
        pontos += 3
    else:
        recomendacoes.append("Use marcadores (bullet points) para listar atividades e competências.")

    if 3 <= comp_medio <= 9:
        pontos += 3
    else:
        pontos += 1
        recomendacoes.append(
            "O texto extraído ficou com palavras muito fragmentadas — verifique se o PDF não usa layout em colunas ou tabelas, o que atrapalha a leitura por sistemas de ATS reais."
        )

    return {
        **base,
        "nota": min(10, pontos),
        "justificativa": f"Currículo com aproximadamente {total_palavras} palavras{', com uso de marcadores' if tem_marcadores else ', sem marcadores identificados'}.",
        "recomendacoes": recomendacoes,
    }


def _analisar_palavras_chave(candidato: dict[str, Any], texto: str | None) -> dict[str, Any]:
    base = {"chave": "palavras-chave", "nome": "Palavras-chave"}
    area_nome = (candidato.get("areaInteresse") or {}).get("nome") or ""
    referencia = competencias_referencia_da_area(area_nome)
    if not texto or not referencia:
        return {**base, "nota": 5, "justificativa": _JUSTIFICATIVA_SEM_TEXTO_GENERICA, "recomendacoes": []}

    texto_norm = normalizar_texto(texto)
    encontradas = [t for t in referencia if _termo_no_texto(texto_norm, t)]
    faltantes = [t for t in referencia if t not in encontradas]
    nota = js_round((len(encontradas) / len(referencia)) * 10)
    return {
        **base,
        "nota": nota,
        "justificativa": f"{len(encontradas)} de {len(referencia)} palavras-chave comuns para {area_nome} aparecem no texto do currículo.",
        "recomendacoes": [
            f'Considere mencionar "{t}" no currículo, se você tiver essa competência.' for t in faltantes[:3]
        ],
    }


def _analisar_tecnologias(candidato: dict[str, Any], texto: str | None) -> dict[str, Any]:
    base = {"chave": "tecnologias", "nome": "Tecnologias"}
    tecnicas = [
        c for c in (candidato.get("competencias") or []) if c.get("tipo") == TipoCompetencia.TECNICA.value
    ]
    if not tecnicas:
        return {
            **base,
            "nota": 5,
            "justificativa": "Nenhuma competência técnica foi cadastrada no formulário para comparar.",
            "recomendacoes": ["Cadastre suas competências técnicas na etapa de Competências."],
        }
    if not texto:
        return {**base, "nota": 4, "justificativa": _JUSTIFICATIVA_SEM_TEXTO_GENERICA, "recomendacoes": []}

    texto_norm = normalizar_texto(texto)
    presentes = [c for c in tecnicas if _termo_no_texto(texto_norm, c.get("nome", ""))]
    ausentes = [c for c in tecnicas if c not in presentes]
    nota = js_round((len(presentes) / len(tecnicas)) * 10)
    return {
        **base,
        "nota": nota,
        "justificativa": f"{len(presentes)} de {len(tecnicas)} tecnologias cadastradas no formulário aparecem no texto do currículo.",
        "recomendacoes": [
            f'"{c.get("nome", "")}" está no seu perfil, mas não aparece no currículo — considere incluir.'
            for c in ausentes[:3]
        ],
    }


def _analisar_projetos(candidato: dict[str, Any], texto: str | None) -> dict[str, Any]:
    base = {"chave": "projetos", "nome": "Projetos"}
    termos_projeto = ["projeto", "desenvolvi", "implementei", "criei", "github.com", "repositorio", "portfolio"]
    tem_link = any(
        str(l.get("url") or "").strip()
        and re.search(r"github|portf|behance|dribbble", f"{l.get('tipo', '')}{l.get('url', '')}", flags=re.IGNORECASE)
        for l in (candidato.get("links") or [])
    )
    if not texto:
        return {
            **base,
            "nota": 5 if tem_link else 3,
            "justificativa": (
                "Sem texto do currículo, mas há um link de evidência de projetos cadastrado (GitHub/portfólio)."
                if tem_link
                else "Sem conteúdo de texto e sem link de projetos cadastrado."
            ),
            "recomendacoes": [] if tem_link else ["Adicione um link de GitHub ou portfólio na etapa de Links."],
        }

    texto_norm = normalizar_texto(texto)
    ocorrencias = sum(1 for termo in termos_projeto if _termo_no_texto(texto_norm, termo))
    nota = min(10, ocorrencias * 2 + (3 if tem_link else 0))
    return {
        **base,
        "nota": nota,
        "justificativa": (
            f"O currículo menciona projetos ou trabalhos práticos ({ocorrencias} indício(s) encontrados)."
            if ocorrencias > 0
            else "Não foram encontradas menções claras a projetos práticos no texto."
        ),
        "recomendacoes": (
            ["Descreva ao menos um projeto real com o problema resolvido e as tecnologias usadas."]
            if ocorrencias == 0
            else []
        ),
    }


def _analisar_formacao(candidato: dict[str, Any], texto: str | None) -> dict[str, Any]:
    base = {"chave": "formacao", "nome": "Formação"}
    escolaridades = candidato.get("escolaridades") or []
    if not escolaridades:
        return {
            **base,
            "nota": 5,
            "justificativa": "Nenhuma formação cadastrada no formulário para comparar.",
            "recomendacoes": [],
        }
    if not texto:
        return {**base, "nota": 4, "justificativa": _JUSTIFICATIVA_SEM_TEXTO_GENERICA, "recomendacoes": []}

    texto_norm = normalizar_texto(texto)
    presentes = [
        e
        for e in escolaridades
        if _termo_no_texto(texto_norm, e.get("instituicao", "")) or _termo_no_texto(texto_norm, e.get("curso", ""))
    ]
    nota = js_round((len(presentes) / len(escolaridades)) * 10)
    return {
        **base,
        "nota": nota,
        "justificativa": f"{len(presentes)} de {len(escolaridades)} formação(ões) cadastradas aparecem no currículo.",
        "recomendacoes": (
            ["Confirme se todas as formações relevantes estão descritas no currículo."] if nota < 10 else []
        ),
    }


def _analisar_idiomas(candidato: dict[str, Any], texto: str | None) -> dict[str, Any]:
    base = {"chave": "idiomas", "nome": "Idiomas"}
    idiomas = candidato.get("idiomas") or []
    if not idiomas:
        return {
            **base,
            "nota": 5,
            "justificativa": "Nenhum idioma adicional cadastrado no formulário.",
            "recomendacoes": [],
        }
    if not texto:
        return {**base, "nota": 4, "justificativa": _JUSTIFICATIVA_SEM_TEXTO_GENERICA, "recomendacoes": []}

    texto_norm = normalizar_texto(texto)
    presentes = [i for i in idiomas if _termo_no_texto(texto_norm, i.get("nome", ""))]
    nota = js_round((len(presentes) / len(idiomas)) * 10)
    return {
        **base,
        "nota": nota,
        "justificativa": f"{len(presentes)} de {len(idiomas)} idioma(s) cadastrados aparecem no currículo.",
        "recomendacoes": (
            ["Inclua uma seção de idiomas no currículo, com o nível de cada um."] if nota < 10 else []
        ),
    }


def _analisar_links(candidato: dict[str, Any], texto: str | None) -> dict[str, Any]:
    base = {"chave": "links", "nome": "Links"}
    if not texto:
        return {**base, "nota": 3, "justificativa": _JUSTIFICATIVA_SEM_TEXTO_GENERICA, "recomendacoes": []}

    tem_url = bool(re.search(r"https?://[^\s]+", texto, flags=re.IGNORECASE))
    tem_email = bool(re.search(r"[^\s@]+@[^\s@]+\.[^\s@]+", texto, flags=re.IGNORECASE))
    links_cadastrados = sum(1 for l in (candidato.get("links") or []) if str(l.get("url") or "").strip())

    pontos = (5 if tem_url else 0) + (5 if tem_email else 0)
    recomendacoes: list[str] = []
    if not tem_email:
        recomendacoes.append("Inclua seu e-mail diretamente no currículo, não apenas no formulário.")
    if not tem_url and links_cadastrados > 0:
        recomendacoes.append("Inclua seus links (LinkedIn/GitHub/portfólio) diretamente no texto do currículo.")
    return {
        **base,
        "nota": pontos,
        "justificativa": (
            "Currículo traz e-mail e ao menos um link diretamente no texto."
            if (tem_url and tem_email)
            else "Currículo não traz claramente e-mail e/ou link de contato no texto."
        ),
        "recomendacoes": recomendacoes,
    }


def _analisar_legibilidade(texto: str | None) -> dict[str, Any]:
    base = {"chave": "legibilidade", "nome": "Legibilidade"}
    if not texto:
        return {**base, "nota": 5, "justificativa": _JUSTIFICATIVA_SEM_TEXTO_GENERICA, "recomendacoes": []}

    total_chars = len(texto)
    alfabeticos = len(re.findall(r"[a-zA-ZÀ-ÿ]", texto))
    proporcao = (alfabeticos / total_chars) if total_chars > 0 else 0
    total_palavras = len([p for p in texto.strip().split() if p])

    recomendacoes: list[str] = []
    nota = 10
    if proporcao < 0.6:
        nota -= 5
        recomendacoes.append(
            "O texto extraído tem muitos símbolos/números soltos — layouts com tabelas ou colunas costumam causar isso e prejudicam a leitura por sistemas de ATS."
        )
    if total_palavras < 80:
        nota -= 3
        recomendacoes.append(
            "Pouco texto foi extraído — verifique se o PDF não é uma imagem escaneada (texto não selecionável)."
        )

    return {
        **base,
        "nota": max(0, nota),
        "justificativa": (
            "O texto extraído do currículo está bem formado, sem sinais de corrupção no layout."
            if proporcao >= 0.6
            else "O texto extraído apresenta sinais de que o layout do PDF pode atrapalhar a leitura automática."
        ),
        "recomendacoes": recomendacoes,
    }


def _analisar_clareza(candidato: dict[str, Any], texto: str | None) -> dict[str, Any]:
    base = {"chave": "clareza", "nome": "Clareza"}
    if not texto:
        return {**base, "nota": 5, "justificativa": _JUSTIFICATIVA_SEM_TEXTO_GENERICA, "recomendacoes": []}

    inicio = normalizar_texto(texto[:300])
    area_nome = (candidato.get("areaInteresse") or {}).get("nome") or ""
    termos_resumo = ["objetivo", "resumo", "sobre mim", "perfil", normalizar_texto(area_nome)]
    tem_resumo = any(t and t in inicio for t in termos_resumo)

    texto_norm = normalizar_texto(texto)
    total_palavras = len([p for p in texto.strip().split() if p]) or 1
    pronomes = len(re.findall(r"\b(eu|meu|minha|meus|minhas)\b", texto_norm))
    densidade = pronomes / total_palavras

    recomendacoes: list[str] = []
    nota = 5
    if tem_resumo:
        nota += 3
    else:
        recomendacoes.append("Adicione um resumo profissional de 2-3 linhas logo no início do currículo.")
    if densidade < 0.01:
        nota += 2
    else:
        nota -= 2
        recomendacoes.append(
            'Evite escrever em primeira pessoa ("eu fiz", "meu projeto") — prefira frases diretas com verbos de ação.'
        )

    return {
        **base,
        "nota": max(0, min(10, nota)),
        "justificativa": (
            "O currículo apresenta um resumo/objetivo logo no início."
            if tem_resumo
            else "Não foi identificado um resumo profissional claro no início do currículo."
        ),
        "recomendacoes": recomendacoes,
    }


def _gerar_resumo_ats(nota_geral: int, texto: str | None, motivo: str | None) -> str:
    if not texto:
        return (
            f"{_descrever_motivo(motivo)} A nota abaixo é uma estimativa baseada apenas nos dados do formulário — "
            "menos precisa do que uma análise com o conteúdo real do currículo."
        )
    if nota_geral >= 80:
        return "Currículo bem estruturado e com boa compatibilidade com leitura automática (ATS)."
    if nota_geral >= 60:
        return "Currículo com boa base, mas com pontos específicos para ajustar antes de aplicar em vagas."
    if nota_geral >= 40:
        return "Currículo com lacunas importantes de estrutura ou conteúdo para sistemas de ATS."
    return "Currículo precisa de ajustes significativos para ter boa leitura por sistemas de ATS."


def analisar_ats(
    candidato: dict[str, Any],
    texto_curriculo: str | None = None,
    motivo_texto_indisponivel: str | None = None,
) -> dict[str, Any]:
    texto = texto_curriculo if texto_curriculo else None
    motivo = motivo_texto_indisponivel if texto is None else None
    if texto is None and motivo is None and not candidato.get("curriculo"):
        motivo = "sem_arquivo"

    categorias = [
        _analisar_estrutura(texto, motivo),
        _analisar_organizacao(texto),
        _analisar_palavras_chave(candidato, texto),
        _analisar_tecnologias(candidato, texto),
        _analisar_projetos(candidato, texto),
        _analisar_formacao(candidato, texto),
        _analisar_idiomas(candidato, texto),
        _analisar_links(candidato, texto),
        _analisar_legibilidade(texto),
        _analisar_clareza(candidato, texto),
    ]
    nota_geral = js_round((sum(c["nota"] for c in categorias) / len(categorias)) * 10)
    resultado: dict[str, Any] = {
        "notaGeral": nota_geral,
        "categorias": categorias,
        "resumo": _gerar_resumo_ats(nota_geral, texto, motivo),
        "fonte": "heuristico",
        "geradoEm": now_iso(),
        "baseadoEmTexto": texto is not None,
    }
    if texto is None and motivo:
        resultado["motivoTextoIndisponivel"] = motivo
    return resultado


# ---------------------------------------------------------------------------
# Optimized ATS Resume Generator (curriculoGenerator.ts)
# ---------------------------------------------------------------------------
def _listar_com_e(itens: list[str]) -> str:
    if not itens:
        return ""
    if len(itens) == 1:
        return itens[0]
    return f"{', '.join(itens[:-1])} e {itens[-1]}"


def _formatar_duracao(meses: int) -> str:
    anos = meses // 12
    resto = meses % 12
    partes: list[str] = []
    if anos > 0:
        partes.append(f"{anos} {'ano' if anos == 1 else 'anos'}")
    if resto > 0:
        partes.append(f"{resto} {'mês' if resto == 1 else 'meses'}")
    return " e ".join(partes) if partes else "menos de 1 mês"


def _ordenar_por_relevancia(itens: list[str], referencia: list[str]) -> list[str]:
    ref_norm = {r.lower() for r in referencia}
    return sorted(itens, key=lambda item: 0 if item.lower() in ref_norm else 1)


def _dividir_em_pontos(descricao: str) -> list[str]:
    if not descricao:
        return []
    partes = re.split(r"\n+|(?<=[.;])\s+(?=[A-ZÀ-Ú])", descricao)
    return [p.strip() for p in partes if p and p.strip()]


def _obter_nome_area(candidato: dict[str, Any]) -> str:
    area = candidato.get("areaInteresse") or {}
    if area.get("nome") == NomeArea.OUTRO.value:
        return str(area.get("nomePersonalizado") or "").strip() or "sua área de interesse"
    return str(area.get("nome") or "sua área de interesse")


def _montar_resumo_profissional(candidato: dict[str, Any]) -> str:
    area = _obter_nome_area(candidato)
    objetivo = candidato.get("objetivoProfissional") or {}
    area_nome_enum = (candidato.get("areaInteresse") or {}).get("nome") or ""
    referencia = competencias_referencia_da_area(area_nome_enum)
    tecnicas = [
        c.get("nome", "")
        for c in (candidato.get("competencias") or [])
        if c.get("tipo") == TipoCompetencia.TECNICA.value
    ]
    opcoes = objetivo.get("opcoes") or []
    opcao = opcoes[0] if objetivo.get("modo") == "definido" and opcoes else None
    nivel_atual = rotulo_nivel_atual(candidato)
    tecnicas_destaque = _ordenar_por_relevancia(tecnicas, referencia)[:3]

    meses_exp = sum(
        calcular_duracao_meses(
            e.get("dataInicio"),
            None if e.get("empregoAtual") else e.get("dataFim"),
        )
        for e in (candidato.get("experiencias") or [])
    )

    frases: list[str] = []
    if objetivo.get("modo") == "exploracao" or not (opcao and str(opcao.get("cargoOuArea") or "").strip()):
        sufixo = f", com conhecimento em {_listar_com_e(tecnicas_destaque)}." if tecnicas_destaque else "."
        frases.append(f"Profissional nível {nivel_atual.lower()} em fase de exploração profissional na área de {area}{sufixo}")
    else:
        nivel_alvo = opcao.get("nivelAlvo")
        nivel_texto = nivel_alvo if nivel_alvo and nivel_alvo != "Indiferente" else nivel_atual
        cargo_texto = str(opcao.get("cargoOuArea") or "").strip() or area
        sufixo = f", com conhecimento em {_listar_com_e(tecnicas_destaque)}." if tecnicas_destaque else "."
        frases.append(f"Profissional nível {nivel_texto.lower()} com objetivo em {cargo_texto}{sufixo}")

    if meses_exp > 0:
        frases.append(f"Acumula {_formatar_duracao(meses_exp)} de experiência profissional registrada.")

    idioma_destaque = next(
        (
            i
            for i in (candidato.get("idiomas") or [])
            if i.get("nivelProficiencia") in ("Avançado", "Fluente", "Nativo")
        ),
        None,
    )
    if idioma_destaque:
        frases.append(
            f"Nível {str(idioma_destaque['nivelProficiencia']).lower()} em {idioma_destaque['nome']}."
        )
    return " ".join(frases)


def gerar_curriculo_otimizado(
    candidato: dict[str, Any],
    contexto_externo: dict[str, Any] | None = None,
) -> dict[str, Any]:
    area_nome = (candidato.get("areaInteresse") or {}).get("nome") or ""
    referencia = competencias_referencia_da_area(area_nome)
    tecnicas = [
        c.get("nome", "")
        for c in (candidato.get("competencias") or [])
        if c.get("tipo") == TipoCompetencia.TECNICA.value
    ]
    habilidades_tecnicas = _ordenar_por_relevancia(tecnicas, referencia)

    repos = ((contexto_externo or {}).get("github") or {}).get("repositoriosDestaque") or []
    projetos = [
        {
            "nome": r.get("nome", ""),
            "descricao": r.get("descricao", ""),
            "url": r.get("url"),
            "tecnologias": [r["linguagem"]] if r.get("linguagem") else [],
        }
        for r in repos
    ]

    experiencias = [
        {
            "cargo": e.get("cargo", ""),
            "empresa": e.get("empresa", ""),
            "periodo": f"{formatar_data(e.get('dataInicio'))} – {'Atual' if e.get('empregoAtual') else formatar_data(e.get('dataFim'))}",
            "pontos": _dividir_em_pontos(e.get("descricao", "")),
        }
        for e in (candidato.get("experiencias") or [])
    ]

    formacao = [
        {
            "curso": esc.get("curso", ""),
            "instituicao": esc.get("instituicao", ""),
            "nivel": esc.get("nivel", ""),
            "status": esc.get("status", ""),
            "periodo": f"{formatar_data(esc.get('dataInicio'))} – {'Em andamento' if esc.get('status') == StatusCurso.CURSANDO.value else formatar_data(esc.get('dataFim'))}",
        }
        for esc in (candidato.get("escolaridades") or [])
    ]

    comp_cert = (contexto_externo or {}).get("competenciasPorCertificado") or {}
    certificados = []
    for cert in candidato.get("certificados") or []:
        item: dict[str, Any] = {
            "titulo": cert.get("titulo", ""),
            "instituicao": cert.get("instituicao", ""),
            "competenciasDetectadas": list(comp_cert.get(cert.get("idCertificado", ""), [])),
        }
        if cert.get("cargaHoraria"):
            item["cargaHoraria"] = cert["cargaHoraria"]
        certificados.append(item)

    idiomas = [
        {"nome": i.get("nome", ""), "nivel": i.get("nivelProficiencia", "")}
        for i in (candidato.get("idiomas") or [])
    ]
    links = [{"tipo": l["tipo"], "url": l["url"]} for l in sanitizar_links(candidato.get("links") or [])]

    localizacao = ", ".join(
        parte for parte in (str(candidato.get("cidade") or "").strip(), str(candidato.get("estado") or "").strip()) if parte
    )
    return {
        "contato": {
            "nome": candidato.get("nome", ""),
            "email": candidato.get("email", ""),
            "telefone": candidato.get("telefone", ""),
            "localizacao": localizacao,
        },
        "resumoProfissional": _montar_resumo_profissional(candidato),
        "habilidadesTecnicas": habilidades_tecnicas,
        "projetos": projetos,
        "experiencias": experiencias,
        "formacao": formacao,
        "certificados": certificados,
        "idiomas": idiomas,
        "links": links,
        "fonte": "heuristico",
        "geradoEm": now_iso(),
        "origens": {
            "contato": "formulario",
            "resumoProfissional": "gerado_pelo_sistema",
            "habilidadesTecnicas": "formulario",
            "projetos": "github" if projetos else "formulario",
            "experiencias": "formulario",
            "formacao": "formulario",
            "certificados": "formulario",
            "certificadosCompetenciasDetectadas": "certificado",
            "idiomas": "formulario",
            "links": "formulario",
        },
    }


def serializar_curriculo_para_texto(curriculo: dict[str, Any]) -> str:
    contato = curriculo.get("contato") or {}
    linhas: list[str] = [
        str(contato.get("nome") or ""),
        " | ".join(
            p
            for p in (contato.get("email"), contato.get("telefone"), contato.get("localizacao"))
            if p
        ),
    ]
    if curriculo.get("resumoProfissional"):
        linhas.extend(["", "Resumo", curriculo["resumoProfissional"]])
    if curriculo.get("habilidadesTecnicas"):
        linhas.extend(["", "Habilidades", ", ".join(curriculo["habilidadesTecnicas"])])
    if curriculo.get("projetos"):
        linhas.extend(["", "Projetos"])
        for proj in curriculo["projetos"]:
            linhas.append(f"{proj.get('nome', '')} — {proj.get('descricao', '')}")
            if proj.get("tecnologias"):
                linhas.append(", ".join(proj["tecnologias"]))
    if curriculo.get("experiencias"):
        linhas.extend(["", "Experiência profissional"])
        for exp in curriculo["experiencias"]:
            linhas.append(f"{exp.get('cargo', '')} — {exp.get('empresa', '')} ({exp.get('periodo', '')})")
            linhas.extend(exp.get("pontos") or [])
    if curriculo.get("formacao"):
        linhas.extend(["", "Formação"])
        for form in curriculo["formacao"]:
            linhas.append(f"{form.get('curso', '')} — {form.get('instituicao', '')} ({form.get('periodo', '')})")
    if curriculo.get("certificados"):
        linhas.extend(["", "Certificados"])
        for cert in curriculo["certificados"]:
            linhas.append(f"{cert.get('titulo', '')} — {cert.get('instituicao', '')}")
    if curriculo.get("idiomas"):
        linhas.extend(
            [
                "",
                "Idiomas",
                ", ".join(f"{i.get('nome', '')} ({i.get('nivel', '')})" for i in curriculo["idiomas"]),
            ]
        )
    if curriculo.get("links"):
        linhas.extend(["", "Links", *[f"{l.get('tipo', '')}: {l.get('url', '')}" for l in curriculo["links"]]])

    return "\n".join(linhas).strip()


# ---------------------------------------------------------------------------
# Resume Comparator (curriculoComparadorService.ts)
# ---------------------------------------------------------------------------
def comparar_notas_ats(original: dict[str, Any], otimizado: dict[str, Any]) -> dict[str, Any]:
    orig_cats = {c["chave"]: c for c in (original.get("categorias") or [])}
    otim_cats = otimizado.get("categorias") or []

    melhoradas = []
    for cat in otim_cats:
        ant = orig_cats.get(cat["chave"])
        delta = cat["nota"] - ant["nota"] if ant else 0
        if delta > 0:
            melhoradas.append({"categoria": cat, "delta": delta})
    melhoradas.sort(key=lambda item: item["delta"], reverse=True)

    pendentes = sorted([c for c in otim_cats if c["nota"] < 6], key=lambda c: c["nota"])
    nota_ant = original.get("notaGeral", 0)
    nota_otim = otimizado.get("notaGeral", 0)
    return {
        "notaAnterior": nota_ant,
        "notaOtimizada": nota_otim,
        "diferenca": nota_otim - nota_ant,
        "categoriasMelhoradas": melhoradas,
        "categoriasPendentes": pendentes,
    }


def comparar_curriculo(candidato: dict[str, Any], otimizado: dict[str, Any]) -> dict[str, Any]:
    secoes: list[dict[str, Any]] = []

    # Resumo
    resumo = str(otimizado.get("resumoProfissional") or "")
    tem_resumo = bool(resumo.strip())
    secoes.append(
        {
            "chave": "resumo",
            "nome": "Resumo profissional",
            "tipos": ["adicionado"] if tem_resumo else ["ausente"],
            "resumoMudanca": (
                "O formulário não tem um campo de resumo — este parágrafo foi montado a partir do nível de experiência, área de interesse, principais competências técnicas e idiomas já informados."
                if tem_resumo
                else "Não há dados suficientes ainda para montar um resumo profissional."
            ),
            "motivoAts": "Um resumo no topo ajuda tanto recrutadores quanto sistemas de triagem a identificar rapidamente o perfil, antes mesmo de ler o restante do documento.",
            "conteudoOriginal": [],
            "conteudoOtimizado": [resumo] if tem_resumo else [],
        }
    )

    # Habilidades
    orig_hab = [
        c.get("nome", "")
        for c in (candidato.get("competencias") or [])
        if c.get("tipo") == TipoCompetencia.TECNICA.value
    ]
    area_nome = (candidato.get("areaInteresse") or {}).get("nome") or ""
    ref_hab = [r.lower() for r in competencias_referencia_da_area(area_nome)]
    otim_hab = list(otimizado.get("habilidadesTecnicas") or [])
    destacadas = [h for h in otim_hab if h.lower() in ref_hab]
    ordem_mudou = "|".join(orig_hab).lower() != "|".join(otim_hab).lower()
    tipos_hab: list[str] = []
    if ordem_mudou:
        tipos_hab.append("reorganizado")
    if destacadas and ordem_mudou:
        tipos_hab.append("destacado")
    if not tipos_hab:
        tipos_hab.append("sem_alteracao")
    secoes.append(
        {
            "chave": "habilidades",
            "nome": "Habilidades técnicas",
            "tipos": tipos_hab,
            "resumoMudanca": (
                f"As mesmas {len(orig_hab)} competência(s) cadastradas foram reordenadas"
                f"{f', priorizando {', '.join(destacadas)} por serem mais relevantes para {area_nome}' if destacadas else ''}. Nenhuma competência foi adicionada ou removida."
                if ordem_mudou
                else "A ordem já correspondia à prioridade da área — nenhuma reorganização foi necessária."
            ),
            "motivoAts": "Sistemas de triagem e recrutadores tendem a dar mais peso às primeiras palavras-chave lidas em uma lista de habilidades.",
            "conteudoOriginal": orig_hab,
            "conteudoOtimizado": otim_hab,
        }
    )

    # Projetos
    projetos = otimizado.get("projetos") or []
    secoes.append(
        {
            "chave": "projetos",
            "nome": "Projetos",
            "tipos": ["adicionado"] if projetos else ["ausente"],
            "resumoMudanca": (
                f"O formulário não tem uma seção de projetos — estes {len(projetos)} projeto(s) vieram de repositórios públicos reais do GitHub com descrição e tecnologia identificável."
                if projetos
                else "Nenhum projeto público com dados suficientes foi encontrado para incluir automaticamente (nada foi inventado)."
            ),
            "motivoAts": "Projetos com tecnologias explícitas reforçam as palavras-chave técnicas do currículo e dão evidência prática das habilidades listadas.",
            "conteudoOriginal": [],
            "conteudoOtimizado": [
                f"{p.get('nome', '')}{f' ({', '.join(p['tecnologias'])})' if p.get('tecnologias') else ''}"
                for p in projetos
            ],
        }
    )

    # Experiências
    exps_orig = candidato.get("experiencias") or []
    exps_otim = otimizado.get("experiencias") or []
    quebrou = any(len(e.get("pontos") or []) > 1 for e in exps_otim)
    secoes.append(
        {
            "chave": "experiencias",
            "nome": "Experiência profissional",
            "tipos": ["reorganizado"] if quebrou else ["sem_alteracao"],
            "resumoMudanca": (
                "Nenhuma experiência cadastrada."
                if not exps_orig
                else (
                    f"As mesmas {len(exps_orig)} experiência(s) foram mantidas na íntegra — as descrições longas foram quebradas em tópicos, sem alterar o texto original."
                    if quebrou
                    else "As descrições já eram curtas o suficiente — nenhuma reorganização foi necessária."
                )
            ),
            "motivoAts": "Descrições em tópicos são mais fáceis de escanear rapidamente por recrutadores e por sistemas automáticos de leitura de currículo.",
            "conteudoOriginal": [
                f"{e.get('cargo', '')} — {e.get('empresa', '')}: {e.get('descricao', '')}" for e in exps_orig
            ],
            "conteudoOtimizado": [
                f"{e.get('cargo', '')} — {e.get('empresa', '')}: {' '.join(e.get('pontos') or [])}" for e in exps_otim
            ],
        }
    )

    # Formação
    escs = candidato.get("escolaridades") or []
    forms_otim = otimizado.get("formacao") or []
    formato_mudou = any(formatar_data(e.get("dataInicio")) != e.get("dataInicio") for e in escs)
    secoes.append(
        {
            "chave": "formacao",
            "nome": "Formação",
            "tipos": ["reorganizado"] if formato_mudou else ["sem_alteracao"],
            "resumoMudanca": (
                "Nenhuma formação cadastrada."
                if not escs
                else (
                    "As mesmas formações foram mantidas — apenas as datas foram padronizadas no formato mês/ano."
                    if formato_mudou
                    else "Nenhuma reformatação foi necessária nas datas."
                )
            ),
            "motivoAts": "Datas em um formato consistente facilitam a leitura tanto por pessoas quanto por sistemas automáticos.",
            "conteudoOriginal": [
                f"{e.get('curso', '')} — {e.get('instituicao', '')} ({e.get('dataInicio') or '—'} a {'atual' if e.get('status') == StatusCurso.CURSANDO.value else (e.get('dataFim') or '—')})"
                for e in escs
            ],
            "conteudoOtimizado": [
                f"{f.get('curso', '')} — {f.get('instituicao', '')} ({f.get('periodo', '')})" for f in forms_otim
            ],
        }
    )

    # Certificados
    certs_orig = candidato.get("certificados") or []
    certs_otim = otimizado.get("certificados") or []
    tem_det = any(bool(c.get("competenciasDetectadas")) for c in certs_otim)
    secoes.append(
        {
            "chave": "certificados",
            "nome": "Certificados",
            "tipos": ["destacado"] if tem_det else ["sem_alteracao"],
            "resumoMudanca": (
                "Nenhum certificado cadastrado."
                if not certs_orig
                else (
                    "Os mesmos certificados foram mantidos — competências mencionadas no conteúdo real dos arquivos PDF foram identificadas e destacadas ao lado de cada um."
                    if tem_det
                    else "Nenhuma competência adicional foi identificada automaticamente no conteúdo dos certificados."
                )
            ),
            "motivoAts": "Mostrar explicitamente quais competências cada certificado comprova reforça a correspondência com os requisitos da vaga.",
            "conteudoOriginal": [f"{c.get('titulo', '')} — {c.get('instituicao', '')}" for c in certs_orig],
            "conteudoOtimizado": [
                f"{c.get('titulo', '')} — {c.get('instituicao', '')}{f' [{', '.join(c['competenciasDetectadas'])}]' if c.get('competenciasDetectadas') else ''}"
                for c in certs_otim
            ],
        }
    )

    # Idiomas
    idiomas_orig = candidato.get("idiomas") or []
    idiomas_otim = otimizado.get("idiomas") or []
    secoes.append(
        {
            "chave": "idiomas",
            "nome": "Idiomas",
            "tipos": ["sem_alteracao"],
            "resumoMudanca": (
                "Nenhum idioma adicional cadastrado."
                if not idiomas_orig
                else "Os idiomas foram transcritos exatamente como informados, sem reorganização."
            ),
            "motivoAts": "Uma seção de idiomas clara ajuda a qualificar para vagas com requisito de idioma.",
            "conteudoOriginal": [f"{i.get('nome', '')} ({i.get('nivelProficiencia', '')})" for i in idiomas_orig],
            "conteudoOtimizado": [f"{i.get('nome', '')} ({i.get('nivel', '')})" for i in idiomas_otim],
        }
    )

    # Links
    links_orig = candidato.get("links") or []
    links_otim = otimizado.get("links") or []
    removeu_vazios = any(not str(l.get("url") or "").strip() for l in links_orig)
    secoes.append(
        {
            "chave": "links",
            "nome": "Links",
            "tipos": ["reorganizado"] if removeu_vazios else ["sem_alteracao"],
            "resumoMudanca": (
                "Nenhum link cadastrado."
                if not links_orig
                else (
                    "Links sem URL preenchida foram omitidos do currículo — os demais foram mantidos como informados."
                    if removeu_vazios
                    else "Todos os links cadastrados foram incluídos, sem alteração."
                )
            ),
            "motivoAts": "Links diretos para GitHub/LinkedIn/portfólio no próprio arquivo facilitam a verificação por quem avalia o currículo.",
            "conteudoOriginal": [f"{l.get('tipo', '')}: {l.get('url') or '(vazio)'}" for l in links_orig],
            "conteudoOtimizado": [f"{l.get('tipo', '')}: {l.get('url', '')}" for l in links_otim],
        }
    )

    return {"secoes": secoes, "geradoEm": now_iso()}


# ---------------------------------------------------------------------------
# Edited Resume Validator (curriculoValidacaoService.ts)
# ---------------------------------------------------------------------------
def normalizar_url_curriculo(url: str) -> dict[str, Any]:
    valor = (url or "").strip()
    if not valor or validar_url(valor):
        return {"url": valor, "normalizado": False}
    com_protocolo = f"https://{valor}"
    if validar_url(com_protocolo):
        return {"url": com_protocolo, "normalizado": True}
    return {"url": valor, "normalizado": False}


def _url_reconhecivel(url: str) -> bool:
    valor = (url or "").strip()
    if not valor:
        return True
    return validar_url(valor) or validar_url(f"https://{valor}")


def validar_curriculo(curriculo: dict[str, Any]) -> dict[str, Any]:
    erros: dict[str, Any] = {"habilidadesInvalidas": [], "links": {}}
    contato = curriculo.get("contato") or {}
    if not str(contato.get("nome") or "").strip():
        erros["nome"] = "O nome não pode ficar vazio."

    vistas: set[str] = set()
    for idx, habilidade in enumerate(curriculo.get("habilidadesTecnicas") or []):
        norm = str(habilidade or "").strip().lower()
        if not norm or norm in vistas:
            erros["habilidadesInvalidas"].append(idx)
        else:
            vistas.add(norm)
    if erros["habilidadesInvalidas"]:
        erros["habilidadesResumo"] = "Há habilidades vazias ou repetidas na lista."

    for idx, link in enumerate(curriculo.get("links") or []):
        url = str(link.get("url") or "")
        if url.strip() and not _url_reconhecivel(url):
            erros["links"][str(idx)] = "Não foi possível reconhecer um endereço válido nesse link."

    total = (1 if erros.get("nome") else 0) + len(erros["habilidadesInvalidas"]) + len(erros["links"])
    return {
        "valido": total == 0,
        "totalProblemas": total,
        "erros": erros,
    }
