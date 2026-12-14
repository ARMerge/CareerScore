"""Shared text, date, ID, and request helpers matching src/utils/*."""

from __future__ import annotations

import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from rest_framework.request import Request

_MESES_PT = [
    "jan",
    "fev",
    "mar",
    "abr",
    "mai",
    "jun",
    "jul",
    "ago",
    "set",
    "out",
    "nov",
    "dez",
]


def normalizar_texto(texto: str) -> str:
    """Remove diacritics and lowercase for accent-insensitive comparisons."""
    if not texto:
        return ""
    decomposed = unicodedata.normalize("NFD", str(texto))
    without_accents = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return without_accents.lower()


def separar_valores_lista(valor: str) -> list[str]:
    if not valor:
        return []
    return [item.strip() for item in valor.split(",") if item.strip()]


def gerar_id(prefixo: str = "id") -> str:
    return f"{prefixo}-{uuid.uuid4().hex[:12]}"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def formatar_data(valor: str | None) -> str:
    """Format 'YYYY-MM' as 'mmm/YYYY' or return 'YYYY' as-is."""
    if not valor:
        return "—"
    partes = str(valor).split("-")
    ano = partes[0]
    if len(partes) < 2 or not partes[1]:
        return ano
    try:
        mes_idx = int(partes[1]) - 1
        if 0 <= mes_idx < 12:
            return f"{_MESES_PT[mes_idx]}/{ano}"
    except ValueError:
        pass
    return str(valor)


def _para_ano_mes(valor: str) -> tuple[int, int] | None:
    texto = str(valor).strip()
    if re.fullmatch(r"\d{4}", texto):
        return int(texto), 6
    match = re.fullmatch(r"(\d{4})-(\d{2})", texto)
    if not match:
        return None
    ano = int(match.group(1))
    mes = int(match.group(2))
    if not (1 <= mes <= 12):
        return None
    return ano, mes


def calcular_duracao_meses(inicio: str | None, fim: str | None = None, referencia: datetime | None = None) -> int:
    if not inicio:
        return 0
    start = _para_ano_mes(inicio)
    if not start:
        return 0
    if fim:
        end = _para_ano_mes(fim)
        if not end:
            return 0
    else:
        agora = referencia or datetime.now(timezone.utc)
        end = (agora.year, agora.month)
    return max(0, (end[0] - start[0]) * 12 + (end[1] - start[1]))


def deduplicar_textos(valores: list[str]) -> list[str]:
    vistos: set[str] = set()
    resultado: list[str] = []
    for valor in valores:
        chave = normalizar_texto(valor.strip())
        if not chave or chave in vistos:
            continue
        vistos.add(chave)
        resultado.append(valor)
    return resultado


def get_client_id(request: Request) -> str:
    """Extract optional X-Client-Id header for anonymous multi-device scoping."""
    header = request.headers.get("X-Client-Id") or ""
    cleaned = header.strip()[:120]
    return cleaned


def js_round(value: float) -> int:
    """Match JavaScript Math.round() half-towards-positive-infinity behavior."""
    import math

    return math.floor(value + 0.5)


def safe_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def safe_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []
