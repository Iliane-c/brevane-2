"""One Brévane: how the reconciliation layer links Paris (Sellsy, Sage, app) and Lyon (EBP, paper slips).

Nothing is merged: both ERPs stay. This module measures the identity bridges (customer, machine, technician,
part), the national accounts that live in both systems, and the stock one site holds for the other.
"""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

import pandas as pd

from brevane2.data import AS_OF, DATA, catalog, equipment, invoices, jobs

# words technicians write on paper -> machine type in the installed base
TYPE_WORDS = {
    "Machine à glaçons": ["machine a glace", "machine a glacons", "glacon"],
    "Armoire réfrigérée": ["armoire", "frigo"],
    "Vitrine réfrigérée": ["vitrine"],
    "Chambre froide négative": ["cf neg", "chambre froide neg", "chambre negative", "congelateur"],
    "Chambre froide positive": ["cf pos", "chambre froide pos", "chambre froide", "chambre positive"],
    "Cellule de refroidissement": ["cellule"],
    "Saladette / table réfrigérée": ["saladette", "table froide", "table refrigeree", "tour refrigere", "tour pat"],
    "Lave-vaisselle à capot": ["lave vaisselle", "lave-vaisselle", "plonge"],
    "Groupe de condensation": ["groupe", "condenseur"],
    "Four mixte": ["four"],
    "Hotte d'extraction": ["hotte", "extraction"],
    "Fourneau / plaque": ["fourneau", "plaque", "piano", "feux"],
}
PLACES = ["toit (groupe)", "arrière-boutique", "sous-sol", "laboratoire", "réserve", "comptoir", "cuisine", "salle", "cave", "cour"]
REF_RE = re.compile(r"\b([A-Z]{4,5}-[A-Z]{3}-\d{3})\b")


