"""Event spine: what the unified reconciliation layer finds when it reads the Paris and Lyon exports together.

Every figure is computed from data/; nothing is typed.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from brevane2.data import AS_OF, DATA, _csv, invoices, jobs


def _lyon_no_written_id() -> float:
    lb = pd.read_csv(DATA / "interventions/interventions_lyon.csv", sep=";", encoding="utf-8-sig", dtype=str)
    return 1.0 - float(lb["Matériel"].fillna("").str.upper().str.contains(r"EQ-\d{6}", regex=True).mean())


@lru_cache
def stats() -> dict:
    idf = _csv("interventions/interventions_idf.csv")
    sellsy = pd.read_csv(DATA / "crm/clients_idf_sellsy.csv", dtype=str)
    j = jobs()
    ly = j[j["site"].eq("Lyon")]
    keyed = (ly["keyed_in"] - ly["date"].dt.normalize()).dt.days
    b = j[(j["billable_ht"] > 0) & (j["date"] <= AS_OF)].copy()
    b["delay"] = (b["invoice_date"] - b["date"].dt.normalize()).dt.days
    par = b[b["site"].eq("Paris") & b["capture"].eq("app")]
    lyb = b[b["site"].eq("Lyon")]
    inv = j[j["billed"] & j["done"] & (j["billable_ht"] > 0)]
    agree = (inv["invoiced_ht"] - inv["billable_ht"]).abs().le(1.0)
    last12 = j[(j["date"] > AS_OF - pd.DateOffset(years=1)) & (j["date"] <= AS_OF)]
    return {
        "agree_rate": float(agree.mean()),
        "agree_n": int(len(inv)),
        "working_days_12m": int(last12["date"].dt.normalize().loc[last12["date"].dt.dayofweek < 5].nunique()),
        "paris_dup_rows": int(idf.duplicated().sum()),
        "sellsy_dup_siret": int(sellsy["siret"].dropna().duplicated().sum()),
        "lyon_keyed_median_days": float(keyed.median()),
        "lyon_keyed_p90_days": float(keyed.quantile(0.9)),
        "lyon_billed_rate": float(lyb["billed"].mean()),
        "paris_app_billed_rate": float(par["billed"].mean()),
        "lyon_invoice_delay_days": float(lyb["delay"].median()),
        "paris_app_invoice_delay_days": float(par["delay"].median()),
        "lyon_no_machine_id": _lyon_no_written_id(),
        "n_jobs": int(len(j)),
        "n_invoices": int(len(invoices())),
        "n_sources": sum(1 for p in DATA.rglob("*") if p.suffix in {".csv", ".jsonl"}),
    }
