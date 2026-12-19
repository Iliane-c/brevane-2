"""Brévane OS: one app, three surfaces sharing one event journal.

/bureau   office: replay of November, live feed, agent approvals, Marion's cockpit, F-gas radar, billing
/terrain  field app for technicians (phone): pick today's job, dictate, "J'ai fini"
/client   customer channel (WhatsApp-like): the customer answers the agent's proposal

Every figure is computed from data/; every action is written to the shared journal (shadow mode, no ERP write).
"""

from __future__ import annotations

import os

import streamlit as st

from brevane2.ui import brand, style

st.set_page_config(page_title="Brévane OS", page_icon=str(brand.FAVICON) if brand.FAVICON.exists() else "❄️",
                   layout="wide")

try:  # optional key from the host's secrets (never in code)
    if "GROQ_API_KEY" in st.secrets and not os.getenv("GROQ_API_KEY"):
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
except Exception:
    pass

style.inject()

# Demo mode (?demo=1): shows the demo helpers (QR codes, reset, examples, simulated customer reply).
# Without it, the app is the product as Brévane would use it. Kept for the session across the three pages.
if st.query_params.get("demo") == "1":
    st.session_state["demo"] = True
elif st.query_params.get("demo") == "0":
    st.session_state["demo"] = False

pages = [
    st.Page("views/bureau.py", title="Bureau", url_path="bureau", default=True),
    st.Page("views/terrain.py", title="Terrain", url_path="terrain"),
    st.Page("views/client.py", title="Client", url_path="client"),
]
st.navigation(pages, position="hidden").run()
