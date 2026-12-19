"""Replay November 2026 as if Brévane OS had been running, in shadow mode.

Every event is a real row of the data room. For each one we keep the proof of the original leak (source file,
row id, delay, missing link) and classify what the agent's draft would have brought:

- cash : money that never reached an invoice or a warranty claim, or that a wrong invoice froze (cash protected)
- dso  : money that was invoiced, but days late (collection accelerated)
- pipe : new business nobody proposed (F-gas checks, quotes sent the same day, renewals)

Nothing is typed by hand and nothing is annualised.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from brevane2 import fgas, leaks, spine, workflows
from brevane2.data import AS_OF, DATA, WARRANTY_MONTHS, _csv, contracts, fr_date, jobs

START, END = pd.Timestamp("2026-11-01"), pd.Timestamp("2026-12-01")
RENEWAL_NOTICE_DAYS = 60
FAST_DAYS = 1  # an invoice issued the day after the visit is not a leak

AGENTS = {  # key -> (agent name, team that approves)
    "invoice": ("Invoice agent", "Billing"),
    "warranty": ("Warranty agent", "Purchasing"),
    "dispute": ("Dispute agent", "Billing"),
    "fgas": ("F-gas agent", "Scheduling"),
    "quote": ("Quote agent", "Sales admin"),
    "renewal": ("Contracts agent", "Contracts desk"),
}
CATS = {"cash": "Cash protected", "dso": "Faster payment", "pipe": "Pipeline"}
TYPE_FR = {"repair": "repair", "return": "return visit", "leak_check": "leak check",
           "preventive": "preventive visit", "installation": "installation", "quote_visit": "pre-quote visit"}


@lru_cache
def _names() -> dict:
    return fgas._client_names()


def _nm(ref) -> str:
    n = str(_names().get(ref, ref)).split(" (")[0]
    return n.title() if n.isupper() else n


def _city(ref) -> str:
    n = str(_names().get(ref, ""))
    return n.rsplit("(", 1)[-1].rstrip(")") if "(" in n else ""


@lru_cache
def _techs() -> dict:
    s = pd.read_csv(DATA / "rh/salaries.csv")
    full = s["prenom"] + " " + s["nom"].str[0] + "."
    return {**dict(zip(s["matricule"], full)), **dict(zip(s["initiales"], full))}


@lru_cache
def _paris_dups() -> frozenset:
    idf = _csv("interventions/interventions_idf.csv")
    return frozenset(idf.loc[idf.duplicated(), "intervention_id"])


@lru_cache
def events(fgas_accept: float = 0.5) -> pd.DataFrame:
    rows: list[dict] = []
    j = jobs()
    nov = j[(j["date"] >= START) & (j["date"] < END) & j["done"]].copy()
    dups = _paris_dups()

    # 1. Invoice drafted at day 0 from the field report
    for r in nov[nov["billable_ht"] > 0].itertuples():
        day = r.date.normalize()
        src = ("interventions_lyon.csv · paper slip" if r.site == "Lyon"
               else f"interventions_idf.csv · {'app' if r.capture == 'app' else 'paper'} report")
        proof = [f"{src} {r.job_id}"]
        if r.site == "Lyon" and pd.notna(getattr(r, "keyed_in", pd.NaT)):
            proof.append(f"keyed into EBP +{max(0, (r.keyed_in - day).days)} d")
        if r.job_id in dups:
            proof.append("duplicate export row, neutralised")
        if r.billed and pd.notna(r.invoice_date):
            delay = max(0, (r.invoice_date - day).days)
            if delay <= FAST_DAYS:
                continue  # invoiced on time: no leak
            proof.append(f"invoice {r.invoice} issued +{delay} d")
            cat, eur, real = "dso", float(r.invoiced_ht), f"invoiced {delay} days later"
        else:
            proof.append("no Sage/EBP invoice on 01/12")
            cat, eur, real, delay = "cash", float(r.billable_ht), "never invoiced to date", None
        rows.append({"day": day, "ag": "invoice", "cat": cat, "site": r.site, "client": r.client, "eur": eur,
                     "days": delay, "real": real, "proof": " · ".join(proof),
                     "label": f"Draft invoice · {TYPE_FR.get(r.type, r.type)} · {_techs().get(r.tech, r.tech)}"})

    # 2. Warranty claim prepared before the 60-day limit
    w = leaks.warranty_opportunities()
    w = w[(w["date"] >= START) & (w["date"] < END) & ~w["claimed"]]
    for r in w.itertuples():
        months = WARRANTY_MONTHS.get(r.eq_brand, 12)
        rows.append({"day": r.date.normalize(), "ag": "warranty", "cat": "cash", "site": r.site, "client": r.client,
                     "eur": float(r.claim_value), "days": None, "real": "no claim filed",
                     "proof": f"pieces_utilisees.csv · {r.ref_piece} on {r.equipment_id} · in service since "
                              f"{r.date_mise_en_service:%m/%Y} ({months}-month warranty) · missing from garanties_constructeur.csv",
                     "label": f"{r.eq_brand} warranty claim · deadline {r.deadline:%d/%m}"})

    # 3. Invoice blocked because the contract covers the job
    wb = leaks.wrongly_billed()
    wb = wb[(wb["date"] >= START) & (wb["date"] < END)]
    for r in wb.itertuples():
        src = "factures_lyon_ebp.csv" if r.site == "Lyon" else "factures_idf_sage.csv"
        rows.append({"day": r.date.normalize(), "ag": "dispute", "cat": "cash", "site": r.site, "client": r.client,
                     "eur": float(r.invoiced_ht), "days": None, "real": "invoice sent, disputed by the customer",
                     "proof": f"{src} · {r.invoice} · {r.tier} contract active on the date of {r.job_id}",
                     "label": "Invoice stopped before sending: work covered by the contract"})

    # 4. F-gas check proposed while the van is already on site
    ob = fgas.obligations()
    hot = ob[ob["overdue"] & ~ob["under_contract"]].groupby("client_ref").agg(
        machines=("equipement_id", "size"), eur=("price_ht", "sum"), t=("tco2e", "sum"), last=("last_check", "max"))
    first = nov[nov["client"].isin(hot.index)].sort_values("date").drop_duplicates("client")
    for r in first.itertuples():
        h = hot.loc[r.client]
        last = f"last check {h['last']:%m/%Y}" if pd.notna(h["last"]) else "no check on record"
        rows.append({"day": r.date.normalize(), "ag": "fgas", "cat": "pipe", "site": r.site, "client": r.client,
                     "eur": float(h["eur"]) * fgas_accept, "days": None, "real": "check never offered",
                     "proof": f"parc_equipements.csv · {int(h['machines'])} machine(s) ≥ 5 t CO₂e · {last} · "
                              f"technician on site ({r.job_id})",
                     "label": f"Mandatory leak check · {h['t']:.0f} t CO₂e"})

    # 5. Quote born from a visit, sent the same day
    q = pd.read_csv(DATA / "commerce/devis.csv")
    q["dd"], q["de"] = fr_date(q["date_demande"]), fr_date(q["date_envoi"])
    q = q[q["origine"].eq("intervention") & (q["dd"] >= START) & (q["dd"] < END)].copy()
    _, acc = workflows.quote_speed_gain()
    rate = dict(zip(acc.iloc[:, 0].astype(str), acc.iloc[:, 1]))
    fast = acc.iloc[0, 1]
    for r in q.itertuples():
        delay = ((r.de if pd.notna(r.de) else AS_OF) - r.dd).days
        bucket = ("0-2 d" if delay <= 2 else "3-7 d" if delay <= 7 else "8-14 d" if delay <= 14
                  else "15-30 d" if delay <= 30 else "> 30 d")
        amt = float(pd.to_numeric(r.montant_ht, errors="coerce") or 0)
        uplift = amt * (fast - rate.get(bucket, 0))
        if uplift <= 0:
            continue
        rows.append({"day": r.dd.normalize(), "ag": "quote", "cat": "pipe",
                     "site": "Paris" if r.agence == "Gennevilliers" else "Lyon", "client": r.client_ref, "eur": uplift,
                     "days": delay, "real": f"sent after {delay} days" if pd.notna(r.de) else f"still not sent ({delay} days)",
                     "proof": (f"devis.csv · {r.devis_id} · €{amt:,.0f} excl. VAT · {fast:.0%} accepted within 2 days vs "
                               f"{rate.get(bucket, 0):.0%} at {bucket}"),
                     "label": f"Quote \"{str(r.objet)[:55]}\" ready on the day of the visit"})

    # 6. Express-renewal contract reaching D-60
    ct = contracts().copy()
    ann = ct["dernier_renouvellement"].fillna(ct["date_debut"]) + pd.DateOffset(years=1)
    for _ in range(10):
        ann = ann.where(ann >= START + pd.Timedelta(days=RENEWAL_NOTICE_DAYS), ann + pd.DateOffset(years=1))
    ct["ann"] = ann
    ct["notice"] = ann - pd.Timedelta(days=RENEWAL_NOTICE_DAYS)
    ct = ct[ct["statut"].eq("actif") & ct["reconduction"].eq("expresse") & (ct["notice"] >= START) & (ct["notice"] < END)]
    for r in ct.itertuples():
        rows.append({"day": r.notice.normalize(), "ag": "renewal", "cat": "pipe", "site": r.site, "client": r.client_ref,
                     "eur": float(r.prix_annuel_ht), "days": None, "real": "no offer sent",
                     "proof": f"contrats_maintenance.csv · {r.contrat_id} · express renewal · ends {r.ann:%d/%m/%Y}",
                     "label": f"{r.formule} renewal offer · {int(r.nb_equipements)} machines"})

    ev = pd.DataFrame(rows)
    ev["client_name"] = ev["client"].map(_nm)
    ev["city"] = ev["client"].map(_city)
    return ev.sort_values(["day", "eur"], ascending=[True, False]).reset_index(drop=True)


def payload(fgas_accept: float = 0.5, feed_per_day: int = 8) -> dict:
    ev = events(fgas_accept)
    j = jobs()
    nov = j[(j["date"] >= START) & (j["date"] < END) & j["done"]]
    cum = {c: 0.0 for c in CATS}
    out = []
    for d in pd.date_range(START, END - pd.Timedelta(days=1)):
        e = ev[ev["day"].eq(d)]
        for c in cum:
            cum[c] += float(e.loc[e["cat"].eq(c), "eur"].sum())
        pick = pd.concat([e.drop_duplicates("ag"), e]).drop_duplicates().head(feed_per_day)
        feed = [{"ag": r.ag, "n": AGENTS[r.ag][0], "h": AGENTS[r.ag][1], "cat": r.cat, "c": r.client_name,
                 "city": r.city or r.site, "l": r.label, "eur": round(r.eur), "real": r.real, "proof": r.proof}
                for r in pick.itertuples()]
        dj = nov[nov["date"].dt.normalize().eq(d)]
        out.append({"d": d.strftime("%Y-%m-%d"), "dow": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][d.dayofweek],
                    "jobs": int(len(dj)), "paris": int(dj["site"].eq("Paris").sum()), "lyon": int(dj["site"].eq("Lyon").sum()),
                    "n": int(len(e)), "by": e.groupby("ag").size().astype(int).to_dict(),
                    **{c: round(v) for c, v in cum.items()}, "feed": feed})
    dso = ev[ev["cat"].eq("dso")]
    return {
        "days": out, "agents": {k: {"n": v[0], "h": v[1]} for k, v in AGENTS.items()}, "cats": CATS,
        "by_ag": {k: {"n": int(g["eur"].size), "eur": round(float(g["eur"].sum()))} for k, g in ev.groupby("ag")},
        "totals": {c: round(float(ev.loc[ev["cat"].eq(c), "eur"].sum())) for c in CATS},
        "n_events": int(len(ev)), "n_jobs": int(len(nov)),
        "dso_days": round(float((dso["days"] * dso["eur"]).sum() / max(dso["eur"].sum(), 1)), 1),
        "dups": len(_paris_dups()),
        "agree": round(spine.stats()["agree_rate"] * 100, 1), "agree_n": spine.stats()["agree_n"], "fgas_accept": fgas_accept, "target": workflows.SAFEGUARD_TARGET_EUR,
    }


if __name__ == "__main__":
    import json
    p = payload()
    print(json.dumps({k: v for k, v in p.items() if k != "days"}, ensure_ascii=False, indent=1))
    print(json.dumps(p["days"][3]["feed"][:4], ensure_ascii=False, indent=1))
