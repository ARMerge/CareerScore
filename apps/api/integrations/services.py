"""External context enrichment services: GitHub profile analysis and certificate skill detection.

Mirrors githubService.ts, documentTextService.detectarCompetencias, and contextoExternoService.ts.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

import requests

from core.utils import js_round, normalizar_texto

DIAS_MAXIMOS_ATIVIDADE_PROJETO = 365 * 3

PALAVRAS_CHAVE_COMPETENCIAS: list[str] = [
    "react",
    "typescript",
    "javascript",
    "node.js",
    "node",
    "python",
    "java",
    "php",
    "sql",
    "mysql",
    "postgresql",
    "mongodb",
    "git",
    "github",
    "docker",
    "kubernetes",
    "aws",
    "azure",
    "gcp",
    "cloud",
    "html",
    "css",
    "tailwind",
    "sass",
    "figma",
    "ux",
    "ui",
    "photoshop",
    "illustrator",
    "excel",
    "power bi",
    "scrum",
    "kanban",
    "agile",
    "ágil",
    "gestão de projetos",
    "uml",
    "testes automatizados",
    "qa",
    "inglês",
    "english",
    "espanhol",
    "marketing digital",
    "seo",
    "vendas",
    "atendimento ao cliente",
    "liderança",
    "comunicação",
    "excel avançado",
]


def detectar_competencias_em_texto(texto: str) -> list[str]:
    """Mirror documentTextService.detectarCompetencias."""
    if not texto:
        return []
    texto_norm = normalizar_texto(texto)
    encontradas = [p for p in PALAVRAS_CHAVE_COMPETENCIAS if normalizar_texto(p) in texto_norm]
    if "node.js" in encontradas:
        encontradas = [p for p in encontradas if p != "node"]
    return encontradas


def extrair_usuario_github(url: str) -> str | None:
    if not url:
        return None
    sem_protocolo = re.sub(r"^https?://", "", url.strip())
    sem_protocolo = re.sub(r"^www\.", "", sem_protocolo)
    if not sem_protocolo.lower().startswith("github.com/"):
        return None
    partes = [p for p in sem_protocolo.split("/") if p]
    if len(partes) < 2:
        return None
    usuario = re.sub(r"[?#].*$", "", partes[1])
    return usuario or None


def obter_url_github(candidato: dict[str, Any]) -> str | None:
    for link in candidato.get("links") or []:
        url = str(link.get("url") or "").strip()
        tipo = str(link.get("tipo") or "").lower()
        if url and ("github" in tipo or "github.com" in url.lower()):
            return url
    return None


def _parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _repo_qualifica_como_projeto(repo: dict[str, Any], agora: datetime) -> bool:
    tem_descricao = bool(str(repo.get("description") or "").strip())
    tem_linguagem = bool(repo.get("language"))
    tem_conteudo = int(repo.get("size") or 0) > 0
    pushed_dt = _parse_iso_datetime(repo.get("pushed_at"))
    if not pushed_dt:
        return False
    dias = js_round((agora - pushed_dt).total_seconds() / 86400)
    return tem_descricao and tem_linguagem and tem_conteudo and dias <= DIAS_MAXIMOS_ATIVIDADE_PROJETO


def _buscar_json_github(
    url: str,
    *,
    github_token: str = "",
    timeout_seconds: int = 8,
) -> tuple[bool, int, Any]:
    headers = {"Accept": "application/vnd.github+json"}
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"
    resp = requests.get(url, headers=headers, timeout=timeout_seconds)
    if not resp.ok:
        return False, resp.status_code, None
    return True, resp.status_code, resp.json()


def analisar_github(
    url: str,
    *,
    github_token: str = "",
    timeout_seconds: int = 8,
) -> dict[str, Any]:
    usuario = extrair_usuario_github(url)
    if not usuario:
        return {
            "usuario": "",
            "encontrado": False,
            "totalRepositoriosPublicos": 0,
            "linguagens": [],
            "temReadmePerfil": False,
            "diasDesdeUltimaAtividade": None,
            "estrelasTotais": 0,
            "repositoriosDestaque": [],
            "erro": "URL não parece ser um perfil do GitHub.",
        }

    try:
        ok_perfil, status_perfil, perfil = _buscar_json_github(
            f"https://api.github.com/users/{usuario}",
            github_token=github_token,
            timeout_seconds=timeout_seconds,
        )
        if not ok_perfil:
            return {
                "usuario": usuario,
                "encontrado": False,
                "totalRepositoriosPublicos": 0,
                "linguagens": [],
                "temReadmePerfil": False,
                "diasDesdeUltimaAtividade": None,
                "estrelasTotais": 0,
                "repositoriosDestaque": [],
                "erro": (
                    "Usuário do GitHub não encontrado."
                    if status_perfil == 404
                    else "Não foi possível consultar o GitHub agora (limite de requisições ou instabilidade)."
                ),
            }

        ok_repos, _, repos_raw = _buscar_json_github(
            f"https://api.github.com/users/{usuario}/repos?per_page=100&sort=pushed",
            github_token=github_token,
            timeout_seconds=timeout_seconds,
        )
        ok_readme, _, _ = _buscar_json_github(
            f"https://api.github.com/repos/{usuario}/{usuario}",
            github_token=github_token,
            timeout_seconds=timeout_seconds,
        )

        lista_repos = [r for r in (repos_raw if ok_repos and isinstance(repos_raw, list) else []) if not r.get("fork")]
        agora = datetime.now(timezone.utc)

        contagem_linguagens: dict[str, int] = {}
        estrelas_totais = 0
        ultima_atividade: datetime | None = None

        for repo in lista_repos:
            lang = repo.get("language")
            if lang:
                contagem_linguagens[lang] = contagem_linguagens.get(lang, 0) + 1
            estrelas_totais += int(repo.get("stargazers_count") or 0)
            pushed_dt = _parse_iso_datetime(repo.get("pushed_at"))
            if pushed_dt and (ultima_atividade is None or pushed_dt > ultima_atividade):
                ultima_atividade = pushed_dt

        linguagens = [
            lang
            for lang, _ in sorted(contagem_linguagens.items(), key=lambda item: item[1], reverse=True)[:6]
        ]

        qualificados = [r for r in lista_repos if _repo_qualifica_como_projeto(r, agora)]
        qualificados.sort(
            key=lambda r: _parse_iso_datetime(r.get("pushed_at")) or datetime.min.replace(tzinfo=timezone.utc),
            reverse=True,
        )
        repos_destaque = [
            {
                "nome": r.get("name", ""),
                "descricao": r.get("description", ""),
                "url": r.get("html_url", ""),
                "linguagem": r.get("language"),
            }
            for r in qualificados[:5]
        ]

        dias_atividade = (
            js_round((agora - ultima_atividade).total_seconds() / 86400) if ultima_atividade is not None else None
        )

        return {
            "usuario": usuario,
            "encontrado": True,
            "totalRepositoriosPublicos": (
                perfil.get("public_repos", len(lista_repos)) if isinstance(perfil, dict) else len(lista_repos)
            ),
            "linguagens": linguagens,
            "temReadmePerfil": ok_readme,
            "diasDesdeUltimaAtividade": dias_atividade,
            "estrelasTotais": estrelas_totais,
            "repositoriosDestaque": repos_destaque,
        }
    except requests.RequestException:
        return {
            "usuario": usuario,
            "encontrado": False,
            "totalRepositoriosPublicos": 0,
            "linguagens": [],
            "temReadmePerfil": False,
            "diasDesdeUltimaAtividade": None,
            "estrelasTotais": 0,
            "repositoriosDestaque": [],
            "erro": "Não foi possível conectar ao GitHub agora.",
        }


def coletar_contexto_externo(
    candidato: dict[str, Any],
    textos_certificados: dict[str, str] | None = None,
    contexto_precalculado: dict[str, Any] | None = None,
    consultar_github: bool = True,
    *,
    github_token: str = "",
    timeout_seconds: int = 8,
) -> dict[str, Any]:
    """Collects GitHub analysis + certificate skills, honoring pre-supplied external context."""
    contexto: dict[str, Any] = dict(contexto_precalculado or {})

    if "github" not in contexto and consultar_github:
        url_github = obter_url_github(candidato)
        if url_github:
            contexto["github"] = analisar_github(
                url_github,
                github_token=github_token,
                timeout_seconds=timeout_seconds,
            )

    comp_por_cert = dict(contexto.get("competenciasPorCertificado") or {})
    for cert_id, texto in (textos_certificados or {}).items():
        if not texto:
            continue
        detectadas = detectar_competencias_em_texto(texto)
        if detectadas:
            comp_por_cert[str(cert_id)] = detectadas
    if comp_por_cert:
        contexto["competenciasPorCertificado"] = comp_por_cert

    return contexto