def _plain(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def guess_type(text: str) -> str | None:
    t = _plain(text)
    for typ, words in TYPE_WORDS.items():
        if any(w in t for w in words):
            return typ
    return None


def guess_place(text: str) -> str | None:
    t = _plain(text)
    for p in PLACES:
        if _plain(p) in t:
            return p
    return None


@lru_cache
def machine_matches() -> pd.DataFrame:
    """For every Lyon paper slip: how many machines of the installed base fit 'client + type + place'."""
    lb = pd.read_csv(DATA / "interventions/interventions_lyon.csv", sep=";", encoding="utf-8-sig", dtype=str)
    eq = equipment()
    eq = eq[eq["agence"].eq("Vénissieux")][["equipement_id", "client_ref", "type", "localisation"]]
    s = pd.DataFrame({"job_id": lb["N° bon"], "client": lb["Code client"], "text": lb["Matériel"].fillna("")})
    s["type"] = s["text"].map(guess_type)
    s["place"] = s["text"].map(guess_place)
    by_client = eq.groupby("client_ref").size()
    key = eq.groupby(["client_ref", "type", "localisation"]).agg(n=("equipement_id", "size"), eq=("equipement_id", "first"))
    idx = pd.MultiIndex.from_frame(s[["client", "type", "place"]].astype(object))
    s["candidates_client"] = s["client"].map(by_client).fillna(0).astype(int)
    s["candidates"] = key["n"].reindex(idx).fillna(0).astype(int).values
    s["equipment_id"] = key["eq"].reindex(idx).values
    written = s["text"].str.upper().str.extract(r"(EQ-\d{6})")[0]
    known = written.isin(set(eq["equipement_id"]))
    s.loc[known, "equipment_id"] = written[known]
    s["status"] = "ambigu"
    s.loc[s["candidates"].eq(1), "status"] = "déduit"
    s.loc[s["candidates"].eq(0) & ~known, "status"] = "inconnu"
    s.loc[known, "status"] = "écrit sur le bon"
    s["resolved"] = s["status"].isin(["écrit sur le bon", "déduit"])
    return s


@lru_cache
def national_accounts() -> pd.DataFrame:
    """Chains (Sellsy 'enseigne_groupe') that also have sites in Lyon's EBP: one customer, two systems."""
    idf = pd.read_csv(DATA / "crm/clients_idf_sellsy.csv", dtype=str)
    ly = pd.read_csv(DATA / "crm/clients_lyon_ebp.csv", sep=";", encoding="utf-8-sig", dtype=str)
    inv = invoices()
    inv = inv[inv["date"] > AS_OF - pd.DateOffset(years=1)]
    ca = inv.groupby("client")["amount_ht"].sum()
    rows = []
    for chain in idf["enseigne_groupe"].dropna().unique():
        p_ids = idf.loc[idf["enseigne_groupe"].eq(chain), "id_client"]
        l_ids = ly.loc[ly["Nom"].str.upper().str.startswith(chain.upper(), na=False), "Code"]
        if len(l_ids) == 0:
            continue
        rows.append({"enseigne": chain, "sites_paris": len(p_ids), "sites_lyon": len(l_ids),
                     "ca_paris": float(ca.reindex(p_ids).sum()), "ca_lyon": float(ca.reindex(l_ids).sum())})
    out = pd.DataFrame(rows)
    out["ca_total"] = out["ca_paris"] + out["ca_lyon"]
    return out.sort_values("ca_total", ascending=False).reset_index(drop=True)


@lru_cache
def stock_bridge() -> pd.DataFrame:
    """Parts out of stock in one warehouse while the other holds more than its own reorder level."""
    st = pd.read_csv(DATA / "stock/stock_magasins.csv").merge(catalog()[["ref", "libelle", "prix_achat_ht"]], on="ref")
    ly_need = st[(st["stock_venissieux"] == 0) & (st["stock_gennevilliers"] > st["seuil_reappro"])].assign(vers="Lyon")
    pa_need = st[(st["stock_gennevilliers"] == 0) & (st["stock_venissieux"] > st["seuil_reappro"])].assign(vers="Paris")
    return pd.concat([ly_need, pa_need], ignore_index=True)


@lru_cache
def summary() -> dict:
    j = jobs()
    m = machine_matches()
    idf = pd.read_csv(DATA / "crm/clients_idf_sellsy.csv", dtype=str)
    ly = pd.read_csv(DATA / "crm/clients_lyon_ebp.csv", sep=";", encoding="utf-8-sig", dtype=str)
    staff = pd.read_csv(DATA / "rh/salaries.csv", dtype=str)
    ly_techs = j.loc[j["site"].eq("Lyon"), "tech"].dropna().unique()
    lb_obs = j.loc[j["site"].eq("Lyon"), "notes"].fillna("")
    refs = lb_obs.str.upper().str.extract(REF_RE)[0].dropna()
    na = national_accounts()
    sb = stock_bridge()
    return {
        "clients_paris": len(idf), "clients_lyon": len(ly),
        "dup_siret": int(idf["siret"].dropna().duplicated().sum()),
        "lyon_slips": len(m), "machine_resolved": float(m["resolved"].mean()),
        "machine_written": float(m["status"].eq("écrit sur le bon").mean()),
        "machine_deduced": float(m["status"].eq("déduit").mean()),
        "machine_candidates_median": float(m["candidates_client"].median()),
        "lyon_techs": len(ly_techs), "lyon_techs_mapped": int(pd.Series(ly_techs).isin(set(staff["initiales"])).sum()),
        "lyon_refs_written": int(len(refs)), "lyon_refs_in_catalog": float(refs.isin(set(catalog()["ref"])).mean()) if len(refs) else 0.0,
        "chains": len(na), "chain_sites_paris": int(na["sites_paris"].sum()), "chain_sites_lyon": int(na["sites_lyon"].sum()),
        "chain_ca": float(na["ca_total"].sum()),
        "stock_to_lyon": int(sb["vers"].eq("Lyon").sum()), "stock_to_paris": int(sb["vers"].eq("Paris").sum()),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(summary(), indent=1, ensure_ascii=False))
    print(national_accounts().head(8).to_string())
    print(machine_matches()["status"].value_counts())


@lru_cache
def example() -> dict:
    """One real Lyon slip resolved to a machine still under manufacturer warranty (what paper made invisible)."""
    from brevane2.data import WARRANTY_MONTHS
    m = machine_matches()
    m = m[m["status"].eq("déduit") & m["text"].str.len().gt(5)]
    eq = equipment().set_index("equipement_id")
    j = jobs().set_index("job_id")
    for r in m.itertuples():
        e = eq.loc[r.equipment_id]
        if r.job_id not in j.index or pd.isna(e["date_mise_en_service"]):
            continue
        d = j.loc[r.job_id, "date"]
        age = (d - e["date_mise_en_service"]).days / 30.44
        if d >= AS_OF - pd.DateOffset(months=3) and age <= WARRANTY_MONTHS.get(e["marque"], 0):
            return {"job_id": r.job_id, "text": r.text, "client": r.client, "equipment_id": r.equipment_id,
                    "type": e["type"], "place": e["localisation"], "brand": e["marque"], "serial": e["numero_serie"],
                    "since": e["date_mise_en_service"], "date": d, "warranty": WARRANTY_MONTHS.get(e["marque"], 0)}
    return {}
