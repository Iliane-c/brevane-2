"""Brévane OS, field surface: the technician's phone. One screen, one button, in French."""

from __future__ import annotations

import os

import pandas as pd
import streamlit as st

from brevane2 import bus, capture, flows, leaks, replay
from brevane2.data import DATA, equipment
from brevane2.ui import brand

TYPE_FR = {"depannage": "Dépannage", "revisite": "Retour (pièce)", "controle_etancheite": "Contrôle d'étanchéité",
           "preventive": "Visite préventive", "installation": "Installation", "visite_devis": "Visite avant devis"}
EUR = lambda v: f"{v:,.0f} €".replace(",", " ")  # noqa: E731
DAY = "2026-12-01"


@st.cache_data
def plan() -> tuple[pd.DataFrame, list[str]]:
    sch = pd.read_csv(DATA / "interventions/interventions_planifiees.csv")
    day = sch[sch["date_prevue"].eq(DAY)].sort_values("creneau_prevu")
    hot = set(flows.fgas_by_client().index)
    renew = set(leaks.contract_renewals()[0]["client_ref"])
    score = day.assign(sc=day["client_ref"].isin(hot) * 2 + day["client_ref"].isin(renew) * 2
                       + day["type"].eq("depannage")).groupby("technicien")["sc"].max()
    return day, score.sort_values(ascending=False).index.tolist()


day, techs = plan()
names = replay._techs()
eqs = equipment().set_index("equipement_id")

st.markdown(f'<div class="brandbar">{brand.mark(26)}<span>Brévane <b>Terrain</b></span></div>', unsafe_allow_html=True)
with st.container(key="phone"):
    tech = st.selectbox("Technicien", techs, index=0, format_func=lambda t: f"{names.get(t, t)} ({t})",
                        label_visibility="collapsed", key="t_tech")
    tname = names.get(tech, tech)
    st.markdown(f'<div style="text-align:center;margin:6px 0 10px"><div style="font-size:12px;color:#94A3B8">'
                f'mardi 1er décembre</div><div style="font:650 22px Inter,sans-serif">Bonjour {tname.split(" ")[0]}</div></div>',
                unsafe_allow_html=True)
    rid = st.session_state.get("t_report")

    if rid:
        rep = bus.get(rid)

        @st.fragment(run_every=2)
        def status():
            drafts = sorted(bus.rows(kind="draft", limit=500), key=lambda r: r["id"])
            mine = [d for d in drafts if d["parent"] == rid]
            done = all(d["status"] != "en attente" for d in mine) and mine
            st.markdown(f'<div class="done-screen"><div class="ok">✓</div><h3>Envoyé</h3><p>Le bureau s\'occupe du reste.'
                        f'<br>{rep["data"].get("client", "")}</p></div>', unsafe_allow_html=True)
            for d in mine:
                cls = "ok" if d["status"] == "validé" else ("wait" if d["status"] == "en attente" else "")
                lab = {"validé": "validé par le bureau", "en attente": "au bureau", "refusé": "refusé"}.get(d["status"], d["status"])
                st.markdown(f'<div class="receipt" style="display:flex;justify-content:space-between;gap:8px;align-items:center;'
                            f'padding:9px 12px;font-size:13px"><span>{d["title"]}</span><span class="status {cls}">{lab}</span></div>',
                            unsafe_allow_html=True)
            if done:
                st.caption("Tout est traité. Rien à ressaisir, pas de bon papier.")

        status()
        if st.button("Intervention suivante", type="primary", width="stretch"):
            st.session_state.pop("t_report", None)
            st.rerun()
    else:
        mine = day[day["technicien"].eq(tech)]
        done_refs = {r["ref"] for r in bus.rows(kind="report", limit=500)}
        hot = set(flows.fgas_by_client().index)
        labels, caps = [], []
        for r in mine.itertuples():
            e_ = eqs.loc[r.equipement_id] if r.equipement_id in eqs.index else None
            labels.append(f"**{r.creneau_prevu[:5]}**  {r.client_nom}" + ("  ✓" if r.planif_id in done_refs else ""))
            caps.append(f"{TYPE_FR.get(r.type, r.type)} · {e_['type'] if e_ is not None else 'machine ?'} "
                        f"{e_['marque'] if e_ is not None else ''}" + (" · F-gas en retard" if r.client_ref in hot else ""))
        st.markdown('<div class="tstep">1 · Mon intervention</div>', unsafe_allow_html=True)
        idx = st.radio("Mes interventions", range(len(labels)), format_func=lambda i: labels[i], captions=caps,
                       label_visibility="collapsed", key="t_job")
        job = mine.iloc[idx].to_dict()
        brand = eqs.loc[job["equipement_id"], "marque"] if job["equipement_id"] in eqs.index else None
        fluid = eqs.loc[job["equipement_id"], "fluide"] if job["equipement_id"] in eqs.index else None
        st.markdown(f'<div class="tjob"><b>{job["client_nom"]}</b><span>{job["equipement_id"]} · {brand or "?"} · '
                    f'{fluid or "fluide ?"}</span></div>', unsafe_allow_html=True)
        st.markdown('<div class="tstep">2 · Ce que j\'ai fait</div>', unsafe_allow_html=True)
        heard = None
        if os.getenv("GROQ_API_KEY"):
            audio = st.audio_input("Appuyer et parler", key=f"t_audio_{job['planif_id']}")
            if audio is not None:
                raw = audio.getvalue()
                sig = hash(raw)
                if st.session_state.get("t_sig") != sig:
                    st.session_state["t_sig"] = sig
                    with st.spinner("Transcription"):
                        heard = capture.transcribe(raw)
                    if heard is None:
                        st.warning("Transcription indisponible : utilisez le micro du clavier.")
        example = (f"Ça ne refroidissait plus. J'ai changé le ventilateur évaporateur et fait une recharge de 0,8 kg de "
                   f"{fluid if isinstance(fluid, str) else 'fluide'}. Une heure quinze sur place. "
                   "Le client veut un devis pour remplacer la vieille chambre froide.")
        if st.session_state.get("t_for") != job["planif_id"]:
            st.session_state["t_for"] = job["planif_id"]
            st.session_state["t_text"] = ""
        if heard:
            st.session_state["t_text"] = heard
        if st.session_state.get("demo") and st.button("Remplir un exemple", width="stretch"):
            st.session_state["t_text"] = example
        text = st.text_area("Ce que j'ai fait", key="t_text", height=110, label_visibility="collapsed",
                            placeholder="Ou tapez / dictez avec le micro du clavier : pièce changée, durée, devis à faire…")
        if st.button("✓  J'ai fini", type="primary", width="stretch", disabled=not text.strip()):
            with st.spinner("Envoi au bureau"):
                st.session_state["t_report"] = flows.submit_report(tech=tech, tech_name=tname, job=job, text=text, brand=brand)
            st.rerun()
