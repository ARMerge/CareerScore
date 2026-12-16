"""15-dimension job compatibility engine and transferable-skills analyzer.

Mirrors competenciasTransferiveisService.ts, compatibilidade/dimensoes.ts,
and compatibilidadeService.ts.
"""

from __future__ import annotations

from typing import Any

from candidates.services import (
    contratos_efetivos_da_opcao,
    modalidade_preferida_ativa,
    modalidades_aceitas_ativas,
    senioridade_atual_inferida,
)
from core.enums import NivelProficiencia, ORDEM_SENIORIDADE_VAGA, StatusCurso, TipoCompetencia
from core.utils import calcular_duracao_meses, js_round, normalizar_texto
from references.data import PESOS_COMPATIBILIDADE
from references.services import encontrar_area_por_texto, obter_area_por_id, resolver_area_do_candidato

from .normalizers import formatar_senioridade_vaga, senioridade_incompativel_com_objetivo

_TAMANHO_MINIMO_DESCRICAO = 24

_REGRAS_TRANSFERIVEIS: list[dict[str, Any]] = [
    {
        "nome": "Comunicação",
        "termos": ["comunicacao", "comunicar", "orientar", "apresentar", "explicar", "alinhamento", "cliente", "paciente"],
        "justificativa": "a descrição menciona interação e comunicação com pessoas",
    },
    {
        "nome": "Empatia",
        "termos": ["empatia", "escuta", "acolhimento", "cliente", "paciente", "necessidade do cliente", "necessidades dos pacientes"],
        "justificativa": "a experiência descreve escuta ou cuidado com necessidades de outras pessoas",
    },
    {
        "nome": "Resolução de problemas",
        "termos": ["resolver", "resolucao", "problema", "solucao", "suporte", "chamado", "reclamacao", "incidente"],
        "justificativa": "a descrição traz atuação em problemas, solicitações ou reclamações",
    },
    {
        "nome": "Negociação",
        "termos": ["negociacao", "negociar", "venda", "vendas", "proposta", "contrato", "metas comerciais"],
        "justificativa": "a descrição evidencia negociação, vendas ou propostas",
    },
    {
        "nome": "Gestão de conflitos",
        "termos": ["conflito", "conflitos", "reclamacao", "situacao dificil", "mediacao"],
        "justificativa": "a descrição menciona conflitos, reclamações ou mediação",
    },
    {
        "nome": "Organização",
        "termos": ["organizacao", "organizar", "agenda", "controle", "processos", "tarefas", "prazos", "prontuario", "documentacao"],
        "justificativa": "a experiência envolve controle de rotinas, prazos, registros ou processos",
    },
    {
        "nome": "Liderança",
        "termos": ["lideranca", "liderar", "supervisao", "coordenacao", "coordenei", "treinamento de equipe", "equipe"],
        "justificativa": "a descrição aponta liderança, coordenação ou orientação de equipe",
    },
    {
        "nome": "Análise",
        "termos": ["analise", "analisar", "indicadores", "relatorio", "diagnostico", "evolucao", "dados"],
        "justificativa": "a experiência descreve análise, indicadores, diagnóstico ou evolução",
    },
    {
        "nome": "Planejamento",
        "termos": ["planejamento", "planejar", "cronograma", "plano", "estrategia", "priorizacao"],
        "justificativa": "a descrição evidencia planejamento, cronogramas ou priorização",
    },
    {
        "nome": "Trabalho em equipe",
        "termos": ["equipe", "colaboracao", "multidisciplinar", "time", "parceria"],
        "justificativa": "a experiência registra colaboração com equipe ou atuação multidisciplinar",
    },
    {
        "nome": "Atendimento",
        "termos": ["atendimento", "atender", "suporte", "cliente", "paciente", "publico"],
        "justificativa": "a descrição evidencia atendimento direto a clientes, pacientes ou público",
    },
    {
        "nome": "Documentação",
        "termos": ["documentacao", "documentar", "registro", "relatorio", "prontuario"],
        "justificativa": "a experiência inclui registro, relatórios ou documentação",
    },
    {
        "nome": "Orientação e treinamento",
        "termos": ["treinamento", "treinar", "orientar", "capacitacao", "onboarding"],
        "justificativa": "a descrição mostra orientação, capacitação ou treinamento",
    },
    {
        "nome": "Gestão de metas",
        "termos": ["meta", "metas", "indicadores", "kpi", "resultado", "performance"],
        "justificativa": "a experiência menciona metas, indicadores ou resultados",
    },
    {
        "nome": "Projetos",
        "termos": ["projeto", "projetos", "implantacao", "implementacao", "melhoria"],
        "justificativa": "a descrição traz participação em projetos, implantação ou melhoria",
    },
    {
        "nome": "Pesquisa",
        "termos": ["pesquisa", "levantamento", "benchmark", "entrevista com usuarios", "estudo"],
        "justificativa": "a descrição evidencia pesquisa ou levantamento de informações",
    },
    {
        "nome": "Atenção aos detalhes",
        "termos": ["detalhe", "detalhes", "revisao", "qualidade", "conferencia", "consistencia"],
        "justificativa": "a experiência envolve revisão, qualidade ou atenção a detalhes",
    },
    {
        "nome": "Visão de produto",
        "termos": ["produto", "usuario", "usuarios", "ux", "jornada", "experiencia do usuario"],
        "justificativa": "a descrição conecta decisões ao usuário, jornada ou produto",
    },
    {
        "nome": "Comunicação visual",
        "termos": ["design", "visual", "layout", "peca grafica", "identidade visual", "comunicacao visual"],
        "justificativa": "a experiência descreve criação ou organização de comunicação visual",
    },
]

