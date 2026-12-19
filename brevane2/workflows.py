"""AI-native Brévane: events trigger money-making workflows; a human approves; everything is logged.

Each workflow's yearly gain is computed from the data room (no hand-typed numbers).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import pandas as pd

from brevane2 import facts, fgas, leaks
from brevane2.data import AS_OF, DATA, fr_date


@dataclass
class Workflow:
    key: str
    icon: str
    trigger: str
    actions: str
    human_check: str
    gain_eur_year: float
    gain_kind: str  # "revenue" | "cash"
    evidence: str


@lru_cache
def quote_speed_gain() -> tuple[float, pd.DataFrame]:
    """Extra signed revenue per year if every quote born from a field visit left within 2 days.

    Conservative: only quotes with origine == 'intervention' (the ones voice capture speeds up), valued at the
    median quote amount so a few large installations don't drive the estimate.
    """
    q = pd.read_csv(DATA / "commerce/devis.csv")
    q = q[q["origine"].eq("intervention")].copy()
    q["delay"] = (fr_date(q["date_envoi"]) - fr_date(q["date_demande"])).dt.days
    q["amt"] = pd.to_numeric(q["montant_ht"], errors="coerce")
    q["bucket"] = pd.cut(q["delay"], [-1, 2, 7, 14, 30, 10_000], labels=["0-2 d", "3-7 d", "8-14 d", "15-30 d", "> 30 d"])
    q = q.dropna(subset=["bucket"])
    acc = q.groupby("bucket", observed=True)["statut"].apply(lambda s: (s == "accepte").mean())
    best = acc.iloc[0]
    slow = q[q["bucket"] != "0-2 d"]
    extra = ((best - slow["bucket"].map(acc).astype(float)) * q["amt"].median()).sum()
    years = (fr_date(q["date_demande"]).max() - fr_date(q["date_demande"]).min()).days / 365.25
    table = acc.rename("acceptance rate").reset_index().rename(columns={"bucket": "time to send"})
    return float(extra / years), table


@lru_cache
def catalog() -> list[Workflow]:
    b = leaks.monday_brief(AS_OF)
    g = fgas.summary(AS_OF)
    qgain, qt = quote_speed_gain()
    acc_fast, acc_slow = qt.iloc[0, 1], qt.iloc[2, 1]
    return [
        Workflow("fgas", "🧪", "Machine ≥ 5 t CO₂e overdue for its leak check, and a technician is in town this week",
                 "Compliance message to the customer, slot added to the round, F-gas register filled in",
                 "Scheduler approves the slot", g["revenue_per_year_ht"], "revenue",
                 f"{g['overdue_out_of_contract']} machines, {g['clients_out_of_contract']} overdue customers without contract"),
        Workflow("invoice", "💶", "The technician says \"done\" in the van",
                 "Same-day draft invoice from the contract and the 2026 price list (no more lost paper slips)",
                 "Billing approves the draft", b["unbilled_lost_12m_eur"], "revenue",
                 "billable jobs never invoiced over 12 months (6-week rule)"),
        Workflow("renewal", "📝", "Express-renewal contract 60 days before its end date",
                 "Pre-written renewal offer sent to the customer",
                 "Contracts desk approves the offer", b["lapsed_12m_eur"], "revenue",
                 f"{b['lapsed_12m']} contracts lapsed with no offer sent over 12 months"),
        Workflow("quote", "⚡", "The dictation mentions a quote, a replacement, an old machine",
                 "Quote request sent to sales admin the same day, pre-filled (machine, equivalent, installation)",
                 "Sales admin approves the quote", qgain, "revenue",
                 f"quotes sent within 2 days accepted {acc_fast:.0%} vs {acc_slow:.0%} at 8-14 days"),
        Workflow("warranty", "🛡️", "Manufacturer part replaced on a machine still under warranty",
                 "Pre-filled warranty claim (serial number, start date) within 60 days",
                 "Purchasing approves the claim", b["warranty_lost_eur"] / 2, "revenue",
                 "warranties lost past the 60-day limit (yearly average)"),
        Workflow("dispute", "🧯", "Job invoice for a customer whose contract covers the work",
                 "Invoice stopped before sending (\"I am under contract\" disputes)",
                 "Billing confirms", b["wrongly_billed_eur"] / 2, "cash",
                 "invoices issued by mistake (yearly average) that block payment"),
    ]


def total_gain() -> float:
    return sum(w.gain_eur_year for w in catalog() if w.gain_kind == "revenue")


def triggered_by_report(res: dict, *, client: str, equipment_id: str | None) -> list[dict]:
    """Which workflows a single field report fires, with the € each one brings."""
    out = [{"wf": "invoice", "label": "Invoice drafted same day", "eur": res["total_ht"]}]
    for w in res["warranty"]:
        out.append({"wf": "warranty", "label": f"{w['manufacturer']} warranty claimed", "eur": w["claim_eur"]})
    if res["quote"]:
        out.append({"wf": "quote", "label": "Quote started the same day", "eur": 0.0})
    ob = fgas.obligations()
    mine = ob[ob["client_ref"].eq(client) & ob["overdue"] & ~ob["under_contract"]]
    if len(mine):
        out.append({"wf": "fgas", "label": f"Mandatory F-gas check to do on site ({len(mine)} machine(s))",
                    "eur": float(mine["price_ht"].sum())})
    due, _ = leaks.contract_renewals()
    c = due[due["client_ref"].eq(client)]
    if len(c):
        out.append({"wf": "renewal", "label": f"Contract renewal offered (ends {c.iloc[0]['anniversary']:%d/%m})",
                    "eur": float(c.iloc[0]["prix_annuel_ht"])})
    return out


SAFEGUARD_TARGET_EUR = facts.safeguard_target()  # parsed from CR CODIR 2026-11-19
MONTHS = ["Jan 2027", "Feb 2027", "Mar 2027", "Apr 2027", "May 2027", "Jun 2027"]
RAMP = [0.25, 0.5, 0.75, 1.0, 1.0, 1.0]  # adoption ramp-up, from the first week of January


def cash_plan(realization: dict[str, float]) -> pd.DataFrame:
    """Monthly cash for H1 2027 per workflow = yearly gain / 12 x adoption ramp x realization rate.

    Plus the one-off recovery in January of the invoices still inside the 6-week rule today.
    """
    rows = []
    for w in catalog():
        rate = realization.get(w.key, 1.0)
        for m, ramp in zip(MONTHS, RAMP):
            rows.append({"mois": m, "workflow": w.key, "icon": w.icon, "eur": w.gain_eur_year / 12 * ramp * rate})
    one_off = leaks.monday_brief(AS_OF)["unbilled_recoverable_eur"]
    rows.append({"mois": MONTHS[0], "workflow": "rattrapage", "icon": "💶", "eur": one_off})
    return pd.DataFrame(rows)


def yearly_run_rate(realization: dict[str, float]) -> float:
    return sum(w.gain_eur_year * realization.get(w.key, 1.0) for w in catalog())


# ------------------------------------------------------------------ what lands in Brévane's P&L, cash and capacity
MARGIN_NOTE = {
    "invoice": "100%: the work is done, the parts already paid for",
    "fgas": "100%: labour only, technician already on site",
    "quote": "margin after purchases, 2025 accounts",
    "renewal": "margin after purchases, 2025 accounts",
    "warranty": "100%: manufacturer credit note",
}
LABEL = {"invoice": "Jobs done, never invoiced", "fgas": "Mandatory F-gas checks",
         "quote": "Quotes sent the same day", "renewal": "Contracts saved by the 60-day reminder",
         "warranty": "Warranties claimed in time"}


def gross_margin(year: str = "2025") -> float:
    """1 - purchases / revenue, from the DAF's simplified accounts. Salaries are fixed (no hiring, no firing)."""
    a = facts.accounts()
    return 1 - a["Achats consommés (matériel, pièces, sous-traitance)"][year] / a["Chiffre d'affaires"][year]


