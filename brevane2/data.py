"""Load and normalize Paris (Sellsy/Sage/app) and Lyon (EBP/paper) exports into one model.

Everything is computed from the raw files in data/ — nothing is hardcoded.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
AS_OF = pd.Timestamp("2026-12-01")  # export date of the data room

CONSUMABLE_FAMILIES = {"FLUID", "FILTR", "JOINT", "SONDE", "THERM", "CONTA", "CONDO"}
WARRANTY_MONTHS = {"Polarys": 24, "Glacéo": 24, "Vulcane": 24, "Frigonord": 12, "Thermaline": 12, "Inoxa": 12, "Kalda": 12}
RATES = {  # 2026 rate card (data/documents/grille_tarifaire_2026.md)
    "Paris": {"travel": 79.0, "hour": 92.0, "leak_check": 145.0},
    "Lyon": {"travel": 69.0, "hour": 86.0, "leak_check": 135.0},
}
TYPE_IDF = {"depannage": "repair", "revisite": "return", "controle_etancheite": "leak_check",
            "preventive": "preventive", "installation": "installation", "visite_devis": "quote_visit"}
TYPE_LY = {"DEP": "repair", "RETOUR": "return", "CTRL FLUIDE": "leak_check", "PREV": "preventive",
           "INSTAL": "installation", "VISITE": "quote_visit"}


def fr_num(s: pd.Series) -> pd.Series:
    """'1 140,00' -> 1140.0 (French thousands spaces and decimal commas)."""
    clean = s.astype(str).str.replace("\u202f", "", regex=False).str.replace("\xa0", "", regex=False)
    clean = clean.str.replace(" ", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(clean, errors="coerce")


def fr_date(s: pd.Series) -> pd.Series:
    """ISO when possible, else French day-first (handles dd/mm/yyyy and dd/mm/yy)."""
    iso = pd.to_datetime(s, errors="coerce", format="ISO8601")
    if iso.notna().mean() >= 0.9:
        return iso
    return pd.to_datetime(s, errors="coerce", dayfirst=True, format="mixed")


def lyon_minutes(s: pd.Series) -> pd.Series:
    """Lyon 'Durée' is '0h34', '1h16' or plain minutes."""
    def one(v):
        v = str(v).strip().lower()
        m = re.fullmatch(r"(\d+)\s*h\s*(\d*)", v)
        if m:
            return int(m.group(1)) * 60 + int(m.group(2) or 0)
        try:
            return float(v.replace(",", "."))
        except ValueError:
            return np.nan
    return s.map(one)


def _csv(path: str, lyon: bool = False) -> pd.DataFrame:
    if lyon:
        return pd.read_csv(DATA / path, sep=";", encoding="utf-8-sig", dtype=str)
    return pd.read_csv(DATA / path, encoding="utf-8-sig", low_memory=False)


@lru_cache
def catalog() -> pd.DataFrame:
    return _csv("stock/catalogue_pieces.csv")


@lru_cache
def contracts() -> pd.DataFrame:
    ct = _csv("contrats/contrats_maintenance.csv")
    ct["date_debut"] = fr_date(ct["date_debut"])
    ct["date_fin"] = fr_date(ct["date_fin"])
    ct["dernier_renouvellement"] = fr_date(ct["dernier_renouvellement"])
    ct["site"] = np.where(ct["client_ref"].astype(str).str.startswith("411LY"), "Lyon", "Paris")
    return ct


@lru_cache
def equipment() -> pd.DataFrame:
    p = _csv("parc/parc_equipements.csv")
    p["date_mise_en_service"] = fr_date(p["date_mise_en_service"])
    return p


@lru_cache
def invoices() -> pd.DataFrame:
    fi = _csv("finance/factures_idf_sage.csv")
    paris = pd.DataFrame({
        "site": "Paris", "invoice": fi["numero"], "date": fr_date(fi["date_facture"]),
        "client": fi["client_ref"], "nature": fi["nature"].str.lower(), "job_id": fi["intervention_id"],
        "amount_ht": pd.to_numeric(fi["montant_ht"], errors="coerce"),
        "due": fr_date(fi["date_echeance"]), "paid": fr_date(fi["date_reglement"]),
    })
    fl = _csv("finance/factures_lyon_ebp.csv", lyon=True)
    lyon = pd.DataFrame({
        "site": "Lyon", "invoice": fl["N° pièce"], "date": fr_date(fl["Date"]),
        "client": fl["Code client"], "nature": fl["Nature"].str.lower(), "job_id": fl["Réf. bon"],
        "amount_ht": fr_num(fl["Total HT"]), "due": fr_date(fl["Echéance"]), "paid": fr_date(fl["Réglée le"]),
    })
    return pd.concat([paris, lyon], ignore_index=True)


def _contract_on(jobs: pd.DataFrame) -> pd.Series:
    """Contract tier covering a job: Paris by contrat_id, Lyon by client contract active on the job date."""
    ct = contracts()
    tier_by_id = ct.set_index("contrat_id")["formule"]
    tier = jobs["contract_id"].map(tier_by_id)
    ly = jobs["site"].eq("Lyon")
    if ly.any():
        c = ct[ct["site"].eq("Lyon")][["client_ref", "formule", "date_debut", "date_fin"]]
        m = jobs.loc[ly, ["job_id", "client", "date"]].merge(c, left_on="client", right_on="client_ref", how="left")
        ok = (m["date_debut"] <= m["date"]) & (m["date_fin"].isna() | (m["date"] <= m["date_fin"]))
        best = m[ok].drop_duplicates("job_id").set_index("job_id")["formule"]
        tier.loc[ly] = jobs.loc[ly, "job_id"].map(best)
    return tier


@lru_cache
def jobs() -> pd.DataFrame:
    """One row per field visit, Paris + Lyon, with contract tier, parts and invoice link."""
    idf = _csv("interventions/interventions_idf.csv").drop_duplicates()  # export repeats some rows verbatim
    paris = pd.DataFrame({
        "site": "Paris", "job_id": idf["intervention_id"], "date": fr_date(idf["debut_intervention"]),
        "client": idf["client_ref"], "equipment_id": idf["equipement_id"], "type": idf["type"].map(TYPE_IDF),
        "done": idf["statut"].eq("terminee"), "minutes": pd.to_numeric(idf["duree_sur_site_min"], errors="coerce"),
        "capture": idf["rapport"].map({"app": "app", "papier": "paper"}), "tech": idf["technicien"],
        "contract_id": idf["contrat_id"], "notes": idf["compte_rendu"], "result": idf["resultat"],
    })
    ly = _csv("interventions/interventions_lyon.csv", lyon=True)
    lyon = pd.DataFrame({
        "site": "Lyon", "job_id": ly["N° bon"], "date": fr_date(ly["Date interv"]),
        "client": ly["Code client"], "equipment_id": np.nan, "type": ly["Type"].map(TYPE_LY),
        "done": ly["Etat"].eq("TERMINEE"), "minutes": lyon_minutes(ly["Durée"]),
        "capture": "paper", "tech": ly["Tech"], "contract_id": np.nan, "notes": ly["Observations"],
        "result": ly["Résultat"], "keyed_in": fr_date(ly["Saisi le"]),
    })
    j = pd.concat([paris, lyon], ignore_index=True)
    j["tier"] = _contract_on(j)

    # parts sold on each visit (catalog selling price)
    pu = _csv("interventions/pieces_utilisees.csv").merge(catalog()[["ref", "prix_vente_ht"]], left_on="ref_piece",
                                                          right_on="ref", how="left")
    pu["value"] = pu["quantite"] * pu["prix_vente_ht"]
    j["parts_ht"] = j["job_id"].map(pu.groupby("intervention_id")["value"].sum()).fillna(0.0)

    inv = invoices().dropna(subset=["job_id"]).sort_values("date").drop_duplicates("job_id")
    j = j.merge(inv[["job_id", "invoice", "date", "amount_ht"]].rename(
        columns={"date": "invoice_date", "amount_ht": "invoiced_ht"}), on="job_id", how="left")
    j["billed"] = j["invoice"].notna()
    j["billable_ht"] = billable_amount(j)
    return j


def billable_amount(j: pd.DataFrame) -> pd.Series:
    """What the contract terms + 2026 rate card say this visit should bill (excl. VAT)."""
    travel = j["site"].map(lambda s: RATES[s]["travel"])
    hour = j["site"].map(lambda s: RATES[s]["hour"])
    leak = j["site"].map(lambda s: RATES[s]["leak_check"])
    # labor billed per half-hour started, one-hour minimum
    labor_h = np.maximum(1.0, np.ceil(j["minutes"].fillna(60) / 30) / 2)
    labor = labor_h * hour
    tier = j["tier"].fillna("none")
    out = pd.Series(0.0, index=j.index)

    repair = j["type"].eq("repair")
    out[repair & tier.eq("none")] = (travel + labor + j["parts_ht"])[repair & tier.eq("none")]
    out[repair & tier.eq("Essentiel")] = (labor + j["parts_ht"])[repair & tier.eq("Essentiel")]
    out[repair & tier.eq("Confort")] = j["parts_ht"][repair & tier.eq("Confort")]

    ret = j["type"].eq("return")  # return travel never billed again
    out[ret & tier.eq("none")] = (labor + j["parts_ht"])[ret & tier.eq("none")]
    out[ret & tier.isin(["Essentiel", "Confort"])] = j["parts_ht"][ret & tier.isin(["Essentiel", "Confort"])]

    lc = j["type"].eq("leak_check") & tier.eq("none")
    out[lc] = leak[lc]
    return out.where(j["done"], 0.0).round(2)