_ORDEM_PROFICIENCIA: dict[str, int] = {
    NivelProficiencia.BASICO.value: 1,
    NivelProficiencia.INTERMEDIARIO.value: 2,
    NivelProficiencia.AVANCADO.value: 3,
    NivelProficiencia.FLUENTE.value: 4,
    NivelProficiencia.NATIVO.value: 4,
}


def _texto_contem(texto_norm: str, termo: str) -> bool:
    termo_norm = normalizar_texto(termo)
    if not texto_norm or not termo_norm:
        return False
    return termo_norm in texto_norm or texto_norm in termo_norm


def _base_dimensao(chave: str, nome: str, peso: int) -> dict[str, Any]:
    return {
        "chave": chave,
        "nome": nome,
        "pesoOriginal": peso,
        "pesoAplicado": peso,
        "evidencias": [],
        "requisitosAtendidos": [],
        "requisitosParciais": [],
        "requisitosAusentes": [],
        "acoesRecomendadas": [],
    }


def _nao_avaliada(chave: str, nome: str, peso: int, motivo: str) -> dict[str, Any]:
    return {
        **_base_dimensao(chave, nome, peso),
        "avaliada": False,
        "confianca": 0,
        "justificativa": motivo,
    }


# ---------------------------------------------------------------------------
# Transferable skills from previous experiences
# ---------------------------------------------------------------------------
def _descricao_suficiente(exp: dict[str, Any]) -> bool:
    return len(normalizar_texto(exp.get("descricao", ""))) >= _TAMANHO_MINIMO_DESCRICAO


def _extrair_competencias_descricao(exp: dict[str, Any]) -> list[dict[str, Any]]:
    if not _descricao_suficiente(exp):
        return []
    texto_norm = normalizar_texto(exp.get("descricao", ""))
    origem = " em ".join(p for p in (exp.get("cargo"), exp.get("empresa")) if p) or "experiencia anterior"
    encontradas: list[dict[str, Any]] = []
    for regra in _REGRAS_TRANSFERIVEIS:
        evidencia = next((t for t in regra["termos"] if t in texto_norm), None)
        if not evidencia:
            continue
        encontradas.append(
            {
                "nome": regra["nome"],
                "origemExperiencia": origem,
                "evidencia": evidencia,
                "confianca": 0.75,
                "justificativa": (
                    f"Sua experiencia com {origem} contribui com {regra['nome'].lower()}: "
                    f"{regra['justificativa']}. Isso fortalece sua aderencia comportamental, "
                    "mas nao substitui experiencia tecnica direta."
                ),
            }
        )
    return encontradas


def analisar_experiencias_anteriores(candidato: dict[str, Any], area_alvo_id: str | None = None) -> list[dict[str, Any]]:
    area_alvo = obter_area_por_id(area_alvo_id) if area_alvo_id else None
    resultado: list[dict[str, Any]] = []
    for exp in candidato.get("experiencias") or []:
        area_det = encontrar_area_por_texto(exp.get("cargo")) or encontrar_area_por_texto(exp.get("descricao"))
        if not _descricao_suficiente(exp):
            rel = {
                "tipoRelacao": "sem_evidencia",
                "confianca": 0.2,
                "justificativa": "Descrição insuficiente para identificar responsabilidades, ferramentas ou competências com confiança.",
            }
        elif area_det and area_alvo and area_det["id"] == area_alvo["id"]:
            rel = {
                "tipoRelacao": "direta",
                "confianca": 0.85,
                "justificativa": f"Experiência diretamente relacionada à área da vaga ({area_alvo['nome']}).",
            }
        elif area_det and area_alvo and (
            area_det.get("categoriaPaiId") == area_alvo["id"]
            or area_alvo.get("categoriaPaiId") == area_det["id"]
            or (area_det.get("categoriaPaiId") and area_det.get("categoriaPaiId") == area_alvo.get("categoriaPaiId"))
        ):
            rel = {
                "tipoRelacao": "relacionada",
                "confianca": 0.65,
                "justificativa": f"Experiência em área relacionada ({area_det['nome']}) pode apoiar a transição para {area_alvo['nome']}.",
            }
        else:
            rel = {
                "tipoRelacao": "transferivel",
                "confianca": 0.5,
                "justificativa": "Experiência em área diferente; aproveitamento depende das competências transferíveis evidenciadas na descrição.",
            }

        item: dict[str, Any] = {
            "experienciaId": exp.get("idExperiencia", ""),
            "cargo": exp.get("cargo", ""),
            "empresa": exp.get("empresa", ""),
            **rel,
            "competenciasTransferiveis": (
                _extrair_competencias_descricao(exp) if rel["tipoRelacao"] == "transferivel" else []
            ),
        }
        if area_det:
            item["areaDetectada"] = area_det["nome"]
        resultado.append(item)
    return resultado