def pnl(realization: dict[str, float]) -> pd.DataFrame:
    """Yearly net-result impact per lever = revenue x realization x margin."""
    gm = gross_margin()
    margin = {"invoice": 1.0, "fgas": 1.0, "quote": gm, "renewal": gm, "warranty": 1.0}
    rows = []
    for w in catalog():
        if w.key not in margin:
            continue  # disputes bring cash, not result
        r = realization.get(w.key, 1.0)
        rows.append({"key": w.key, "label": LABEL[w.key], "revenue": w.gain_eur_year, "realization": r,
                     "margin": margin[w.key], "result": w.gain_eur_year * r * margin[w.key], "note": MARGIN_NOTE[w.key]})
    return pd.DataFrame(rows).sort_values("result", ascending=False)


def cash_one_off() -> pd.DataFrame:
    """Cash that comes in once, in H1 2027."""
    from brevane2 import spine
    from brevane2.data import invoices
    b = leaks.monday_brief(AS_OF)
    sp = spine.stats()
    inv = invoices()
    lyon_ca = float(inv[(inv["site"].eq("Lyon")) & (inv["date"] > AS_OF - pd.DateOffset(years=1)) & (inv["date"] <= AS_OF)]["amount_ht"].sum())
    days = sp["lyon_invoice_delay_days"] - sp["paris_app_invoice_delay_days"]
    return pd.DataFrame([
        {"label": "Invoices still within the 6-week rule", "eur": b["unbilled_recoverable_eur"],
         "note": f"{b['unbilled_recoverable_jobs']} jobs"},
        {"label": "Disputed invoices unblocked", "eur": b["wrongly_billed_eur"],
         "note": f"{b['wrongly_billed_jobs']} \"I am under contract\" disputes"},
        {"label": "Lyon invoiced as fast as Paris", "eur": lyon_ca / 365 * days,
         "note": f"{days:.0f} days earlier on €{lyon_ca / 1e6:.2f}M of yearly revenue"},
    ])


def capacity(fgas_accept: float) -> dict:
    """Technician hours freed by first-visit fixes vs hours needed for the F-gas checks."""
    from brevane2 import truck
    from brevane2.data import jobs
    rc = truck.returns_cost()
    j = jobs()
    y = j[(j["date"] > AS_OF - pd.DateOffset(years=1)) & (j["date"] <= AS_OF) & j["done"]]
    check_min = float(y.loc[y["type"].eq("leak_check"), "minutes"].median())
    need = fgas.summary(AS_OF)["overdue_out_of_contract"] * fgas_accept * check_min / 60
    return {"freed_h": rc["hours_freed"], "fte": rc["fte_freed"], "fgas_h": need, "check_min": check_min,
            "left_h": rc["hours_freed"] - need}
