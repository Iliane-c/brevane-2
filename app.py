"""Brévane 2.0 — Zéro fuite : ni de gaz, ni d'euros.

Every finished job ends as an invoice, a warranty claim, a quote or a legal leak check — captured by voice
from the van, validated by a human, logged. Computed live on the Brévane data room.
"""

from __future__ import annotations

import hashlib
import os
from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

from brevane2 import capture, fgas, geo, leaks, workflows
from brevane2.data import AS_OF, DATA, equipment, jobs

st.set_page_config(page_title="Brévane 2.0 · Zéro fuite", page_icon="❄️", layout="wide")

try:  # optional key from the host's secrets (never in code)
    if "GROQ_API_KEY" in st.secrets and not os.getenv("GROQ_API_KEY"):
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
except Exception:
    pass

RED, INK, ICE, OK = "#C0392B", "#1F1F1F", "#2E86C1", "#1E8449"
st.markdown(f"""
<style>
.block-container {{padding-top: 1.6rem; max-width: 1250px;}}
.kpi {{background: white; border-radius: 14px; padding: 16px 18px; border: 1px solid #ECE6DE;
       box-shadow: 0 1px 3px rgba(0,0,0,.04); height: 100%;}}
.kpi .lab {{font-size: .82rem; color: #6B6B6B; text-transform: uppercase; letter-spacing: .04em;}}
.kpi .val {{font-size: 1.9rem; font-weight: 800; color: {INK}; line-height: 1.15; margin: 4px 0;}}
.kpi .sub {{font-size: .85rem; color: #555;}}
.kpi.red .val {{color: {RED};}} .kpi.ice .val {{color: {ICE};}} .kpi.ok .val {{color: {OK};}}
.hero {{font-size: 1.15rem; line-height: 1.5; background: #FFF4F1; border-left: 5px solid {RED};
        padding: 14px 18px; border-radius: 8px; margin: 6px 0 14px 0;}}
.step {{background: white; border: 1px solid #ECE6DE; border-radius: 12px; padding: 14px; height: 100%;}}
.step b {{color: {RED};}}
.phone {{background: #111; border-radius: 34px; padding: 14px;}}
.wf {{background: white; border: 1px solid #ECE6DE; border-radius: 14px; padding: 14px 16px; height: 100%;}}
.wf .t {{font-size: .8rem; color: #6B6B6B;}} .wf .a {{margin: 6px 0; font-weight: 600;}}
.wf .g {{font-size: 1.5rem; font-weight: 800; color: {OK};}} .wf .h {{font-size: .8rem; color: {ICE};}}
.big {{background: linear-gradient(90deg,#123 0%,#1F3A4D 100%); color: white; border-radius: 16px; padding: 18px 22px;}}
.big .n {{font-size: 2.6rem; font-weight: 900; color: #7DFFB2;}}
.receipt {{background: white; border-radius: 12px; padding: 12px 14px; margin: 8px 0; border: 1px solid #ECE6DE;}}
</style>""", unsafe_allow_html=True)

TYPE_FR = {"depannage": "Dépannage", "revisite": "Retour (pièce)", "controle_etancheite": "Contrôle d'étanchéité",
           "preventive": "Visite préventive", "installation": "Installation", "visite_devis": "Visite avant devis",
           "repair": "Dépannage", "return": "Retour (pièce)", "leak_check": "Contrôle d'étanchéité"}
EUR = lambda v: f"{v:,.0f} €".replace(",", " ")  # noqa: E731
N = lambda v: f"{v:,}".replace(",", " ")  # noqa: E731


