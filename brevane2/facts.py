"""Figures quoted from the data room documents (parsed, never retyped)."""

from __future__ import annotations

import re
from functools import lru_cache

from brevane2.data import DATA


def _k(cell: str) -> float:
    return float(cell.replace("*", "").replace("−", "-").replace(" ", "").replace("\u202f", "")) * 1000


@lru_cache
def accounts() -> dict[str, dict[str, float]]:
    """{'Résultat net': {'2024': -180000.0, '2025': ..., '2026 (prév.)': ...}, ...} from the DAF's simplified accounts."""
    md = (DATA / "documents/comptes_simplifies_2024-2026.md").read_text(encoding="utf-8")
    table = md.split("\n\n|", 1)[1].split("\n\n", 1)[0]  # first markdown table only
    rows = [r.strip().strip("|").split("|") for r in ("|" + table).splitlines() if r.startswith("|")]
    years = [c.strip() for c in rows[0][1:]]
    out = {}
    for r in rows[2:]:
        label = r[0].replace("*", "").strip()
        out[label] = {y: _k(c.strip()) for y, c in zip(years, r[1:])}
    return out


def net_result(year: str = "2025") -> float:
    return accounts()["Résultat net"][year]


@lru_cache
def safeguard_target() -> float:
    """CODIR 19/11: 'environ **1 M€ de résultat par an** de mieux'."""
    md = (DATA / "documents/cr_codir_2026-11-19.md").read_text(encoding="utf-8")
    m = re.search(r"environ \*\*([\d,]+) M€", md)
    return float(m.group(1).replace(",", ".")) * 1_000_000


@lru_cache
def capex_limit() -> float:
    """Procédure de sauvegarde: 'Aucun investissement au-delà de 10 k€ sans son accord.'"""
    md = (DATA / "documents/procedure_sauvegarde_2026-10.md").read_text(encoding="utf-8")
    m = re.search(r"investissement au-delà de ([\d ]+) k€", md)
    return float(m.group(1).replace(" ", "")) * 1000


def revenue(year: str) -> float:
    return accounts()["Chiffre d'affaires"][year]