def detectar_origens_transferiveis(candidato: dict[str, Any], area_alvo_id: str | None = None) -> list[dict[str, Any]]:
    origens: list[dict[str, Any]] = []
    for exp in analisar_experiencias_anteriores(candidato, area_alvo_id):
        if exp["tipoRelacao"] == "transferivel" and exp["competenciasTransferiveis"]:
            origens.append(
                {
                    "origemId": exp["experienciaId"],
                    "origemDescricao": f"experiência como {exp['cargo']}",
                    "itens": [
                        {
                            "competencia": c["nome"],
                            "justificativa": c["justificativa"],
                            "evidencia": c.get("evidencia"),
                            "confianca": c.get("confianca"),
                        }
                        for c in exp["competenciasTransferiveis"]
                    ],
                }
            )
    return origens


# ---------------------------------------------------------------------------
# 15 Compatibility Dimensions
# ---------------------------------------------------------------------------
def _cargo_objetivo_ativo(candidato: dict[str, Any]) -> str | None:
    obj = candidato.get("objetivoProfissional") or {}
    opcoes = obj.get("opcoes") or []
    if obj.get("modo") == "definido" and opcoes:
        val = str(opcoes[0].get("cargoOuArea") or "").strip()
        return val or None
    return None


def _nivel_alvo_ativo(candidato: dict[str, Any]) -> str | None:
    obj = candidato.get("objetivoProfissional") or {}
    opcoes = obj.get("opcoes") or []
    if obj.get("modo") == "definido" and opcoes:
        return opcoes[0].get("nivelAlvo")
    return None


def avaliar_area(candidato: dict[str, Any], vaga: dict[str, Any]) -> dict[str, Any]:
    peso = PESOS_COMPATIBILIDADE["area"]
    area_cand = resolver_area_do_candidato(candidato)
    area_vaga = obter_area_por_id(vaga.get("areaId"))
    if not area_cand or not area_vaga:
        return _nao_avaliada(
            "area",
            "Área profissional",
            peso,
            "Não foi possível identificar a área profissional de um dos lados com confiança suficiente.",
        )
    mesma = area_cand["id"] == area_vaga["id"]
    relacionada = (
        area_cand.get("categoriaPaiId") == area_vaga["id"]
        or area_vaga.get("categoriaPaiId") == area_cand["id"]
    )
    nota = 10 if mesma else (6 if relacionada else 0)
    just = (
        f"Sua área de interesse ({area_cand['nome']}) corresponde diretamente à área da vaga."
        if mesma
        else (
            f"Sua área de interesse ({area_cand['nome']}) é próxima da área da vaga ({area_vaga['nome']})."
            if relacionada
            else f"Sua área de interesse ({area_cand['nome']}) é diferente da área da vaga ({area_vaga['nome']})."
        )
    )
    return {
        **_base_dimensao("area", "Área profissional", peso),
        "avaliada": True,
        "confianca": 0.9,
        "nota": nota,
        "justificativa": just,
        "requisitosAtendidos": [area_vaga["nome"]] if mesma else [],
        "requisitosAusentes": [] if mesma else [area_vaga["nome"]],
    }


def avaliar_cargo(candidato: dict[str, Any], vaga: dict[str, Any]) -> dict[str, Any]:
    peso = PESOS_COMPATIBILIDADE["cargo"]
    cargo_desejado = _cargo_objetivo_ativo(candidato)
    cargo_vaga = vaga.get("cargoNormalizado")
    if not cargo_vaga or not cargo_desejado:
        return _nao_avaliada("cargo", "Cargo", peso, "Sem objetivo de cargo definido para comparar com a vaga.")
    bate = _texto_contem(normalizar_texto(cargo_vaga), cargo_desejado)
    return {
        **_base_dimensao("cargo", "Cargo", peso),
        "avaliada": True,
        "confianca": 0.8,
        "nota": 10 if bate else 4,
        "justificativa": (
            f'O cargo da vaga se aproxima do seu objetivo atual: "{cargo_desejado}".'
            if bate
            else f'O cargo da vaga nao parece diretamente alinhado ao objetivo informado: "{cargo_desejado}".'
        ),
        "requisitosAtendidos": [cargo_desejado] if bate else [],
        "requisitosParciais": [] if bate else [cargo_desejado],
    }


