"""Postal-code centroids from the official French API (geo.api.gouv.fr), fetched once and cached on disk.

Only used for the map; if the API is unreachable the app simply hides the map.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from brevane2.data import DATA

CACHE = Path(__file__).resolve().parent / "postal_centroids.json"


def client_postcodes() -> pd.DataFrame:
    idf = pd.read_csv(DATA / "crm/clients_idf_sellsy.csv", dtype=str, usecols=["id_client", "code_postal", "ville"])
    idf = idf.rename(columns={"id_client": "client_ref", "code_postal": "cp"})
    ly = pd.read_csv(DATA / "crm/clients_lyon_ebp.csv", sep=";", encoding="utf-8-sig", dtype=str,
                     usecols=["Code", "CP", "Ville"]).rename(columns={"Code": "client_ref", "CP": "cp", "Ville": "ville"})
    return pd.concat([idf, ly]).drop_duplicates("client_ref")


def centroids() -> dict[str, tuple[float, float]]:
    cached = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    missing = sorted(set(client_postcodes()["cp"].dropna()) - set(cached))
    if missing:
        try:
            import requests

            for cp in missing:
                r = requests.get("https://geo.api.gouv.fr/communes", params={"codePostal": cp, "fields": "centre"},
                                 timeout=5)
                if r.ok and r.json():
                    lon, lat = r.json()[0]["centre"]["coordinates"]
                    cached[cp] = (lat, lon)
            CACHE.write_text(json.dumps(cached))
        except Exception:
            pass
    return {k: tuple(v) for k, v in cached.items()}


def with_coords(df: pd.DataFrame, client_col: str = "client_ref") -> pd.DataFrame:
    cp = client_postcodes().set_index("client_ref")["cp"]
    cents = centroids()
    out = df.copy()
    out["cp"] = out[client_col].map(cp)
    out["lat"] = out["cp"].map(lambda c: cents.get(c, (None, None))[0])
    out["lon"] = out["cp"].map(lambda c: cents.get(c, (None, None))[1])
    return out
