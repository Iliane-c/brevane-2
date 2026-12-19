"""F-gas radar: legal leak-check obligations turned into a revenue line and a compliance shield.

Rules from data/documents/memo_fluides_frigorigenes_2026.md (EU Regulation 2024/573):
tCO2e = charge_kg x GWP / 1000; >= 5 t -> leak check every 12 months; >= 50 t -> every 6 months.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from brevane2.data import AS_OF, DATA, RATES, contracts, equipment, fr_date

GWP = {"R404A": 3922, "R134a": 1430, "R452A": 2140, "R449A": 1397, "R290": 3, "R744": 1}
HIGH_GWP_SERVICE_BAN = 2500  # virgin refrigerant with GWP > 2500 banned for servicing since 2025


def installed_base() -> pd.DataFrame:
    p = equipment().copy()
    p["charge_kg"] = pd.to_numeric(p["charge_kg"].astype(str).str.replace(",", "."), errors="coerce")
    p["site"] = np.where(p["agence"].eq("Vénissieux"), "Lyon", "Paris")
    # Lyon: a third of charges are missing. Estimate from the median charge of the same type + brand (flagged).
    med = p.groupby(["type", "fluide"])["charge_kg"].median()
    est = p.set_index(["type", "fluide"]).index.map(med.to_dict().get)
    p["charge_estimated"] = p["charge_kg"].isna() & pd.notna(est)
    p["charge_used"] = p["charge_kg"].fillna(pd.Series(est, index=p.index))
    p["gwp"] = p["fluide"].map(GWP)
    p["tco2e"] = (p["charge_used"] * p["gwp"] / 1000).round(2)
    p["last_check"] = fr_date(p["dernier_controle_etancheite"])
    active = set(contracts().query("statut == 'actif'")["contrat_id"])
    p["under_contract"] = p["contrat_id"].isin(active)
    return p


def obligations(as_of: pd.Timestamp = AS_OF) -> pd.DataFrame:
    p = installed_base()
    s = p[p["tco2e"] >= 5].copy()
    s["interval_months"] = np.where(s["tco2e"] >= 50, 6, 12)
    s["next_due"] = s["last_check"] + pd.to_timedelta(s["interval_months"] * 30.44, unit="D")
    s["overdue"] = s["next_due"].isna() | (s["next_due"] < as_of)
    s["months_late"] = ((as_of - s["next_due"]).dt.days / 30.44).clip(lower=0).round(1)
    s["price_ht"] = s["site"].map(lambda x: RATES[x]["leak_check"])
    s["opportunity"] = np.where(s["under_contract"], "contract: we owe this check", "sell: out-of-contract check")
    s["high_gwp_ban"] = s["gwp"] > HIGH_GWP_SERVICE_BAN
    return s


def clients_to_call(as_of: pd.Timestamp = AS_OF) -> pd.DataFrame:
    """Out-of-contract customers with overdue legal checks, one row per customer."""
    s = obligations(as_of)
    s = s[s["overdue"] & ~s["under_contract"]]
    g = s.groupby(["client_ref", "site"]).agg(
        machines=("equipement_id", "size"), tco2e=("tco2e", "sum"), revenue_ht=("price_ht", "sum"),
        worst_late_months=("months_late", "max"), r404a=("fluide", lambda f: int((f == "R404A").sum())),
        estimated=("charge_estimated", "any"),
    ).reset_index()
    names = _client_names()
    g["client"] = g["client_ref"].map(names).fillna(g["client_ref"])
    return g.sort_values(["tco2e"], ascending=False)


def _client_names() -> dict:
    idf = pd.read_csv(DATA / "crm/clients_idf_sellsy.csv", usecols=["id_client", "raison_sociale", "ville"])
    ly = pd.read_csv(DATA / "crm/clients_lyon_ebp.csv", sep=";", encoding="utf-8-sig", dtype=str, usecols=["Code", "Nom", "Ville"])
    d = dict(zip(idf["id_client"], idf["raison_sociale"] + " (" + idf["ville"].astype(str) + ")"))
    d.update(dict(zip(ly["Code"], ly["Nom"].astype(str) + " (" + ly["Ville"].astype(str) + ")")))
    return d


def route_fits(as_of_week: str = "2026-12-01") -> pd.DataFrame:
    """Slot overdue checks into technicians' existing rounds: same city as a job already planned this week.

    Zero hiring: the van is already going there.
    """
    plan = pd.read_csv(DATA / "interventions/interventions_planifiees.csv")
    idf = pd.read_csv(DATA / "crm/clients_idf_sellsy.csv", usecols=["id_client", "ville"]).rename(
        columns={"id_client": "client_ref"})
    ly = pd.read_csv(DATA / "crm/clients_lyon_ebp.csv", sep=";", encoding="utf-8-sig", dtype=str,
                     usecols=["Code", "Ville"]).rename(columns={"Code": "client_ref", "Ville": "ville"})
    city = pd.concat([idf, ly]).drop_duplicates("client_ref").set_index("client_ref")["ville"].astype(str).str.upper()
    plan["ville"] = plan["client_ref"].map(city)
    c = clients_to_call()
    c["ville"] = c["client_ref"].map(city)
    fits = c.merge(plan[["date_prevue", "creneau_prevu", "technicien", "client_nom", "ville", "agence"]], on="ville")
    fits = fits.sort_values(["tco2e", "date_prevue"], ascending=[False, True]).drop_duplicates("client_ref")
    return fits.rename(columns={"client_nom": "already_visiting"})


def summary(as_of: pd.Timestamp = AS_OF) -> dict:
    s = obligations(as_of)
    p = installed_base()
    out = s[~s["under_contract"]]
    return {
        "machines_subject": int(len(s)),
        "overdue_out_of_contract": int(out["overdue"].sum()),
        "clients_out_of_contract": int(out.loc[out["overdue"], "client_ref"].nunique()),
        "revenue_per_year_ht": float(out.loc[out["overdue"], "price_ht"].sum() * 1),
        "overdue_under_contract": int((s["under_contract"] & s["overdue"]).sum()),
        "r404a_machines": int((p["fluide"] == "R404A").sum()),
        "lyon_missing_charge_pct": float(p.loc[p["site"].eq("Lyon"), "charge_kg"].isna().mean()),
        "estimated_charges": int(s["charge_estimated"].sum()),
    }