def avaliar_senioridade(candidato: dict[str, Any], vaga: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    peso = PESOS_COMPATIBILIDADE["senioridade"]
    if not vaga.get("senioridadeInformada") or not vaga.get("senioridade"):
        return (
            _nao_avaliada(
                "senioridade",
                "Senioridade",
                peso,
                "A empresa não informou a senioridade. Confirme antes de se candidatar.",
            ),
            None,
        )
    nivel_alvo = _nivel_alvo_ativo(candidato)
    if not nivel_alvo:
        return (
            _nao_avaliada(
                "senioridade",
                "Senioridade",
                peso,
                "Sem senioridade alvo definida no objetivo profissional.",
            ),
            None,
        )
    if nivel_alvo == "Indiferente":
        return (
            _nao_avaliada(
                "senioridade",
                "Senioridade",
                peso,
                "O objetivo profissional marcou senioridade indiferente.",
            ),
            None,
        )
    senioridade_atual = senioridade_atual_inferida(candidato)
    referencia = nivel_alvo if nivel_alvo != "Trainee" else senioridade_atual
    if not referencia:
        return (
            _nao_avaliada(
                "senioridade",
                "Senioridade",
                peso,
                "Não há evidência suficiente para inferir o nível atual do candidato.",
            ),
            None,
        )
    possiveis = list(vaga.get("senioridadesPossiveis") or [vaga["senioridade"]])
    incompativel = senioridade_incompativel_com_objetivo(nivel_alvo, possiveis)
    melhor_dif = min(abs(ORDEM_SENIORIDADE_VAGA.get(referencia, 1) - ORDEM_SENIORIDADE_VAGA.get(s, 1)) for s in possiveis)
    nota = 0 if incompativel else (10 if melhor_dif == 0 else (6 if melhor_dif == 1 else 2))
    sen_vaga = formatar_senioridade_vaga(vaga)
    just = (
        f'Vaga busca nível "{sen_vaga}", incompatível com o nível pretendido "{nivel_alvo}".'
        if incompativel
        else (
            f'Vaga busca nível "{sen_vaga}"; seu nível pretendido é "{referencia}" e o nível atual inferido é "{senioridade_atual}".'
            if senioridade_atual
            else f'Vaga busca nível "{sen_vaga}"; comparação feita com o nível pretendido "{referencia}".'
        )
    )
    dim = {
        **_base_dimensao("senioridade", "Senioridade", peso),
        "avaliada": True,
        "confianca": 0.75 if len(possiveis) > 1 else 0.85,
        "nota": nota,
        "justificativa": just,
        "requisitosAtendidos": possiveis if (melhor_dif == 0 and not incompativel) else [],
        "requisitosParciais": possiveis if (melhor_dif == 1 and not incompativel) else [],
        "requisitosAusentes": possiveis if (melhor_dif > 1 or incompativel) else [],
    }
    imp = (
        f'Vaga exige senioridade "{sen_vaga}", incompatível com o nível pretendido "{nivel_alvo}".'
        if incompativel
        else None
    )
    return dim, imp


def avaliar_formacao(candidato: dict[str, Any], vaga: dict[str, Any]) -> dict[str, Any]:
    peso = PESOS_COMPATIBILIDADE["formacao"]
    reqs = vaga.get("formacaoRequerida") or []
    if not reqs:
        return _nao_avaliada("formacao", "Formação", peso, "A vaga não especifica um requisito de formação.")
    atendidos, parciais, ausentes = [], [], []
    for req in reqs:
        req_norm = normalizar_texto(req)
        match = next(
            (
                esc
                for esc in (candidato.get("escolaridades") or [])
                if _texto_contem(req_norm, esc.get("curso", "")) or _texto_contem(req_norm, esc.get("nivel", ""))
            ),
            None,
        )
        if match and match.get("status") == StatusCurso.CONCLUIDO.value:
            atendidos.append(req)
        elif match:
            parciais.append(req)
        else:
            ausentes.append(req)
    nota = js_round(((len(atendidos) + len(parciais) * 0.5) / len(reqs)) * 10)
    return {
        **_base_dimensao("formacao", "Formação", peso),
        "avaliada": True,
        "confianca": 0.7,
        "nota": nota,
        "justificativa": (
            "Sua formação atende ao que a vaga pede."
            if not ausentes
            else "A vaga pede formação relacionada que não foi identificada no seu perfil; isso pode ser aceito se a empresa considerar áreas correlatas."
        ),
        "requisitosAtendidos": atendidos,
        "requisitosParciais": parciais,
        "requisitosAusentes": ausentes,
    }


def avaliar_experiencia(candidato: dict[str, Any], vaga: dict[str, Any]) -> dict[str, Any]:
    peso = PESOS_COMPATIBILIDADE["experiencia"]
    min_meses = vaga.get("experienciaMinimaMeses")
    if min_meses is None:
        return _nao_avaliada("experiencia", "Experiência profissional", peso, "A vaga não especifica experiência mínima.")
    if min_meses == 0:
        return {
            **_base_dimensao("experiencia", "Experiência profissional", peso),
            "avaliada": True,
            "confianca": 0.9,
            "nota": 10,
            "justificativa": "Vaga de primeiro emprego/estágio; não exige experiência prévia.",
        }
    analises = {item["experienciaId"]: item for item in analisar_experiencias_anteriores(candidato, vaga.get("areaId"))}
    meses_ponderados = 0.0
    for exp in candidato.get("experiencias") or []:
        analise = analises.get(exp.get("idExperiencia", ""))
        meses = calcular_duracao_meses(
            exp.get("dataInicio"),
            None if exp.get("empregoAtual") else (exp.get("dataFim") or exp.get("dataInicio")),
        )
        if analise and analise["tipoRelacao"] == "direta":
            peso_rel = 1.0
        elif analise and analise["tipoRelacao"] == "relacionada":
            peso_rel = 0.6
        elif analise and analise.get("competenciasTransferiveis"):
            peso_rel = 0.25
        else:
            peso_rel = 0.0
        meses_ponderados += meses * peso_rel
    proporcao = min(meses_ponderados / min_meses, 1.0)
    return {
        **_base_dimensao("experiencia", "Experiência profissional", peso),
        "avaliada": True,
        "confianca": 0.8,
        "nota": js_round(proporcao * 10),
        "justificativa": f"Vaga pede ao menos {min_meses} meses de experiência; seu histórico ponderado por relação com a área equivale a {js_round(meses_ponderados)} meses.",
    }


def _avaliar_competencias_por_tipo(
    candidato: dict[str, Any],
    vaga: dict[str, Any],
    tipo_req: str,
    tipo_cand: str,
    chave: str,
    nome: str,
    peso: int,
) -> dict[str, Any]:
    todos_reqs = [*(vaga.get("requisitosObrigatorios") or []), *(vaga.get("requisitosDesejaveis") or [])]
    reqs = [r for r in todos_reqs if r.get("tipo") in (tipo_req, "ferramenta")]
    if not reqs:
        return _nao_avaliada(chave, nome, peso, "A vaga não lista requisitos desse tipo.")
    nomes_cand = [
        normalizar_texto(c.get("nome", ""))
        for c in (candidato.get("competencias") or [])
        if c.get("tipo") == tipo_cand
    ]
    atendidos, ausentes = [], []
    for req in reqs:
        if any(_texto_contem(nc, req.get("nome", "")) for nc in nomes_cand):
            atendidos.append(req["nome"])
        else:
            ausentes.append(req["nome"])

    obr = [r for r in reqs if r.get("obrigatorio")]
    des = [r for r in reqs if not r.get("obrigatorio")]
    nota_obr = (sum(1 for r in obr if r["nome"] in atendidos) / len(obr)) * 10 if obr else 0.0
    nota_des = (sum(1 for r in des if r["nome"] in atendidos) / len(des)) * 10 if des else 0.0
    if obr and des:
        nota = nota_obr * 0.7 + nota_des * 0.3
    elif obr:
        nota = nota_obr
    else:
        nota = nota_des

    return {
        **_base_dimensao(chave, nome, peso),
        "avaliada": True,
        "confianca": 0.75,
        "nota": js_round(nota),
        "justificativa": (
            "Você atende a todos os requisitos listados desse tipo."
            if not ausentes
            else f"Faltam evidências de: {', '.join(ausentes[:3])}."
        ),
        "requisitosAtendidos": atendidos,
        "requisitosAusentes": ausentes,
        "acoesRecomendadas": [
            f'Destacar ou desenvolver "{n}" para reforçar a candidatura.' for n in ausentes[:2]
        ],
    }


def avaliar_competencias_transferiveis(
    candidato: dict[str, Any],
    requisitos_ausentes: list[str],
    area_alvo_id: str | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    peso = PESOS_COMPATIBILIDADE["competenciasTransferiveis"]
    unicos = list(dict.fromkeys(r.strip() for r in requisitos_ausentes if r and r.strip()))
    if not unicos:
        return (
            _nao_avaliada(
                "competencias_transferiveis",
                "Competencias transferiveis",
                peso,
                "Nao ha requisitos ausentes para avaliar via competencias transferiveis.",
            ),
            [],
        )
    origens = detectar_origens_transferiveis(candidato, area_alvo_id)
    encontradas: list[dict[str, Any]] = []
    contadas: set[str] = set()
    for ausente in unicos:
        aus_norm = normalizar_texto(ausente)
        for origem in origens:
            item = next((i for i in origem["itens"] if _texto_contem(aus_norm, i["competencia"])), None)
            if item:
                chave_c = normalizar_texto(item["competencia"])
                if chave_c not in contadas:
                    contadas.add(chave_c)
                    encontradas.append(
                        {
                            "nome": item["competencia"],
                            "origemExperiencia": origem["origemDescricao"],
                            "justificativa": item["justificativa"],
                            "evidencia": item.get("evidencia"),
                            "confianca": item.get("confianca"),
                        }
                    )
                    break
    dim = {
        **_base_dimensao("competencias_transferiveis", "Competencias transferiveis", peso),
        "avaliada": bool(encontradas),
        "confianca": 0.5,
        "justificativa": (
            f"{len(encontradas)} requisito(s) ausente(s) tem competencia transferivel relacionada na sua experiencia."
            if encontradas
            else "Nenhuma competencia transferivel identificada para os requisitos ausentes."
        ),
        "requisitosParciais": [e["nome"] for e in encontradas],
    }
    if encontradas:
        dim["nota"] = js_round((len(encontradas) / len(unicos)) * 10)
    return dim, encontradas


def avaliar_idiomas(candidato: dict[str, Any], vaga: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    peso = PESOS_COMPATIBILIDADE["idiomas"]
    exigidos = vaga.get("idiomasExigidos") or []
    if not exigidos:
        return _nao_avaliada("idiomas", "Idiomas", peso, "A vaga não especifica exigência de idiomas."), None

    atendidos, parciais, ausentes = [], [], []
    impeditivo = None
    for ex in exigidos:
        idi_cand = next(
            (i for i in (candidato.get("idiomas") or []) if _texto_contem(normalizar_texto(i.get("nome", "")), ex["idioma"])),
            None,
        )
        if not idi_cand:
            ausentes.append(ex["idioma"])
            if ex.get("obrigatorio"):
                impeditivo = f'Idioma obrigatório "{ex["idioma"]}" não encontrado no seu perfil.'
            continue
        nivel_min = ex.get("nivelMinimo")
        if not nivel_min:
            atendidos.append(ex["idioma"])
            continue
        if _ORDEM_PROFICIENCIA.get(idi_cand.get("nivelProficiencia", ""), 0) >= _ORDEM_PROFICIENCIA.get(nivel_min, 0):
            atendidos.append(ex["idioma"])
        else:
            parciais.append(ex["idioma"])
            if ex.get("obrigatorio"):
                impeditivo = f'Idioma obrigatório "{ex["idioma"]}" exigido em nível igual ou superior a "{nivel_min}", abaixo do seu nível atual.'

    nota = js_round(((len(atendidos) + len(parciais) * 0.5) / len(exigidos)) * 10)
    return (
        {
            **_base_dimensao("idiomas", "Idiomas", peso),
            "avaliada": True,
            "confianca": 0.8,
            "nota": nota,
            "justificativa": (
                "Seus idiomas atendem ao que a vaga exige."
                if (not ausentes and not parciais)
                else f"Idiomas a reforçar: {', '.join([*parciais, *ausentes])}."
            ),
            "requisitosAtendidos": atendidos,
            "requisitosParciais": parciais,
            "requisitosAusentes": ausentes,
        },
        impeditivo,
    )


def avaliar_certificados(candidato: dict[str, Any], vaga: dict[str, Any]) -> dict[str, Any]:
    peso = PESOS_COMPATIBILIDADE["certificados"]
    reqs = [
        r
        for r in [*(vaga.get("requisitosObrigatorios") or []), *(vaga.get("requisitosDesejaveis") or [])]
        if r.get("tipo") == "certificado"
    ]
    if not reqs:
        return _nao_avaliada("certificados", "Certificados", peso, "A vaga não exige certificados específicos.")
    nomes = [normalizar_texto(c.get("titulo", "")) for c in (candidato.get("certificados") or [])]
    atendidos = [r["nome"] for r in reqs if any(_texto_contem(n, r["nome"]) for n in nomes)]
    ausentes = [r["nome"] for r in reqs if r["nome"] not in atendidos]
    return {
        **_base_dimensao("certificados", "Certificados", peso),
        "avaliada": True,
        "confianca": 0.7,
        "nota": js_round((len(atendidos) / len(reqs)) * 10),
        "justificativa": (
            "Você possui os certificados pedidos."
            if not ausentes
            else f"Certificados não encontrados: {', '.join(ausentes)}."
        ),
        "requisitosAtendidos": atendidos,
        "requisitosAusentes": ausentes,
    }


def avaliar_licencas(candidato: dict[str, Any], vaga: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    peso = PESOS_COMPATIBILIDADE["licencas"]
    reqs = [
        r
        for r in [*(vaga.get("requisitosObrigatorios") or []), *(vaga.get("requisitosDesejaveis") or [])]
        if r.get("tipo") == "licenca"
    ]
    if not reqs:
        return (
            _nao_avaliada("licencas", "Licenças profissionais", peso, "A vaga não exige licença profissional específica."),
            None,
        )
    textos = [
        *[normalizar_texto(c.get("titulo", "")) for c in (candidato.get("certificados") or [])],
        *[normalizar_texto(f"{e.get('curso', '')} {e.get('nivel', '')}") for e in (candidato.get("escolaridades") or [])],
    ]
    atendidos = [r["nome"] for r in reqs if any(_texto_contem(t, r["nome"]) for t in textos)]
    ausentes = [r for r in reqs if r["nome"] not in atendidos]
    imp_req = next((r for r in ausentes if r.get("obrigatorio")), None)
    return (
        {
            **_base_dimensao("licencas", "Licenças profissionais", peso),
            "avaliada": True,
            "confianca": 0.6,
            "nota": js_round((len(atendidos) / len(reqs)) * 10),
            "justificativa": (
                "Você atende às licenças exigidas."
                if not ausentes
                else f"Licença(s) não identificada(s) no seu perfil: {', '.join(r['nome'] for r in ausentes)}."
            ),
            "requisitosAtendidos": atendidos,
            "requisitosAusentes": [r["nome"] for r in ausentes],
        },
        f'Licença obrigatória "{imp_req["nome"]}" não identificada no seu perfil.' if imp_req else None,
    )


def avaliar_localizacao(candidato: dict[str, Any], vaga: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    peso = PESOS_COMPATIBILIDADE["localizacao"]
    if not vaga.get("modalidadeInformada"):
        return (
            _nao_avaliada(
                "localizacao",
                "Localização",
                peso,
                "A modalidade da vaga não foi informada, então a localização não pôde ser avaliada com segurança.",
            ),
            None,
        )
    loc = vaga.get("localizacao") or {}
    if vaga.get("modalidade") == "Remoto":
        restricoes = loc.get("aceitaCandidatosDe") or []
        if not restricoes:
            return (
                {
                    **_base_dimensao("localizacao", "Localização", peso),
                    "avaliada": True,
                    "confianca": 0.6,
                    "nota": 8,
                    "justificativa": "Vaga remota sem restrição geográfica informada; considerada compatível, com ressalva.",
                },
                None,
            )
        aceita = any(
            _texto_contem(normalizar_texto(candidato.get("estado", "")), reg)
            or _texto_contem(normalizar_texto("Brasil"), reg)
            for reg in restricoes
        )
        return (
            {
                **_base_dimensao("localizacao", "Localização", peso),
                "avaliada": True,
                "confianca": 0.85,
                "nota": 10 if aceita else 0,
                "justificativa": (
                    "Vaga remota aceita candidatos da sua localização."
                    if aceita
                    else "Vaga remota restrita a outra região/país; não compatível com sua localização."
                ),
            },
            None if aceita else "Vaga remota restrita a região/país diferente do seu.",
        )

    if not loc.get("cidade") and not loc.get("estado"):
        return (
            _nao_avaliada(
                "localizacao",
                "Localização",
                peso,
                "A vaga não informou cidade/estado para avaliar compatibilidade geográfica.",
            ),
            None,
        )

    mesma_loc = (
        normalizar_texto(candidato.get("cidade", "")) == normalizar_texto(loc.get("cidade") or "")
        and normalizar_texto(candidato.get("estado", "")) == normalizar_texto(loc.get("estado") or "")
    )
    disp = candidato.get("disponibilidadeMudanca") or "prefiro_nao_informar"
    if mesma_loc:
        return (
            {
                **_base_dimensao("localizacao", "Localização", peso),
                "avaliada": True,
                "confianca": 0.9,
                "nota": 10,
                "justificativa": "Vaga na sua cidade e estado.",
            },
            None,
        )
    if disp == "sim":
        return (
            {
                **_base_dimensao("localizacao", "Localização", peso),
                "avaliada": True,
                "confianca": 0.75,
                "nota": 7,
                "justificativa": (
                    "Vaga presencial em outra cidade; mantida porque você informou disponibilidade para mudança."
                    if vaga.get("modalidade") == "Presencial"
                    else "Vaga híbrida em outra cidade; mantida porque você informou disponibilidade para mudança."
                ),
                "requisitosParciais": ["Exige mudança de cidade"],
            },
            None,
        )
    if disp == "depende":
        return (
            {
                **_base_dimensao("localizacao", "Localização", peso),
                "avaliada": True,
                "confianca": 0.45,
                "nota": 5,
                "justificativa": (
                    "Vaga presencial em outra cidade; mantida com confiança reduzida porque a mudança depende da oportunidade."
                    if vaga.get("modalidade") == "Presencial"
                    else "Vaga híbrida em outra cidade; mantida com confiança reduzida porque a mudança depende da oportunidade."
                ),
                "requisitosParciais": ["Pode exigir mudança de cidade"],
            },
            None,
        )
    return (
        {
            **_base_dimensao("localizacao", "Localização", peso),
            "avaliada": True,
            "confianca": 0.9,
            "nota": 0,
            "justificativa": f"Vaga {str(vaga.get('modalidade', '')).lower()} em {loc.get('cidade') or loc.get('estado')}, fora da sua cidade/estado.",
        },
        (
            "Vaga exige atuação em outra cidade e você informou que não tem disponibilidade para mudança."
            if disp == "nao"
            else "Vaga exige atuação em outra cidade; disponibilidade para mudança não informada."
        ),
    )


def avaliar_modalidade(candidato: dict[str, Any], vaga: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    peso = PESOS_COMPATIBILIDADE["modalidade"]
    if not vaga.get("modalidadeInformada") or not vaga.get("modalidade"):
        return _nao_avaliada("modalidade", "Modalidade", peso, "A empresa não informou a modalidade de trabalho."), None
    aceitas = modalidades_aceitas_ativas(candidato)
    if not aceitas:
        return (
            _nao_avaliada("modalidade", "Modalidade", peso, "Você ainda não informou modalidades aceitas no seu perfil."),
            None,
        )
    mod = vaga["modalidade"]
    atende = mod in aceitas
    preferida = modalidade_preferida_ativa(candidato)
    just = (
        f'Modalidade "{mod}" é sua modalidade preferida.'
        if (atende and preferida == mod)
        else (
            f'Modalidade "{mod}" está entre as modalidades aceitas.'
            if atende
            else f'Modalidade "{mod}" não está entre as modalidades aceitas.'
        )
    )
    return (
        {
            **_base_dimensao("modalidade", "Modalidade", peso),
            "avaliada": True,
            "confianca": 0.9,
            "nota": 10 if atende else 0,
            "justificativa": just,
            "requisitosAtendidos": [mod] if atende else [],
            "requisitosAusentes": [] if atende else [mod],
        },
        None if atende else f'Modalidade "{mod}" não está entre as modalidades aceitas.',
    )


def avaliar_tipo_contrato(candidato: dict[str, Any], vaga: dict[str, Any]) -> dict[str, Any]:
    peso = PESOS_COMPATIBILIDADE["tipoContrato"]
    obj = candidato.get("objetivoProfissional") or {}
    opcoes = obj.get("opcoes") or []
    preferidos = contratos_efetivos_da_opcao(opcoes[0]) if obj.get("modo") == "definido" and opcoes else []
    tipo_contrato = vaga.get("tipoContrato")
    if not tipo_contrato or not preferidos or "Indiferente" in preferidos:
        return _nao_avaliada(
            "tipo_contrato",
            "Tipo de contrato",
            peso,
            "Tipo de contrato não informado pela vaga ou marcado como indiferente no objetivo.",
        )
    atende = tipo_contrato in preferidos
    return {
        **_base_dimensao("tipo_contrato", "Tipo de contrato", peso),
        "avaliada": True,
        "confianca": 0.8,
        "nota": 10 if atende else 3,
        "justificativa": (
            f'Tipo de contrato "{tipo_contrato}" está entre os aceitos.'
            if atende
            else f'Tipo de contrato "{tipo_contrato}" não está entre os preferidos.'
        ),
        "requisitosAtendidos": [tipo_contrato] if atende else [],
        "requisitosParciais": [] if atende else [tipo_contrato],
    }


def avaliar_faixa_salarial() -> dict[str, Any]:
    return _nao_avaliada(
        "faixa_salarial",
        "Faixa salarial",
        PESOS_COMPATIBILIDADE["faixaSalarial"],
        "O formulário ainda não coleta pretensão salarial.",
    )


def calcular_compatibilidade(candidato: dict[str, Any], vaga: dict[str, Any]) -> dict[str, Any]:
    dim_area = avaliar_area(candidato, vaga)
    dim_cargo = avaliar_cargo(candidato, vaga)
    dim_sen, imp_sen = avaliar_senioridade(candidato, vaga)
    dim_form = avaliar_formacao(candidato, vaga)
    dim_exp = avaliar_experiencia(candidato, vaga)
    dim_tec = _avaliar_competencias_por_tipo(
        candidato,
        vaga,
        "competencia_tecnica",
        TipoCompetencia.TECNICA.value,
        "competencias_tecnicas",
        "Competências técnicas e específicas",
        PESOS_COMPATIBILIDADE["competenciasTecnicas"],
    )
    dim_soft = _avaliar_competencias_por_tipo(
        candidato,
        vaga,
        "competencia_comportamental",
        TipoCompetencia.COMPORTAMENTAL.value,
        "soft_skills",
        "Soft skills",
        PESOS_COMPATIBILIDADE["softSkills"],
    )
    ausentes_diretos = [*dim_tec["requisitosAusentes"], *dim_soft["requisitosAusentes"]]
    dim_transf, comp_transf = avaliar_competencias_transferiveis(candidato, ausentes_diretos, vaga.get("areaId"))
    dim_idi, imp_idi = avaliar_idiomas(candidato, vaga)
    dim_cert = avaliar_certificados(candidato, vaga)
    dim_lic, imp_lic = avaliar_licencas(candidato, vaga)
    dim_loc, imp_loc = avaliar_localizacao(candidato, vaga)
    dim_mod, imp_mod = avaliar_modalidade(candidato, vaga)
    dim_cont = avaliar_tipo_contrato(candidato, vaga)
    dim_sal = avaliar_faixa_salarial()

    dimensoes = [
        dim_area,
        dim_cargo,
        dim_sen,
        dim_form,
        dim_exp,
        dim_tec,
        dim_soft,
        dim_transf,
        dim_idi,
        dim_cert,
        dim_lic,
        dim_loc,
        dim_mod,
        dim_cont,
        dim_sal,
    ]

    impeditivos: list[dict[str, str]] = []
    for desc, motivo in (
        (imp_idi, "idioma_obrigatorio_ausente"),
        (imp_sen, "senioridade_incompativel"),
        (imp_lic, "licenca_obrigatoria_ausente"),
        (imp_loc, "localizacao_incompativel"),
        (imp_mod, "modalidade_incompativel"),
    ):
        if desc:
            impeditivos.append({"descricao": desc, "motivo": motivo})

    avaliadas = [d for d in dimensoes if d["avaliada"] and d.get("nota") is not None]
    soma_pesos = sum(d["pesoAplicado"] for d in avaliadas)
    soma_pond = sum(d["nota"] * d["pesoAplicado"] for d in avaliadas)
    compat_geral = js_round((soma_pond / soma_pesos) * 10) if soma_pesos > 0 else 0

    sem_dados = [d for d in dimensoes if not d["avaliada"]]
    pct_conf = js_round((len(avaliadas) / len(dimensoes)) * 100)
    confiabilidade = {
        "percentual": pct_conf,
        "dimensoesAvaliadas": len(avaliadas),
        "totalDimensoes": len(dimensoes),
        "dimensoesSemDados": [d["nome"] for d in sem_dados],
        "resumo": (
            "Todas as dimensões puderam ser avaliadas com os dados disponíveis."
            if not sem_dados
            else f"{len(sem_dados)} dimensão(ões) não puderam ser avaliadas por falta de dados: {', '.join(d['nome'] for d in sem_dados)}."
        ),
    }

    if impeditivos:
        recomendacao = "nao_recomendada"
        motivos = [i["descricao"] for i in impeditivos]
    else:
        motivos = []
        if compat_geral >= 75:
            motivos.append("boa aderência aos requisitos principais")
        elif compat_geral >= 55:
            motivos.append("aderência parcial aos requisitos principais")
        else:
            motivos.append("aderência baixa aos requisitos identificados")
        if pct_conf < 60:
            motivos.append(
                f"vários dados da vaga não foram informados ({', '.join(confiabilidade['dimensoesSemDados'][:3])})"
            )
        if compat_geral >= 75 and pct_conf >= 60:
            recomendacao = "recomendada"
        elif compat_geral >= 55:
            recomendacao = "recomendada_com_ressalvas"
        elif compat_geral >= 35:
            recomendacao = "avaliar_com_cuidado"
        else:
            recomendacao = "nao_recomendada"

    return {
        "vagaId": vaga.get("id", ""),
        "compatibilidadeGeral": compat_geral,
        "dimensoes": dimensoes,
        "confiabilidade": confiabilidade,
        "competenciasTransferiveis": comp_transf,
        "experienciasAnteriores": analisar_experiencias_anteriores(candidato, vaga.get("areaId")),
        "impeditivos": impeditivos,
        "recomendacaoCandidatura": recomendacao,
        "motivosRecomendacao": motivos,
    }
