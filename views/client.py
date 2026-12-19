"""Brévane OS, customer surface: the restaurant owner's WhatsApp-like channel."""

from __future__ import annotations

import streamlit as st

from brevane2 import bus, flows
from brevane2.ui import brand

st.markdown('<div style="text-align:center;color:#94A3B8;font-size:12px;margin-bottom:8px">Canal client · '
            'démonstration du message reçu par le restaurateur</div>', unsafe_allow_html=True)


@st.fragment(run_every=2)
def channel():
    msgs = bus.rows(kind="message", limit=50)
    with st.container(key="wa"):
        if not msgs:
            st.markdown(f'<div class="wahead"><div class="av">{brand.mark(36, tile=False)}</div><div><div class="n">Brévane Froid & Cuisine</div>'
                        '<div class="s">en ligne</div></div></div><div class="msg sys">Aucun message pour l\'instant. '
                        'Quand le bureau valide une proposition, elle arrive ici.</div>', unsafe_allow_html=True)
            return
        opts = {m["id"]: m for m in msgs}
        mid = st.session_state.get("c_msg")
        if mid not in opts:
            mid = msgs[0]["id"]
        if len(msgs) > 1:
            mid = st.selectbox("Conversation", list(opts), index=list(opts).index(mid), key="c_pick",
                               format_func=lambda k: opts[k]["data"].get("client", opts[k]["ref"]), label_visibility="collapsed")
        st.session_state["c_msg"] = mid
        m = bus.get(mid)
        who = m["data"].get("client", m["ref"])
        st.markdown(f'<div class="wahead"><div class="av">{brand.mark(36, tile=False)}</div><div><div class="n">Brévane Froid & Cuisine</div>'
                    f'<div class="s">conversation avec {who}</div></div></div>'
                    f'<div class="msg in">{m["detail"].replace(chr(10), "<br>")}<span class="tm">{m["ts"][:5]}</span></div>',
                    unsafe_allow_html=True)
        if m["status"] == "répondu":
            first = str(m["data"].get("tech_name", "")).split(" ")[0]
            st.markdown(f'<div class="msg out">OUI<span class="tm">✓✓</span></div>'
                        f'<div class="msg in">C\'est réservé. {first} fait le contrôle {m["data"].get("when", "")}. '
                        f'Le registre F-gas vous sera envoyé ensuite.<span class="tm">✓</span></div>', unsafe_allow_html=True)
        elif m["status"] == "décliné":
            st.markdown('<div class="msg out">Pas maintenant<span class="tm">✓✓</span></div>', unsafe_allow_html=True)
        else:
            a, b = st.columns(2)
            if a.button("OUI", type="primary", width="stretch", key=f"yes{mid}"):
                flows.client_yes(m)
                st.rerun(scope="fragment")
            if b.button("Pas maintenant", width="stretch", key=f"no{mid}"):
                bus.set_status(mid, "décliné")
                bus.emit("reply", source="client", ref=m["ref"], title=f"{who} décline pour l'instant", status="non", parent=mid)
                st.rerun(scope="fragment")


channel()
