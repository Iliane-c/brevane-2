"""First visit = last visit: the van leaves in the morning with the right part.

A return visit (the technician came, the part was missing, he must come back) is a hidden cost: a second trip,
never re-billed. The Agent Camion predicts, the evening before, the parts each planned repair will need from the
history of past repairs on the same machine type, brand and fault code, checks the van stock, and asks the
storekeeper to load what is missing. Everything is computed from data/.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from brevane2.data import AS_OF, DATA, catalog, equipment, jobs

BACKTEST_CUT = pd.Timestamp("2026-06-01")  # learn before, test after: the prediction never sees the answer
TOP_K = 3


@lru_cache
def _paris() -> pd.DataFrame:
    idf = pd.read_csv(DATA / "interventions/interventions_idf.csv").drop_duplicates()
    idf["d"] = pd.to_datetime(idf["debut_intervention"], errors="coerce")
    eq = equipment()[["equipement_id", "marque", "type"]].rename(columns={"type": "eq_type"})
    return idf.merge(eq, on="equipement_id", how="left")


@lru_cache
def _parts() -> pd.DataFrame:
    return pd.read_csv(DATA / "interventions/pieces_utilisees.csv")


def _model(before: pd.Timestamp | None = None) -> dict:
    """Most used parts per (machine type, brand, fault code), with two fallbacks."""
    idf = _paris()
    h = _parts().merge(idf[["intervention_id", "eq_type", "marque", "code_panne", "d"]], on="intervention_id")
    if before is not None:
        h = h[h["d"] < before]
    top = lambda s: list(s.value_counts().index[:TOP_K])  # noqa: E731
    return {
        3: h.groupby(["eq_type", "marque", "code_panne"])["ref_piece"].agg(top).to_dict(),
        2: h.groupby(["eq_type", "marque"])["ref_piece"].agg(top).to_dict(),
        1: h.groupby(["eq_type"])["ref_piece"].agg(top).to_dict(),
    }


def predict(m: dict, eq_type, brand, code=None) -> list[str]:
    for key, lvl in (((eq_type, brand, code), 3), ((eq_type, brand), 2), (eq_type, 1)):
        if key in m[lvl] and m[lvl][key]:
            return m[lvl][key]
    return []


@lru_cache
def backtest() -> dict:
    """Return visits after the cut date: was the part they used among the parts predicted at the first visit?"""
    idf = _paris()
    first = idf.set_index("intervention_id")
    ret = idf[idf["type"].eq("revisite") & idf["intervention_origine"].isin(first.index) & (idf["d"] >= BACKTEST_CUT)]
    rp = _parts().merge(ret[["intervention_id", "intervention_origine"]], on="intervention_id")
    o = first.loc[rp["intervention_origine"]]
    m = _model(BACKTEST_CUT)
    preds = [predict(m, a, b, c) for a, b, c in zip(o["eq_type"], o["marque"], o["code_panne"])]
    hit = pd.Series([r in p for r, p in zip(rp["ref_piece"], preds)])
    per_visit = pd.Series(hit.values, index=rp["intervention_id"].values).groupby(level=0).all()
    return {"returns_tested": int(per_visit.size), "hit_rate": float(per_visit.mean())}


@lru_cache
def returns_cost() -> dict:
    """Return visits over 12 months, their time, and what avoiding the predictable ones frees, in technicians."""
    j = jobs()
    y = j[(j["date"] > AS_OF - pd.DateOffset(years=1)) & (j["date"] <= AS_OF) & j["done"]]
    ret = y[y["type"].eq("return")]
    idf = _paris()
    p12 = idf[(idf["d"] > AS_OF - pd.DateOffset(years=1)) & (idf["d"] <= AS_OF) & idf["statut"].eq("terminee")]
    trip = float(p12.loc[p12["type"].eq("revisite"), "trajet_min"].median())
    onsite = float(ret["minutes"].median())
    hours_per_return = (trip + onsite) / 60
    # productive hours of one technician in a year = his visits (travel + on site), median over Paris technicians
    prod = p12.assign(h=(p12["trajet_min"].fillna(0) + p12["duree_sur_site_min"].fillna(0)) / 60).groupby("technicien")["h"].sum()
    prod = prod[prod > prod.quantile(0.25)]  # leave out part-year technicians
    bt = backtest()
    avoid = len(ret) * bt["hit_rate"]
    freed = avoid * hours_per_return
    return {"visits": int(len(y)), "returns": int(len(ret)), "share": float(len(ret) / len(y)),
            "trip_min": trip, "onsite_min": onsite, "avoidable": float(avoid), "hours_freed": float(freed),
            "tech_hours_year": float(prod.median()), "fte_freed": float(freed / prod.median()), **bt}


@lru_cache
def tomorrow(day: str = "2026-12-01") -> pd.DataFrame:
    """Planned repairs of the day: predicted parts and whether they are already in the technician's van."""
    plan = pd.read_csv(DATA / "interventions/interventions_planifiees.csv")
    plan = plan[plan["date_prevue"].eq(day) & plan["type"].eq("depannage")]
    eq = equipment().set_index("equipement_id")
    van = pd.read_csv(DATA / "stock/stock_vehicules.csv")
    stock = van[van["quantite"] > 0].groupby("technicien")["ref"].agg(set).to_dict()
    shop = pd.read_csv(DATA / "stock/stock_magasins.csv").set_index("ref")
    from brevane2.capture import en_label
    lib = {k: en_label(v) for k, v in catalog().set_index("ref")["libelle"].to_dict().items()}
    m = _model()
    rows = []
    for r in plan.itertuples():
        e = eq.loc[r.equipement_id] if r.equipement_id in eq.index else None
        et, br = (e["type"], e["marque"]) if e is not None else (None, None)
        parts = predict(m, et, br)
        site_col = "stock_gennevilliers" if r.agence == "Gennevilliers" else "stock_venissieux"
        for rank, ref in enumerate(parts, 1):
            in_van = ref in stock.get(r.technicien, set())
            in_shop = int(shop.loc[ref, site_col]) if ref in shop.index else 0
            rows.append({"planif_id": r.planif_id, "slot": r.creneau_prevu, "tech": r.technicien, "client": r.client_nom,
                         "agence": r.agence, "equipement_id": r.equipement_id, "eq_type": et, "brand": br,
                         "rank": rank, "ref": ref, "label": lib.get(ref, ref), "in_van": in_van, "in_shop": in_shop})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    import json
    print(json.dumps(returns_cost(), indent=1))
    t = tomorrow()
    print(len(t), t["planif_id"].nunique(), "missing in van:", int((~t["in_van"]).sum()), "of which in shop:",
          int(((~t["in_van"]) & (t["in_shop"] > 0)).sum()))
    print(t.head(6).to_string())
