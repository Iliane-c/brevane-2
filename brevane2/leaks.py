"""The leak radar: where money escapes between the van and the bank account.

Each function returns an actionable table computed from the raw exports, with an
estimated € value and the business rule it comes from.
"""

from __future__ import annotations

import pandas as pd

from brevane2.data import AS_OF, CONSUMABLE_FAMILIES, DATA, WARRANTY_MONTHS, catalog, contracts, equipment, jobs

CUTOFF_DAYS = 42  # "a report not invoiced six weeks after the call is never invoiced"
WARRANTY_CLAIM_DAYS = 60
WARRANTY_LABOR_ALLOWANCE = 65.0


def unbilled_jobs(as_of: pd.Timestamp = AS_OF) -> pd.DataFrame:
    """Finished, billable visits with no invoice. Still recoverable if younger than 6 weeks."""
    j = jobs()
    u = j[(j["billable_ht"] > 0) & ~j["billed"] & (j["date"] <= as_of)].copy()
    u["age_days"] = (as_of - u["date"]).dt.days
    u["status"] = u["age_days"].le(CUTOFF_DAYS).map({True: "recoverable", False: "lost (6-week rule)"})
    u["days_left"] = (CUTOFF_DAYS - u["age_days"]).clip(lower=0)
    return u.sort_values(["status", "billable_ht"], ascending=[False, False])


def wrongly_billed(as_of: pd.Timestamp = AS_OF) -> pd.DataFrame:
    """Visits invoiced although the customer's contract covers them -> disputes, delayed cash."""
    j = jobs()
    m = j["done"] & j["tier"].notna() & j["billable_ht"].eq(0) & j["billed"] & j["type"].isin(
        ["repair", "return", "leak_check"])
    return j[m & (j["date"] <= as_of)].sort_values("invoiced_ht", ascending=False)


def contract_renewals(as_of: pd.Timestamp = AS_OF, horizon_days: int = 90) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Express-renewal contracts end unless the customer signs a proposal.

    Returns (due: active contracts reaching their anniversary within the horizon,
             lapsed: contracts that already ended without renewal -> win-back list).
    """
    ct = contracts().copy()
    last = ct["dernier_renouvellement"].fillna(ct["date_debut"])
    ct["anniversary"] = last + pd.DateOffset(years=1)
    while (m := ct["statut"].eq("actif") & (ct["anniversary"] < as_of)).any():
        ct.loc[m, "anniversary"] = ct.loc[m, "anniversary"] + pd.DateOffset(years=1)
    due = ct[ct["statut"].eq("actif") & ct["reconduction"].eq("expresse")
             & ct["anniversary"].between(as_of, as_of + pd.Timedelta(days=horizon_days))].copy()
    due["days_left"] = (due["anniversary"] - as_of).dt.days
    lapsed = ct[ct["statut"].eq("échu non renouvelé")].copy()
    lapsed["ended"] = lapsed["date_fin"]
    return due.sort_values("anniversary"), lapsed.sort_values("ended", ascending=False)


def warranty_opportunities(as_of: pd.Timestamp = AS_OF) -> pd.DataFrame:
    """Non-consumable manufacturer parts replaced on equipment still under warranty.

    Paris only: Lyon paper slips describe machines in free text, so the commissioning date is unknown —
    exactly what voice capture with an equipment ID fixes.
    """
    pu = pd.read_csv(DATA / "interventions/pieces_utilisees.csv")
    cat = catalog()[["ref", "famille", "marque", "prix_achat_ht"]]
    eq = equipment()[["equipement_id", "marque", "date_mise_en_service"]].rename(columns={"marque": "eq_brand"})
    j = jobs()[["job_id", "site", "date", "equipment_id", "client"]]
    w = (pu.merge(j, left_on="intervention_id", right_on="job_id").merge(cat, left_on="ref_piece", right_on="ref")
         .merge(eq, left_on="equipment_id", right_on="equipement_id"))
    w = w[~w["famille"].isin(CONSUMABLE_FAMILIES) & w["marque"].eq(w["eq_brand"])]
    months = w["eq_brand"].map(WARRANTY_MONTHS)
    age_months = (w["date"] - w["date_mise_en_service"]).dt.days / 30.44
    w = w[age_months.le(months) & w["date"].le(as_of)].copy()
    w["claim_value"] = (w["prix_achat_ht"] * w["quantite"] + WARRANTY_LABOR_ALLOWANCE).round(2)
    w["deadline"] = w["date"] + pd.Timedelta(days=WARRANTY_CLAIM_DAYS)
    claims = pd.read_csv(DATA / "stock/garanties_constructeur.csv")
    w["claimed"] = w["job_id"].isin(set(claims["intervention_id"]))
    w["status"] = "claimed"
    w.loc[~w["claimed"] & (w["deadline"] >= as_of), "status"] = "claim now"
    w.loc[~w["claimed"] & (w["deadline"] < as_of), "status"] = "lost (60-day rule)"
    return w.sort_values("deadline", ascending=False)


def capture_effect() -> pd.DataFrame:
    """Billing rate and invoice delay by capture channel: the proof that capture fixes the leak."""
    j = jobs()
    b = j[(j["billable_ht"] > 0) & (j["date"] <= AS_OF)].copy()
    b["delay_days"] = (b["invoice_date"] - b["date"]).dt.days
    b["channel"] = b["site"] + " · " + b["capture"].map({"app": "mobile app", "paper": "paper slip"})
    return b.groupby("channel").agg(
        jobs=("job_id", "size"), billed_rate=("billed", "mean"),
        median_invoice_delay_days=("delay_days", "median"), unbilled_eur=("billable_ht", lambda s: s[~b.loc[s.index, "billed"]].sum()),
    ).round(3)


def monday_brief(as_of: pd.Timestamp = AS_OF) -> dict:
    """Marion: 'Tell me where we lose money, with a number, and what to do on Monday.'"""
    u = unbilled_jobs(as_of)
    wb = wrongly_billed(as_of)
    due, lapsed = contract_renewals(as_of)
    w = warranty_opportunities(as_of)
    last12 = as_of - pd.DateOffset(years=1)
    return {
        "unbilled_recoverable_eur": float(u.loc[u["status"].eq("recoverable"), "billable_ht"].sum()),
        "unbilled_recoverable_jobs": int(u["status"].eq("recoverable").sum()),
        "unbilled_lost_12m_eur": float(u.loc[u["status"].ne("recoverable") & (u["date"] >= last12), "billable_ht"].sum()),
        "unbilled_lost_24m_eur": float(u.loc[u["status"].ne("recoverable"), "billable_ht"].sum()),
        "wrongly_billed_eur": float(wb["invoiced_ht"].sum()),
        "wrongly_billed_jobs": int(len(wb)),
        "renewals_due_eur": float(due["prix_annuel_ht"].sum()),
        "renewals_due": int(len(due)),
        "lapsed_12m_eur": float(lapsed.loc[lapsed["ended"] >= last12, "prix_annuel_ht"].sum()),
        "lapsed_12m": int((lapsed["ended"] >= last12).sum()),
        "warranty_claim_now_eur": float(w.loc[w["status"].eq("claim now"), "claim_value"].sum()),
        "warranty_lost_eur": float(w.loc[w["status"].eq("lost (60-day rule)"), "claim_value"].sum()),
        "warranty_claimed_eur": float(w.loc[w["status"].eq("claimed"), "claim_value"].sum()),
    }
