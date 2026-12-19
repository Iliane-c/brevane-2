"""Shared event journal between the three surfaces (field app, office, customer channel).

One SQLite file on the server: every page writes events and reads them back. It is the "event spine" made
visible: a field report, an agent draft, a human approval, a customer reply are all rows here. Shadow mode:
nothing is ever written to Sage, Sellsy or EBP.
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import threading
from datetime import datetime
from pathlib import Path

DB = Path(os.getenv("BREVANE_BUS", Path(tempfile.gettempdir()) / "brevane_bus.sqlite"))
_lock = threading.Lock()

# kind -> who acts next
KINDS = {
    "report": "Compte-rendu terrain",       # technician pressed "J'ai fini"
    "draft": "Brouillon d'agent",           # an agent prepared an action, waiting for a human
    "message": "Message client",            # sent to the customer channel
    "reply": "Réponse client",              # the customer answered
    "slot": "Créneau ajouté",               # a slot inserted in a technician's round
    "decision": "Décision humaine",         # approved / refused, with amount
}


def _con() -> sqlite3.Connection:
    con = sqlite3.connect(DB, timeout=5, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, kind TEXT, source TEXT, agent TEXT, ref TEXT,
        title TEXT, detail TEXT, proof TEXT, eur REAL DEFAULT 0, cat TEXT, status TEXT, parent INTEGER, data TEXT)""")
    return con


def emit(kind: str, *, source: str, title: str, agent: str = "", ref: str = "", detail: str = "", proof: str = "",
         eur: float = 0.0, cat: str = "", status: str = "", parent: int | None = None, data: dict | None = None) -> int:
    with _lock, _con() as con:
        cur = con.execute(
            "INSERT INTO events (ts, kind, source, agent, ref, title, detail, proof, eur, cat, status, parent, data) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (datetime.now().strftime("%H:%M:%S"), kind, source, agent, ref, title, detail, proof, float(eur), cat,
             status, parent, json.dumps(data or {}, ensure_ascii=False, default=str)))
        return int(cur.lastrowid)


def set_status(event_id: int, status: str) -> None:
    with _lock, _con() as con:
        con.execute("UPDATE events SET status=? WHERE id=?", (status, event_id))


def rows(kind: str | None = None, status: str | None = None, ref: str | None = None, limit: int = 200) -> list[dict]:
    q, args = "SELECT * FROM events WHERE 1=1", []
    for col, val in (("kind", kind), ("status", status), ("ref", ref)):
        if val is not None:
            q += f" AND {col}=?"
            args.append(val)
    q += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    with _con() as con:
        out = [dict(r) for r in con.execute(q, args)]
    for r in out:
        r["data"] = json.loads(r["data"] or "{}")
    return out


def get(event_id: int) -> dict | None:
    with _con() as con:
        r = con.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    if r is None:
        return None
    r = dict(r)
    r["data"] = json.loads(r["data"] or "{}")
    return r


def totals() -> dict:
    """Approved amounts by category, for the live counters."""
    with _con() as con:
        res = con.execute("SELECT cat, COUNT(*), COALESCE(SUM(eur),0) FROM events WHERE kind='decision' AND status='validé' "
                          "GROUP BY cat").fetchall()
        n_all = con.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    out = {"cash": 0.0, "dso": 0.0, "pipe": 0.0, "n": 0, "events": int(n_all)}
    for cat, n, s in res:
        out[cat or "cash"] = out.get(cat or "cash", 0.0) + float(s)
        out["n"] += int(n)
    return out


def reset() -> None:
    with _lock, _con() as con:
        con.execute("DELETE FROM events")