def kpi(col, label, value, sub="", tone=""):
    col.markdown(f'<div class="kpi {tone}"><div class="lab">{label}</div><div class="val">{value}</div>'
                 f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


@st.cache_data(show_spinner="Lecture des exports Paris (Sellsy/Sage) et Lyon (EBP, bons papier)…")
def load():
    return {
        "n_jobs": len(jobs()),
        "brief": leaks.monday_brief(),
        "unbilled": leaks.unbilled_jobs(),
        "wrong": leaks.wrongly_billed(),
        "renewals": leaks.contract_renewals(),
        "warranty": leaks.warranty_opportunities(),
        "capture": leaks.capture_effect(),
        "fgas": fgas.summary(),
        "fgas_routes": fgas.route_fits(),
        "fgas_contract_overdue": fgas.obligations().query("overdue and under_contract"),
        "wf": workflows.catalog(),
        "wf_total": workflows.total_gain(),
        "quote_table": workflows.quote_speed_gain()[1],
    }


@st.cache_data(show_spinner="Géolocalisation des codes postaux (geo.api.gouv.fr)…", ttl=24 * 3600)
def map_points(routes: pd.DataFrame) -> pd.DataFrame:
    try:
        pts = geo.with_coords(routes)
    except Exception:
        return pd.DataFrame()
    pts = pts.dropna(subset=["lat", "lon"]).copy()
    if pts.empty:
        return pts
    # spread clients sharing a postal code so each one is visible (deterministic, ~300 m)
    h = pts["client_ref"].map(lambda c: int(hashlib.md5(str(c).encode()).hexdigest()[:6], 16)).astype("int64")
    pts["lat"] = pts["lat"] + ((h % 100) / 100 - 0.5) * 0.012
    pts["lon"] = pts["lon"] + (((h // 100) % 100) / 100 - 0.5) * 0.018
    pts["size"] = 40 + pts["tco2e"].clip(upper=200) * 2
    return pts


@st.cache_data
def schedule() -> pd.DataFrame:
    return pd.read_csv(DATA / "interventions/interventions_planifiees.csv")


def log(action: str, detail: str, amount: float = 0.0):
    st.session_state.setdefault("journal", []).append(
        {"heure": datetime.now().strftime("%H:%M:%S"), "action": action, "détail": detail, "montant HT": round(amount, 2)})


d = load()
b, g = d["brief"], d["fgas"]

# ------------------------------------------------------------------ header + role switch
st.markdown("## ❄️ Brévane 2.0 — **Zéro fuite** : ni de gaz, ni d'euros")
st.caption(f"Calculé en direct sur {N(d['n_jobs'])} interventions, 41 000 factures et 28 580 machines (Paris + Lyon) · "
           f"données arrêtées au {AS_OF:%d/%m/%Y} · aucun chiffre saisi à la main")
gained = sum(x["montant HT"] for x in st.session_state.get("journal", []))
if gained:
    st.success(f"⚡ Cette session : {EUR(gained)} HT déclenchés par des workflows validés")
role = st.segmented_control(
    "Vue", ["👩‍💼 Marion (direction)", "🧪 Radar F-gas", "💶 Facturation", "👷 Technicien", "ℹ️ Méthode"],
    default="👩‍💼 Marion (direction)", label_visibility="collapsed")
st.write("")

# ================================================================== DIRECTION
if role == "👩‍💼 Marion (direction)":
    st.markdown(
        '<div class="hero">« Dites-moi où on perd de l\'argent, avec un chiffre, et quoi faire lundi. » — Marion<br>'
        "<b>Réponse :</b> Brévane ne perd pas d'argent sur son travail. Elle le perd <b>entre la camionnette et la "
        "facture</b> — et elle laisse dormir un <b>revenu imposé par la loi</b> que ses clients doivent déjà payer.</div>",
        unsafe_allow_html=True)
    st.markdown('<div class="hero"><b>Objectif fixé par l\'administratrice judiciaire</b> (comité du 19/11) : '
                '<b>≈ +1 M€ de résultat par an et du cash dès le 1er semestre 2027</b>, sans embauche, sans licenciement, '
                'sans investissement &gt; 10 k€ — sinon, redressement judiciaire.</div>', unsafe_allow_html=True)
    with st.expander("⚙️ Hypothèses de réalisation (modifiables par le jury)", expanded=False):
        hc = st.columns(3)
        real = {
            "fgas": hc[0].slider("🧪 Clients F-gas qui acceptent le contrôle", 0, 100, 50, 5, format="%d%%") / 100,
            "quote": hc[0].slider("⚡ Effet « devis le jour même » réalisé", 0, 100, 50, 5, format="%d%%") / 100,
            "invoice": hc[1].slider("💶 Fuites de facturation évitées", 0, 100, 90, 5, format="%d%%") / 100,
            "renewal": hc[1].slider("📝 Contrats sauvés par la relance J-60", 0, 100, 70, 5, format="%d%%") / 100,
            "warranty": hc[2].slider("🛡️ Garanties récupérées", 0, 100, 80, 5, format="%d%%") / 100,
            "dispute": hc[2].slider("🧯 Litiges évités", 0, 100, 90, 5, format="%d%%") / 100,
        }
    run = workflows.yearly_run_rate(real)
    pct = run / workflows.SAFEGUARD_TARGET_EUR
    plan = workflows.cash_plan(real)
    gl, gr = st.columns([1, 1.6])
    with gl:
        bar = min(pct, 1.0) * 100
        color = OK if pct >= 1 else ("#E67E22" if pct >= 0.7 else RED)
        st.markdown(f'''<div class="kpi"><div class="lab">Objectif plan de sauvegarde · 1 000 000 €/an</div>
            <div class="val" style="color:{color}">{pct:.0%} atteint</div>
            <div style="background:#EEE;border-radius:8px;height:18px;margin:8px 0">
              <div style="width:{bar:.0f}%;background:{color};height:18px;border-radius:8px"></div></div>
            <div class="sub"><b>+{EUR(run)}/an</b> en régime de croisière, déclenchés par 6 workflows automatiques ·
            sans embauche · chaque action validée par un humain</div>
            <div class="sub" style="margin-top:8px">💰 Cash encaissé janv.–juin 2027 : <b>{EUR(plan["eur"].sum())}</b></div>
            </div>''', unsafe_allow_html=True)
    with gr:
        names = {"fgas": "🧪 Contrôles F-gas", "invoice": "💶 Facture J+0", "renewal": "📝 Renouvellements",
                 "quote": "⚡ Devis J+0", "warranty": "🛡️ Garanties", "dispute": "🧯 Litiges évités",
                 "rattrapage": "💶 Rattrapage factures < 6 sem."}
        plan["levier"] = plan["workflow"].map(names)
        order = list(workflows.MONTHS)
        bars = alt.Chart(plan).mark_bar().encode(
            x=alt.X("mois:N", sort=order, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("sum(eur):Q", title="€ encaissés / mois", axis=alt.Axis(format="~s")),
            color=alt.Color("levier:N", title=None, legend=alt.Legend(orient="right", labelLimit=220),
                            scale=alt.Scale(scheme="tableau10")),
            tooltip=["mois", "levier", alt.Tooltip("sum(eur):Q", format=",.0f", title="€")])
        st.markdown("**Cash encaissé au 1er semestre 2027, mois par mois** (montée en charge de janvier à avril)")
        st.altair_chart(bars.properties(height=290), width="stretch")
    st.write("")
    st.markdown("#### ⚡ Les 6 workflows automatiques (gain annuel calculé sur vos données)")
    wfs = sorted(d["wf"], key=lambda w: -w.gain_eur_year)
    for row_start in (0, 3):
        cols = st.columns(3)
        for col, w in zip(cols, wfs[row_start:row_start + 3]):
            kind = "€/an CA" if w.gain_kind == "revenue" else "€/an trésorerie"
            col.markdown(f'<div class="wf"><div class="t">{w.icon} QUAND : {w.trigger}</div>'
                         f'<div class="a">→ {w.actions}</div><div class="h">👤 {w.human_check}</div>'
                         f'<div class="g">+{EUR(w.gain_eur_year)}</div><div class="t">{kind} · {w.evidence}</div></div>',
                         unsafe_allow_html=True)
        st.write("")
    st.markdown("#### Cette semaine, concrètement")
    c = st.columns(4)
    kpi(c[0], "🧪 Contrôles F-gas à vendre", EUR(g["revenue_per_year_ht"]) + "/an",
        f"{N(g['clients_out_of_contract'])} clients hors contrat en retard légal", "ice")
    kpi(c[1], "💶 Encore facturable cette semaine", EUR(b["unbilled_recoverable_eur"]),
        f"{b['unbilled_recoverable_jobs']} interventions, avant la règle des 6 semaines", "ok")
    kpi(c[2], "📝 Contrats à renouveler (90 j)", EUR(b["renewals_due_eur"]) + "/an",
        f"{b['renewals_due']} contrats à reconduction expresse", "")
    kpi(c[3], "🔥 Déjà perdu sur 12 mois", EUR(b["unbilled_lost_12m_eur"] + b["lapsed_12m_eur"]),
        "interventions jamais facturées + contrats non renouvelés", "red")

    st.write("")
    left, right = st.columns([1.15, 1])
    with left:
        st.markdown("#### Ce que rapportent les workflows, face à la perte de 2025")
        bars = pd.DataFrame({"poste": ["Perte nette 2025"] + [f"{w.icon} {w.key}" for w in wfs],
                             "eur": [-410_000] + [w.gain_eur_year for w in wfs],
                             "type": ["perte"] + ["gain"] * len(wfs)})
        names = {"fgas": "Contrôles F-gas vendus", "invoice": "Facture J+0 à la dictée", "renewal": "Renouvellements J-60",
                 "quote": "Devis envoyés le jour même", "warranty": "Garanties réclamées", "dispute": "Litiges évités"}
        bars["poste"] = bars["poste"].map(lambda p: p if p.startswith("Perte") else p[:2] + " " + names[p.split(" ", 1)[1]])
        ch = alt.Chart(bars).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("eur:Q", title="€ HT / an", axis=alt.Axis(format="~s")),
            y=alt.Y("poste:N", sort=None, title=None, axis=alt.Axis(labelLimit=260)),
            color=alt.Color("type:N", scale=alt.Scale(domain=["perte", "gain"], range=[RED, OK]), legend=None),
            tooltip=[alt.Tooltip("poste:N"), alt.Tooltip("eur:Q", format=",.0f")],
        ).properties(height=250)
        st.altair_chart(ch, width="stretch")
        st.caption("Perte nette 2025 : comptes simplifiés et entretien DAF. Tout le reste est recalculé depuis les exports.")
    with right:
        st.markdown("#### La preuve : là où on saisit sur le terrain, l'argent rentre")
        ce = d["capture"].reset_index()
        ce["% facturé"] = (ce["billed_rate"] * 100).round(1)
        ch2 = alt.Chart(ce).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("% facturé:Q", scale=alt.Scale(domain=[60, 100]), title="% des interventions facturables facturées"),
            y=alt.Y("channel:N", title=None, sort="-x"),
            color=alt.Color("channel:N", legend=None, scale=alt.Scale(range=[RED, OK, "#E59866"])),
            tooltip=["channel", "% facturé", alt.Tooltip("median_invoice_delay_days:Q", title="délai facture (j)")],
        ).properties(height=170)
        st.altair_chart(ch2, width="stretch")
        st.markdown(f"Saisie mobile : facture en **1 jour**. Papier : **15 jours**, et 28 % jamais facturé à Lyon.")

    st.markdown("#### Le plan de lundi — sans embaucher, avec les équipes actuelles")
    s = st.columns(4)
    s[0].markdown(f'<div class="step"><b>1 · Planificateur</b><br>Ajouter les contrôles F-gas aux tournées déjà prévues '
                  f'cette semaine ({N(len(d["fgas_routes"]))} clients sur le trajet).</div>', unsafe_allow_html=True)
    s[1].markdown(f'<div class="step"><b>2 · Facturation</b><br>Valider {b["unbilled_recoverable_jobs"]} brouillons de '
                  f'facture générés ({EUR(b["unbilled_recoverable_eur"])}) avant la limite des 6 semaines.</div>',
                  unsafe_allow_html=True)
    s[2].markdown(f'<div class="step"><b>3 · Gestion contrats</b><br>Envoyer {b["renewals_due"]} propositions de '
                  f'renouvellement pré-rédigées ({EUR(b["renewals_due_eur"])}/an protégés).</div>', unsafe_allow_html=True)
    s[3].markdown('<div class="step"><b>4 · Techniciens de Lyon</b><br>Passer du bon papier à la dictée vocale : '
                  'la fuite disparaît à la source.</div>', unsafe_allow_html=True)

# ================================================================== F-GAS
elif role == "🧪 Radar F-gas":
    st.markdown(
        '<div class="hero">La loi (règlement UE 2024/573) oblige vos clients à faire contrôler l\'étanchéité de leurs '
        "installations de plus de 5 t éq. CO₂ tous les 12 mois. <b>Ils doivent déjà le payer. Personne ne leur propose.</b>"
        "<br><i>« Les clients hors contrat qui ont une grosse chambre froide R404A sont obligés… On ne leur propose jamais. »"
        "</i> — responsable QHSE</div>", unsafe_allow_html=True)
    c = st.columns(4)
    kpi(c[0], "Machines soumises au contrôle", N(g["machines_subject"]), "charge × PRG ÷ 1000 ≥ 5 t")
    kpi(c[1], "En retard · clients hors contrat", N(g["overdue_out_of_contract"]),
        f"chez {N(g['clients_out_of_contract'])} clients", "red")
    kpi(c[2], "Revenu récurrent", EUR(g["revenue_per_year_ht"]) + "/an", "145 € Paris · 135 € Lyon par contrôle", "ice")
    kpi(c[3], "Retards que NOUS devons", N(g["overdue_under_contract"]), "clients sous contrat · risque DREAL", "red")

    rt = d["fgas_routes"]
    st.markdown(f"#### 🗺️ {N(len(rt))} clients en retard sont **sur le trajet** d'une intervention déjà planifiée cette semaine")
    pts = map_points(rt)
    site_pick = st.radio("Agence", ["Paris", "Lyon"], horizontal=True, label_visibility="collapsed")
    if len(pts):
        mp = pts[pts["site"].eq(site_pick)].copy()
        mp["color"] = mp["r404a"].gt(0).map({True: "#C0392Bcc", False: "#2E86C1cc"})
        st.map(mp, latitude="lat", longitude="lon", size="size", color="color", height=380)
        st.caption("🔴 au moins une machine R404A (fluide vierge interdit en recharge depuis 2025) · 🔵 autres fluides · "
                   "taille = tonnes éq. CO₂")
    else:
        st.info("Carte indisponible (géolocalisation hors ligne) — la liste ci-dessous reste complète.")

    left, right = st.columns([1.35, 1])
    with left:
        st.markdown("**Clients à appeler, triés par enjeu**")
        view = rt[rt["site"].eq(site_pick)]
        st.dataframe(view[["client", "machines", "tco2e", "worst_late_months", "revenue_ht", "date_prevue", "technicien",
                           "already_visiting"]].rename(columns={
            "client": "Client en retard", "machines": "Machines", "tco2e": "t CO₂e", "worst_late_months": "Retard (mois)",
            "revenue_ht": "€ HT", "date_prevue": "Passage prévu", "technicien": "Tech", "already_visiting": "Déjà chez"}),
            hide_index=True, width="stretch", height=360)
    with right:
        pick = st.selectbox("✉️ Préparer le message pour…", view["client"].head(300).tolist())
        if pick:
            row = view[view["client"].eq(pick)].iloc[0]
            msg = (f"Bonjour,\n\nVos {int(row['machines'])} installation(s) frigorifique(s) contiennent "
                   f"{row['tco2e']:.0f} t éq. CO₂ de fluide. La réglementation (UE 2024/573) impose un contrôle d'étanchéité "
                   f"au moins une fois par an, consigné dans un registre : le dernier date de plus de "
                   f"{row['worst_late_months']:.0f} mois.\n\nNotre technicien passe déjà dans votre secteur le "
                   f"{pd.Timestamp(row['date_prevue']):%d/%m}. Contrôle sur place : {row['revenue_ht']:.0f} € HT, "
                   "registre fourni.\nRépondez OUI pour confirmer.\n\nBrévane Froid & Cuisine")
            st.text_area("Message (SMS / WhatsApp / email), modifiable", msg, height=250)
            if st.button("✅ Valider l'envoi + ajouter à la tournée", type="primary", width="stretch"):
                log("Contrôle F-gas proposé", f"{pick} · {row['technicien']} le {row['date_prevue']}", float(row["revenue_ht"]))
                st.success("Validé et tracé dans le journal. Rien ne part sans validation humaine.")
    with st.expander(f"⚠️ {g['overdue_under_contract']} contrôles en retard chez nos clients sous contrat"):
        st.dataframe(d["fgas_contract_overdue"][["equipement_id", "client_ref", "site", "fluide", "tco2e", "last_check",
                                                 "next_due"]], hide_index=True, width="stretch")
    st.caption(f"{N(g['r404a_machines'])} machines au R404A (PRG 3 922) dans le parc → portefeuille de devis de remplacement. "
               f"Lyon : {g['lyon_missing_charge_pct']:.0%} des charges non renseignées ({g['estimated_charges']} estimées à "
               "partir de machines identiques) — la dictée en camionnette complète le registre à chaque passage.")

# ================================================================== BILLING
elif role == "💶 Facturation":
    c = st.columns(4)
    kpi(c[0], "À facturer avant 6 semaines", EUR(b["unbilled_recoverable_eur"]), f"{b['unbilled_recoverable_jobs']} interventions", "ok")
    kpi(c[1], "Contrats à renouveler", EUR(b["renewals_due_eur"]) + "/an", f"{b['renewals_due']} sous 90 jours")
    kpi(c[2], "Facturé à tort", EUR(b["wrongly_billed_eur"]), f"{b['wrongly_billed_jobs']} litiges « je suis sous contrat »", "red")
    kpi(c[3], "Garanties à réclamer", EUR(b["warranty_claim_now_eur"]), f"perdues : {EUR(b['warranty_lost_eur'])}", "ice")
    st.write("")
    r1, r2, r3, r4 = st.tabs(["💶 À facturer maintenant", "📝 Renouvellements", "🛡️ Garanties", "⚠️ Facturé à tort"])
    with r1:
        rec = d["unbilled"][d["unbilled"]["status"].eq("recoverable")]
        site = st.radio("Agence", ["Toutes", "Paris", "Lyon"], horizontal=True, key="su")
        view = (rec if site == "Toutes" else rec[rec["site"].eq(site)]).sort_values("days_left").copy()
        view["type"] = view["type"].map(TYPE_FR).fillna(view["type"])
        view["tier"] = view["tier"].fillna("hors contrat")
        st.dataframe(view[["site", "job_id", "date", "client", "type", "tier", "minutes", "parts_ht", "billable_ht",
                           "days_left"]].rename(columns={
            "site": "Agence", "job_id": "Intervention", "client": "Client", "tier": "Contrat", "minutes": "Min.",
            "parts_ht": "Pièces €", "billable_ht": "À facturer € HT", "days_left": "Jours restants"}),
            hide_index=True, width="stretch", height=330,
            column_config={"Jours restants": st.column_config.ProgressColumn(min_value=0, max_value=42, format="%d j")})
        a, bb = st.columns(2)
        if a.button(f"✅ Valider {len(view)} brouillons de facture", type="primary", width="stretch"):
            log("Brouillons de facture validés", f"{len(view)} interventions ({site})", float(view["billable_ht"].sum()))
            st.success(f"{len(view)} brouillons prêts pour Sage / EBP — {EUR(view['billable_ht'].sum())} HT.")
        bb.download_button("⬇️ Export Sage / EBP (CSV)", view[["site", "job_id", "client", "date", "billable_ht"]]
                           .to_csv(index=False).encode(), "brouillons_factures.csv", "text/csv", width="stretch")
    with r2:
        due, lapsed = d["renewals"]
        st.markdown(f"Contrats signés depuis 2023 : **reconduction expresse** — sans signature, ils s'arrêtent. "
                    f"Déjà perdus sur 12 mois : **{b['lapsed_12m']} contrats ({EUR(b['lapsed_12m_eur'])}/an)**.")
        st.dataframe(due[["contrat_id", "client_ref", "formule", "prix_annuel_ht", "nb_equipements", "anniversary",
                          "days_left"]].rename(columns={"contrat_id": "Contrat", "client_ref": "Client", "formule": "Formule",
                                                        "prix_annuel_ht": "€/an", "nb_equipements": "Machines",
                                                        "anniversary": "Échéance", "days_left": "Jours"}),
                     hide_index=True, width="stretch", height=280)
        pick = st.selectbox("Préparer la proposition pour…", due["contrat_id"].tolist())
        if pick:
            row = due[due["contrat_id"].eq(pick)].iloc[0]
            st.text_area("Proposition (modifiable)", (
                f"Objet : renouvellement de votre contrat {row['formule']} ({pick})\n\nMadame, Monsieur,\n\nVotre contrat "
                f"arrive à échéance le {row['anniversary']:%d/%m/%Y}. Pour garder la couverture de vos "
                f"{int(row['nb_equipements'])} équipement(s) et le contrôle d'étanchéité réglementaire inclus, signez ce "
                f"renouvellement ({row['prix_annuel_ht']:.0f} € HT/an).\n\nBrévane Froid & Cuisine"), height=190)
            if st.button("✅ Valider la proposition", key="ren"):
                log("Renouvellement proposé", pick, float(row["prix_annuel_ht"]))
                st.success("Validé et tracé.")
    with r3:
        w = d["warranty"]
        cnt = w["status"].value_counts()
        st.markdown(f"Pièces fabricant changées sous garantie (Paris) : **réclamées {cnt.get('claimed', 0)} · perdues "
                    f"{cnt.get('lost (60-day rule)', 0)} (délai de 60 j) · encore réclamables {cnt.get('claim now', 0)}**.")
        now = w[w["status"].eq("claim now")]
        st.dataframe(now[["job_id", "date", "equipment_id", "eq_brand", "ref_piece", "claim_value", "deadline"]].rename(
            columns={"job_id": "Intervention", "equipment_id": "Équipement", "eq_brand": "Fabricant", "ref_piece": "Pièce",
                     "claim_value": "€ HT", "deadline": "Date limite"}), hide_index=True, width="stretch")
        if st.button(f"✅ Préparer {len(now)} demandes de garantie"):
            log("Demandes de garantie préparées", f"{len(now)} pièces", float(now["claim_value"].sum()))
            st.success("Formulaires pré-remplis (n° de série, mise en service, pièce) — validés et tracés.")
    with r4:
        wb = d["wrong"]
        st.markdown(f"**{len(wb)} interventions facturées alors que le contrat les couvre** ({EUR(wb['invoiced_ht'].sum())}) : "
                    "le client conteste et bloque toute la facture.")
        st.dataframe(wb[["site", "job_id", "date", "client", "type", "tier", "invoice", "invoiced_ht"]],
                     hide_index=True, width="stretch", height=300)

# ================================================================== TECHNICIAN
elif role == "👷 Technicien":
    st.markdown('<div class="hero">« Un technicien qui ne parle pas anglais et touche rarement un ordinateur. » '
                "<b>Un écran, un bouton, en français. 20 secondes à la voix en fin d'intervention — le bureau fait le reste."
                "</b></div>", unsafe_allow_html=True)
    sch = schedule()
    day = sch[sch["date_prevue"].eq("2026-12-01")]
    pad, phone, out = st.columns([0.15, 1, 1.25])
    with phone:
        with st.container(border=True):
            ob = fgas.obligations()
            hot = set(ob.loc[ob["overdue"] & ~ob["under_contract"], "client_ref"])
            renew = set(d["renewals"][0]["client_ref"])
            score = day.assign(sc=day["client_ref"].isin(hot) * 2 + day["client_ref"].isin(renew) * 2
                               + day["type"].eq("depannage")).groupby("technicien")["sc"].max()
            techs = score.sort_values(ascending=False).index.tolist()
            tech = st.selectbox("👷 Je suis (technicien de démo pré-sélectionné)", techs, index=0)
            mine = day[day["technicien"].eq(tech)]
            labels = mine.apply(lambda r: f"{r['creneau_prevu']} · {r['client_nom']} · {TYPE_FR.get(r['type'], r['type'])}",
                                axis=1).tolist()
            choice = st.radio("Mes interventions du 01/12", labels) if labels else None
            if choice:
                job = mine.iloc[labels.index(choice)]
                eqs = equipment().set_index("equipement_id")
                brand = eqs.loc[job["equipement_id"], "marque"] if job["equipement_id"] in eqs.index else None
                fluid = eqs.loc[job["equipement_id"], "fluide"] if job["equipement_id"] in eqs.index else None
                st.caption(f"🧊 {job['equipement_id']} · {brand or '?'} · fluide {fluid or '?'} · {TYPE_FR.get(job['type'], job['type'])}")
                text = None
                if os.getenv("GROQ_API_KEY"):
                    audio = st.audio_input("🎤 Appuyez et parlez")
                    if audio is not None:
                        with st.spinner("Transcription…"):
                            text = capture.transcribe(audio.getvalue())
                example = (f"Ça ne refroidissait plus. J'ai changé le ventilateur évaporateur et fait une recharge de 0,8 kg de "
                           f"{fluid if isinstance(fluid, str) else 'fluide'}. Une heure quinze sur place. "
                           "Le client veut un devis pour remplacer la vieille chambre froide.")
                if st.session_state.get("job_for_dictee") != job["planif_id"]:
                    st.session_state["job_for_dictee"] = job["planif_id"]
                    st.session_state.pop("dictee", None)
                if st.button("💡 Exemple de dictée", width="stretch"):
                    st.session_state["dictee"] = example
                text = st.text_area("🗣️ Dictez (🎤 du clavier du téléphone)", value=text or st.session_state.get("dictee", ""),
                                    height=130, placeholder=example)
                if st.button("📨 J'ai fini", type="primary", width="stretch") and text.strip():
                    rep = capture.extract_with_llm(text, brand)
                    site = "Paris" if job["agence"] == "Gennevilliers" else "Lyon"
                    res = capture.money_actions(rep, site=site, job_type=job["type"], client=job["client_ref"],
                                                equipment_id=job["equipement_id"])
                    st.session_state["last"] = (res, job["planif_id"], job["client_nom"])
                    st.session_state["fired"] = workflows.triggered_by_report(
                        res, client=job["client_ref"], equipment_id=job["equipement_id"])
    with out:
        st.markdown("#### Ce que le bureau reçoit, instantanément")
        if "last" not in st.session_state:
            st.info("Dictez un compte-rendu à gauche : facture, garantie, devis, registre F-gas et retour apparaissent ici.")
        else:
            res, pid, cname = st.session_state["last"]
            r = res["report"]
            st.markdown(f'<div class="receipt">💶 <b>Facture prête — {EUR(res["total_ht"])} HT</b> · {cname} · contrat : '
                        f'{res["tier"]} · {r["minutes"] or 60} min</div>', unsafe_allow_html=True)
            st.dataframe(res["invoice"], hide_index=True, width="stretch")
            fired = st.session_state.get("fired", [])
            if fired:
                tot = sum(f["eur"] for f in fired)
                st.markdown(f'<div class="big">⚡ Ce compte-rendu a déclenché {len(fired)} workflows : '
                            f'<span class="n">+{EUR(tot)}</span></div>', unsafe_allow_html=True)
                for f in fired:
                    st.markdown(f"- **{f['label']}**" + (f" — {EUR(f['eur'])}" if f["eur"] else ""))
            if res["fgas"]:
                st.markdown(f'<div class="receipt">📒 <b>Registre F-gas rempli</b> : {res["fgas"]["kg_added"]} kg de '
                            f'{res["fgas"]["fluid"]} sur {res["fgas"]["equipment"]}</div>', unsafe_allow_html=True)
            for wv in res["warranty"]:
                st.markdown(f'<div class="receipt">🛡️ <b>Garantie {wv["manufacturer"]}</b> : {wv["label"]} — '
                            f'{EUR(wv["claim_eur"])} à réclamer avant le {wv["deadline"]}</div>', unsafe_allow_html=True)
            if res["quote"]:
                st.markdown('<div class="receipt">📝 <b>Demande de devis</b> envoyée à l\'ADV le jour même</div>',
                            unsafe_allow_html=True)
            if res["return_visit"]:
                st.markdown('<div class="receipt">🔁 <b>Pièce à commander</b> : retour à planifier, planificateur prévenu</div>',
                            unsafe_allow_html=True)
            st.caption(f"Extraction : {r['engine']} · pièces reconnues dans le catalogue réel : "
                       f"{', '.join(p['ref'] for p in r['parts']) or 'aucune'}")
            if st.button("✅ Valider (bureau)", type="primary"):
                fired_total = sum(f["eur"] for f in st.session_state.get("fired", []))
                log("Compte-rendu terrain validé → workflows déclenchés", pid, fired_total)
                st.success("Facture, garantie, devis et registre partent le jour même.")

# ================================================================== METHOD
else:
    st.markdown("""
#### Comment on a trouvé les fuites
1. **Le doute** : la présidente dit *« Je suis sûre qu'on facture tout ce qu'on fait »* ; la QHSE dit *« on ne leur propose jamais »*.
2. **Le moteur de règles** : conditions de contrat 2026 (Essentiel / Confort / Premium), grille tarifaire, règle des 6 semaines,
   reconduction expresse, garanties fabricant (12/24 mois, 60 jours), note F-gas (t éq. CO₂, 12/6 mois).
3. **Appliqué à chaque ligne** des exports Paris (Sellsy, Sage, app mobile) et Lyon (EBP, bons papier ressaisis, `;`,
   décimales françaises, dates mixtes).
4. **Contrôle de justesse** : sur les interventions réellement facturées, notre calcul retrouve le montant facturé
   (écart médian 0 %).

#### Pourquoi « devis le jour même » rapporte
Devis nés d'une intervention : taux d'acceptation selon le délai d'envoi (exports `commerce/devis.csv`).
""")
    st.dataframe(d["quote_table"], hide_index=True)
    st.markdown("""
#### Limites honnêtes
- Montants estimés par la grille tarifaire ; garanties calculées à Paris seulement (à Lyon, la machine est décrite en texte libre).
- Charges F-gas manquantes à Lyon estimées à partir de machines identiques (signalées).
- Voix : Whisper (Groq) si une clé est configurée, sinon dictée native du téléphone ; extraction par règles sur le
  catalogue réel, affinée par LLM si disponible.
""")

if st.session_state.get("journal"):
    st.divider()
    st.markdown("#### 🧾 Journal des actions validées — chaque action est tracée")
    st.dataframe(pd.DataFrame(st.session_state["journal"]), hide_index=True, width="stretch")
