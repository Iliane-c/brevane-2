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
    q["bucket"] = pd.cut(q["delay"], [-1, 2, 7, 14, 30, 10_000], labels=["0-2 j", "3-7 j", "8-14 j", "15-30 j", "> 30 j"])
    q = q.dropna(subset=["bucket"])
    acc = q.groupby("bucket", observed=True)["statut"].apply(lambda s: (s == "accepte").mean())
    best = acc.iloc[0]
    slow = q[q["bucket"] != "0-2 j"]
    extra = ((best - slow["bucket"].map(acc).astype(float)) * q["amt"].median()).sum()
    years = (fr_date(q["date_demande"]).max() - fr_date(q["date_demande"]).min()).days / 365.25
    table = acc.rename("taux d'acceptation").reset_index().rename(columns={"bucket": "délai d'envoi"})
    return float(extra / years), table


@lru_cache
def catalog() -> list[Workflow]:
    b = leaks.monday_brief(AS_OF)
    g = fgas.summary(AS_OF)
    qgain, qt = quote_speed_gain()
    acc_fast, acc_slow = qt.iloc[0, 1], qt.iloc[2, 1]
    return [
        Workflow("fgas", "🧪", "Machine ≥ 5 t éq. CO₂ en retard de contrôle + un technicien passe dans la ville cette semaine",
                 "Message de conformité au client + créneau inséré dans la tournée + registre F-gas rempli",
                 "Planificateur valide le créneau", g["revenue_per_year_ht"], "revenue",
                 f"{g['overdue_out_of_contract']} machines, {g['clients_out_of_contract']} clients hors contrat en retard"),
        Workflow("invoice", "💶", "Le technicien dicte « j'ai fini » dans la camionnette",
                 "Facture brouillon J+0 selon contrat + grille 2026 (plus de bon papier perdu)",
                 "Facturation valide le brouillon", b["unbilled_lost_12m_eur"], "revenue",
                 "interventions facturables jamais facturées sur 12 mois (règle des 6 semaines)"),
        Workflow("renewal", "📝", "Contrat à reconduction expresse à J-60 de l'échéance",
                 "Proposition de renouvellement pré-rédigée envoyée au client",
                 "Gestionnaire contrats valide l'envoi", b["lapsed_12m_eur"], "revenue",
                 f"{b['lapsed_12m']} contrats arrêtés faute de proposition sur 12 mois"),
        Workflow("quote", "⚡", "La dictée contient « devis », « à remplacer », « trop vieux »…",
                 "Demande de devis transmise à l'ADV le jour même, pré-remplie (machine, équivalent, pose)",
                 "ADV valide le devis", qgain, "revenue",
                 f"devis envoyé sous 2 j accepté à {acc_fast:.0%} contre {acc_slow:.0%} à 8-14 j"),
        Workflow("warranty", "🛡️", "Pièce fabricant changée sur une machine encore sous garantie",
                 "Demande de garantie pré-remplie (n° série, mise en service) avant 60 jours",
                 "Acheteuse valide la demande", b["warranty_lost_eur"] / 2, "revenue",
                 "garanties perdues par dépassement du délai de 60 jours (moyenne annuelle)"),
        Workflow("dispute", "🧯", "Facture d'intervention pour un client dont le contrat couvre l'acte",
                 "Facture bloquée avant envoi (anti-litige « je suis sous contrat »)",
                 "Facturation confirme", b["wrongly_billed_eur"] / 2, "cash",
                 "factures émises à tort (moyenne annuelle) qui bloquent l'encaissement"),
    ]


def total_gain() -> float:
    return sum(w.gain_eur_year for w in catalog() if w.gain_kind == "revenue")


def triggered_by_report(res: dict, *, client: str, equipment_id: str | None) -> list[dict]:
    """Which workflows a single field report fires, with the € each one brings."""
    out = [{"wf": "invoice", "label": "Facture émise J+0", "eur": res["total_ht"]}]
    for w in res["warranty"]:
        out.append({"wf": "warranty", "label": f"Garantie {w['manufacturer']} réclamée", "eur": w["claim_eur"]})
    if res["quote"]:
        out.append({"wf": "quote", "label": "Devis lancé le jour même", "eur": 0.0})
    ob = fgas.obligations()
    mine = ob[ob["client_ref"].eq(client) & ob["overdue"] & ~ob["under_contract"]]
    if len(mine):
        out.append({"wf": "fgas", "label": f"Contrôle F-gas obligatoire à faire sur place ({len(mine)} machine(s))",
                    "eur": float(mine["price_ht"].sum())})
    due, _ = leaks.contract_renewals()
    c = due[due["client_ref"].eq(client)]
    if len(c):
        out.append({"wf": "renewal", "label": f"Renouvellement de contrat proposé (échéance {c.iloc[0]['anniversary']:%d/%m})",
                    "eur": float(c.iloc[0]["prix_annuel_ht"])})
    return out


SAFEGUARD_TARGET_EUR = facts.safeguard_target()  # parsed from CR CODIR 2026-11-19
MONTHS = ["janv. 2027", "févr. 2027", "mars 2027", "avr. 2027", "mai 2027", "juin 2027"]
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
    "invoice": "100 % : le travail est fait, les pièces déjà payées",
    "fgas": "100 % : main-d'œuvre seule, technicien déjà sur place",
    "quote": "marge après achats des comptes 2025",
    "renewal": "marge après achats des comptes 2025",
    "warranty": "100 % : avoir du fabricant",
}
LABEL = {"invoice": "Interventions faites, jamais facturées", "fgas": "Contrôles F-gas obligatoires",
         "quote": "Devis envoyés le jour même", "renewal": "Contrats sauvés par la relance J-60",
         "warranty": "Garanties réclamées à temps"}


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
        {"label": "Factures encore dans la règle des 6 semaines", "eur": b["unbilled_recoverable_eur"],
         "note": f"{b['unbilled_recoverable_jobs']} interventions"},
        {"label": "Factures contestées débloquées", "eur": b["wrongly_billed_eur"],
         "note": f"{b['wrongly_billed_jobs']} litiges « je suis sous contrat »"},
        {"label": "Lyon facturé comme Paris", "eur": lyon_ca / 365 * days,
         "note": f"{days:.0f} jours plus tôt sur {lyon_ca / 1e6:.2f} M€ de CA annuel".replace(".", ",")},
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
