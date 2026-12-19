"""The live loop shared by the three surfaces: field report -> agent drafts -> human decision -> customer.

All writes go to the shared journal (brevane2.bus). Shadow mode: nothing is written to Sage, Sellsy or EBP.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from brevane2 import bus, capture, fgas, workflows

AGENT = {"invoice": ("Invoice agent", "Billing", "cash"), "warranty": ("Warranty agent", "Purchasing", "cash"),
         "quote": ("Quote agent", "Sales admin", "pipe"), "fgas": ("F-gas agent", "Scheduling", "pipe"),
         "renewal": ("Contracts agent", "Contracts desk", "pipe"), "dispute": ("Dispute agent", "Billing", "cash")}
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@lru_cache
def fgas_by_client() -> pd.DataFrame:
    ob = fgas.obligations()
    return ob[ob["overdue"] & ~ob["under_contract"]].groupby("client_ref").agg(
        machines=("equipement_id", "size"), t=("tco2e", "sum"), eur=("price_ht", "sum"), late=("months_late", "max"))


def submit_report(*, tech: str, tech_name: str, job: dict, text: str, brand: str | None) -> int:
    """Technician pressed 'J'ai fini': extract, price, fire the workflows, write everything to the journal."""
    rep = capture.extract_with_llm(text, brand)
    site = "Paris" if job["agence"] == "Gennevilliers" else "Lyon"
    res = capture.money_actions(rep, site=site, job_type=job["type"], client=job["client_ref"],
                                equipment_id=job["equipement_id"])
    fired = workflows.triggered_by_report(res, client=job["client_ref"], equipment_id=job["equipement_id"])
    rid = bus.emit("report", source="terrain", ref=job["planif_id"], title=f"{tech_name} finished at {job['client_nom']}",
                   detail=text, proof=f"interventions_planifiees.csv · {job['planif_id']} · {job['equipement_id']}",
                   status="reçu", data={"client_ref": job["client_ref"], "client": job["client_nom"], "tech": tech,
                                         "tech_name": tech_name, "engine": rep.engine})
    parts = ", ".join(p["ref"] for p in rep.parts) or "no part"
    sus = capture.suspicious(text)
    warning = (f"Instruction detected in the dictation and ignored: \"{', '.join(sus)}\". Amount computed from the price list, "
               "human check required.") if sus else ""
    for f in fired:
        agent, human, cat = AGENT[f["wf"]]
        proof = {
            "invoice": f"contract {res['tier']} · 2026 price list · {len(res['invoice'])} lines · parts read: {parts}",
            "warranty": "manufacturer part on a machine under warranty · claim within 60 days",
            "quote": "the dictation asks for a quote · sent to sales admin the same day",
            "fgas": "parc_equipements.csv · machines ≥ 5 t CO₂e overdue for a leak check, customer without contract",
            "renewal": "contrats_maintenance.csv · express renewal, end date close",
        }.get(f["wf"], "")
        data = {"wf": f["wf"], "client_ref": job["client_ref"], "client": job["client_nom"], "tech": tech,
                "tech_name": tech_name, "human": human}
        if f["wf"] == "invoice":
            data["lines"] = res["invoice"].to_dict("records")
        if warning:
            data["warning"] = warning
            proof = "instruction ignored · " + proof
        bus.emit("draft", source="agent", agent=agent, ref=job["client_ref"], title=f["label"], detail=job["client_nom"],
                 proof=proof, eur=f["eur"], cat=cat, status="en attente", parent=rid, data=data)
    return rid


def fgas_message(client_ref: str, client: str, tech_name: str, when: str) -> str:
    h = fgas_by_client().loc[client_ref] if client_ref in fgas_by_client().index else None
    if h is None:
        return ""
    first = str(tech_name).split(" ")[0]
    return (f"Hello, this is Brévane, your refrigeration engineer.\n\nYour {int(h['machines'])} units hold "
            f"{h['t']:.0f} t CO₂e of refrigerant: the law (EU 2024/573) requires a leak check every year, "
            f"and your last one is {h['late']:.0f} months old.\n\n{first}, our technician, comes {when}. "
            f"Check and register: €{h['eur']:.0f} excl. VAT.\n\nReply YES to book.")


def send_message(*, client_ref: str, client: str, tech_name: str, when: str, eur: float, parent: int | None = None) -> int:
    text = fgas_message(client_ref, client, tech_name, when)
    return bus.emit("message", source="agent", agent="F-gas agent", ref=client_ref, title=f"F-gas offer sent to {client}",
                    detail=text, eur=eur, cat="pipe", status="envoyé", parent=parent,
                    data={"client": client, "tech_name": tech_name, "when": when})


def decide(draft: dict, ok: bool, who: str) -> None:
    """A human approves or refuses an agent draft. An approved F-gas draft becomes a customer message."""
    bus.set_status(draft["id"], "validé" if ok else "refusé")
    bus.emit("decision", source="bureau", agent=draft.get("agent", ""), ref=draft.get("ref", ""),
             title=("Approved · " if ok else "Refused · ") + draft["title"], detail=f"by {who}",
             eur=draft["eur"] if ok and draft["data"].get("wf") != "fgas" else 0.0, cat=draft.get("cat", "cash"),
             status="validé" if ok else "refusé", parent=draft["id"])
    if ok and draft["data"].get("wf") == "fgas":
        send_message(client_ref=draft["ref"], client=draft["data"].get("client", draft["ref"]),
                     tech_name=draft["data"].get("tech_name", ""), when="today, he is already on site",
                     eur=draft["eur"], parent=draft["id"])


def client_yes(msg: dict) -> None:
    """The customer answered YES: slot inserted in the round, pipeline booked."""
    bus.set_status(msg["id"], "répondu")
    bus.emit("reply", source="client", ref=msg["ref"], title=f"{msg['data'].get('client', msg['ref'])} replied YES",
             status="oui", parent=msg["id"])
    bus.emit("slot", source="planification", ref=msg["ref"],
             title=f"Slot added to {msg['data'].get('tech_name', '')}'s round",
             detail=f"F-gas leak check · {msg['data'].get('when', '')}", status="planifié", parent=msg["id"])
    bus.emit("decision", source="client", agent="F-gas agent", ref=msg["ref"],
             title=f"F-gas check booked · {msg['data'].get('client', msg['ref'])}", detail="customer agreed",
             eur=msg["eur"], cat="pipe", status="validé", parent=msg["id"])


def message_stage(client_ref: str) -> tuple[int, dict | None]:
    """0 = nothing sent, 1 = sent and waiting, 2 = customer said yes."""
    m = bus.rows(kind="message", ref=client_ref, limit=1)
    if not m:
        return 0, None
    return (2 if m[0]["status"] == "répondu" else 1), m[0]
