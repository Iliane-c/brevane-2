"""Brévane 2.0 — Zéro fuite. Every finished job ends as an invoice, a warranty claim or a quote.

Live app: streamlit run app.py  (deployed on Streamlit Community Cloud)
"""

from __future__ import annotations

import os
from datetime import datetime

import pandas as pd
import streamlit as st

from brevane2 import capture, fgas, leaks
from brevane2.data import AS_OF, DATA, equipment, jobs

st.set_page_config(page_title="Brévane 2.0 · Zéro fuite", page_icon="❄️", layout="wide")

# API key comes from the host's secrets, never from the code
try:
    if "GROQ_API_KEY" in st.secrets and not os.getenv("GROQ_API_KEY"):
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]
except Exception:  # no secrets file: run without the optional LLM/voice key
    pass

EUR = lambda v: f"{v:,.0f} €".replace(",", " ")  # noqa: E731


@st.cache_data(show_spinner="Lecture des exports Paris (Sage) et Lyon (EBP)…")
def load():
    j = jobs()
    return {
        "brief": leaks.monday_brief(),
        "unbilled": leaks.unbilled_jobs(),
        "wrong": leaks.wrongly_billed(),
        "renewals": leaks.contract_renewals(),
        "warranty": leaks.warranty_opportunities(),
        "capture": leaks.capture_effect(),
        "n_jobs": len(j),
        "fgas": fgas.summary(),
        "fgas_clients": fgas.clients_to_call(),
        "fgas_routes": fgas.route_fits(),
        "fgas_contract_overdue": fgas.obligations().query("overdue and under_contract"),
    }


@st.cache_data
def schedule() -> pd.DataFrame:
    return pd.read_csv(DATA / "interventions/interventions_planifiees.csv")


def log(action: str, detail: str, amount: float = 0.0):
    st.session_state.setdefault("journal", []).append(
        {"heure": datetime.now().strftime("%H:%M:%S"), "action": action, "détail": detail, "montant HT": round(amount, 2)})


d = load()
b = d["brief"]

st.title("❄️ Brévane 2.0 — Zéro fuite : ni de gaz, ni d'euros")
st.caption(f"Calculé en direct sur {d['n_jobs']:,} interventions réelles Paris + Lyon · données arrêtées au "
           f"{AS_OF:%d/%m/%Y} · aucun chiffre saisi à la main".replace(",", " "))

tab_brief, tab_gas, tab_radar, tab_van, tab_how = st.tabs(
    ["🏠 Le lundi de Marion", "🧪 Radar F-gas (nouveau revenu)", "💶 Radar argent", "🚐 Camionnette (technicien)",
     "ℹ️ Comment ça marche"])
g = d["fgas"]

# ---------------------------------------------------------------- Marion
with tab_brief:
    st.subheader("« Dites-moi où on perd de l'argent, avec un chiffre, et quoi faire lundi. »")
    st.markdown(f"**Deux fuites, un seul système.** 🧪 **Gaz** : {g['overdue_out_of_contract']:,} machines de "
                f"{g['clients_out_of_contract']:,} clients hors contrat sont en retard de contrôle d'étanchéité obligatoire "
                f"(règlement UE 2024/573) — on ne le leur propose jamais : **{EUR(g['revenue_per_year_ht'])}/an** de revenu "
                f"récurrent, réalisable avec les tournées existantes. 💶 **Argent** :".replace(",", " "))
    st.markdown(f"Brévane ne perd pas d'argent sur son travail : **elle le perd entre la camionnette et la facture.** "
                f"Sur les 12 derniers mois, **{EUR(b['unbilled_lost_12m_eur'])}** d'interventions terminées n'ont jamais "
                f"été facturées et sont désormais perdues (règle des 6 semaines), et **{b['lapsed_12m']} contrats** "
                f"({EUR(b['lapsed_12m_eur'])}/an) se sont arrêtés faute de proposition de renouvellement.")
    c0, c1, c2, c3, c4 = st.columns(5)
    c0.metric("Contrôles F-gas à vendre", EUR(g["revenue_per_year_ht"]) + "/an", f"{g['clients_out_of_contract']:,} clients".replace(",", " "))
    c1.metric("À facturer cette semaine", EUR(b["unbilled_recoverable_eur"]), f"{b['unbilled_recoverable_jobs']} interventions")
    c2.metric("Contrats à renouveler (90 j)", EUR(b["renewals_due_eur"]), f"{b['renewals_due']} contrats · /an")
    c3.metric("Facturé à tort (litiges)", EUR(b["wrongly_billed_eur"]), f"{b['wrongly_billed_jobs']} factures", delta_color="inverse")
    c4.metric("Garanties perdues (24 mois)", EUR(b["warranty_lost_eur"]), "délai de 60 j dépassé", delta_color="inverse")

    st.markdown("#### Quoi faire lundi")
    st.markdown(
        f"0. **Proposer le contrôle d'étanchéité obligatoire aux clients hors contrat** sur les tournées de la semaine "
        f"(onglet Radar F-gas) — et rattraper les {g['overdue_under_contract']} contrôles en retard que nous devons à nos "
        "clients sous contrat (risque d'inspection DREAL).\n"
        f"1. **Facturer les {b['unbilled_recoverable_jobs']} interventions encore dans les 6 semaines** "
        f"→ {EUR(b['unbilled_recoverable_eur'])} (onglet Radar, 1 clic).\n"
        f"2. **Envoyer {b['renewals_due']} propositions de renouvellement** avant échéance → protège "
        f"{EUR(b['renewals_due_eur'])}/an de revenu récurrent.\n"
        f"3. **Émettre les avoirs sur {b['wrongly_billed_jobs']} factures de clients sous contrat** → fin des litiges "
        "« je suis sous contrat » qui bloquent l'encaissement.\n"
        "4. **Passer Lyon à la dictée en camionnette** : c'est là que la fuite naît (voir ci-dessous).")

    st.markdown("#### La preuve : là où la saisie terrain existe, l'argent rentre")
    ce = d["capture"].reset_index()
    ce["% facturé"] = (ce["billed_rate"] * 100).round(1)
    col_a, col_b = st.columns([3, 2])
    col_a.bar_chart(ce.set_index("channel")["% facturé"], horizontal=True, height=220)
    col_b.dataframe(ce.rename(columns={"channel": "Canal", "jobs": "Interventions facturables",
                                       "median_invoice_delay_days": "Délai facture (j, médiane)",
                                       "unbilled_eur": "Jamais facturé (€, 24 mois)"})
                    [["Canal", "% facturé", "Délai facture (j, médiane)", "Jamais facturé (€, 24 mois)"]],
                    hide_index=True, width="stretch")
    st.caption("Facturable = règles des contrats 2026 + grille tarifaire appliquées à chaque intervention. "
               "Contrôle : sur les interventions réellement facturées, notre calcul retrouve le montant de la facture "
               "(écart médian 0 %).")


# ---------------------------------------------------------------- F-gas
with tab_gas:
    st.subheader("La loi oblige vos clients à un contrôle d'étanchéité. Personne ne le leur propose.")
    st.markdown(
        "Règlement (UE) 2024/573 et note QHSE 2026 : tout équipement de plus de **5 t éq. CO₂** "
        "(charge kg × PRG ÷ 1000) doit être contrôlé **tous les 12 mois** (6 mois au-delà de 50 t). "
        "L'obligation pèse sur le client ; pour un client hors contrat, c'est une **vente au forfait** "
        "(145 € Paris / 135 € Lyon). La QHSE : *« On ne leur propose jamais. »*")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Machines soumises", f"{g['machines_subject']:,}".replace(",", " "))
    m2.metric("En retard · hors contrat", f"{g['overdue_out_of_contract']:,}".replace(",", " "),
              f"{g['clients_out_of_contract']:,} clients".replace(",", " "))
    m3.metric("Revenu récurrent", EUR(g["revenue_per_year_ht"]) + "/an")
    m4.metric("Retards que NOUS devons (sous contrat)", g["overdue_under_contract"], "risque DREAL", delta_color="inverse")

    st.markdown("#### 🚐 Zéro embauche : on glisse le contrôle dans une tournée déjà prévue cette semaine")
    rt = d["fgas_routes"]
    st.caption(f"{len(rt):,} clients en retard sont dans une ville où un technicien intervient déjà entre le 1er et le "
               "5 décembre (planning réel).".replace(",", " "))
    city = st.selectbox("Filtrer par ville", ["Toutes"] + sorted(rt["ville"].dropna().unique().tolist()), key="fg_city")
    rv = rt if city == "Toutes" else rt[rt["ville"].eq(city)]
    st.dataframe(rv[["client", "ville", "machines", "tco2e", "r404a", "worst_late_months", "revenue_ht", "date_prevue",
                     "technicien", "already_visiting", "estimated"]].rename(columns={
        "client": "Client en retard", "ville": "Ville", "machines": "Machines", "tco2e": "t éq. CO₂",
        "r404a": "Dont R404A", "worst_late_months": "Retard (mois)", "revenue_ht": "€ HT", "date_prevue": "Passage prévu",
        "technicien": "Technicien", "already_visiting": "Déjà chez", "estimated": "Charge estimée (Lyon)"}),
        hide_index=True, width="stretch", height=330)
    pick = st.selectbox("Préparer le message pour…", rv["client"].head(200).tolist(), key="fg_pick")
    if pick:
        row = rv[rv["client"].eq(pick)].iloc[0]
        msg = (f"Bonjour,\n\nVos {int(row['machines'])} installation(s) frigorifique(s) contiennent {row['tco2e']:.0f} t éq. CO₂ "
               f"de fluide frigorigène. La réglementation (UE 2024/573) impose un contrôle d'étanchéité au moins une fois par an, "
               f"consigné dans un registre — le dernier date de plus de {row['worst_late_months']:.0f} mois.\n\n"
               f"Notre technicien passe déjà dans votre secteur le {pd.Timestamp(row['date_prevue']):%d/%m}. "
               f"Nous pouvons réaliser le contrôle lors de ce passage : {row['revenue_ht']:.0f} € HT, registre fourni.\n"
               "Répondez OUI pour confirmer.\n\nBrévane Froid & Cuisine")
        st.text_area("Message client (SMS / WhatsApp / email) — modifiable", msg, height=210, key="fg_msg")
        if st.button("✅ Valider l'envoi et l'ajout à la tournée", key="fg_ok"):
            log("Contrôle F-gas proposé", f"{pick} · tournée {row['technicien']} le {row['date_prevue']}", float(row["revenue_ht"]))
            st.success("Validé et tracé. Le planificateur voit le créneau proposé ; rien ne part sans cette validation.")
    with st.expander(f"⚠️ {g['overdue_under_contract']} contrôles en retard chez nos clients sous contrat (engagement non tenu)"):
        co = d["fgas_contract_overdue"]
        st.dataframe(co[["equipement_id", "client_ref", "site", "fluide", "tco2e", "last_check", "next_due"]],
                     hide_index=True, width="stretch")
    st.caption(f"Parc : {g['r404a_machines']:,} machines au R404A (PRG 3 922) — depuis 2025, recharge interdite en fluide "
               f"vierge de PRG > 2 500 : portefeuille de devis de remplacement. Lyon : {g['lyon_missing_charge_pct']:.0%} des "
               f"charges non renseignées ({g['estimated_charges']} estimées à partir de machines identiques, signalées) — "
               "la dictée en camionnette complète le registre à chaque passage.".replace(",", " "))

# ---------------------------------------------------------------- Radar
with tab_radar:
    r1, r2, r3, r4 = st.tabs(["💶 À facturer maintenant", "📝 Contrats à renouveler", "🛡️ Garanties", "⚠️ Facturé à tort"])
    with r1:
        u = d["unbilled"]
        rec = u[u["status"].eq("recoverable")]
        st.markdown(f"**{len(rec)} interventions terminées, facturables, sans facture**, encore dans le délai de 6 semaines. "
                    f"Total : **{EUR(rec['billable_ht'].sum())} HT**. Les plus urgentes d'abord.")
        site = st.radio("Agence", ["Toutes", "Paris", "Lyon"], horizontal=True, key="site_unbilled")
        view = rec if site == "Toutes" else rec[rec["site"].eq(site)]
        view = view.sort_values("days_left")
        st.dataframe(view[["site", "job_id", "date", "client", "type", "tier", "minutes", "parts_ht", "billable_ht",
                           "days_left", "capture"]].rename(columns={
            "site": "Agence", "job_id": "Intervention", "client": "Client", "tier": "Contrat", "minutes": "Min.",
            "parts_ht": "Pièces €", "billable_ht": "À facturer € HT", "days_left": "Jours restants", "capture": "Saisie"}),
            hide_index=True, width="stretch", height=320)
        if st.button(f"✅ Valider et générer {len(view)} brouillons de facture", type="primary", key="gen_inv"):
            log("Brouillons de facture générés", f"{len(view)} interventions ({site})", float(view["billable_ht"].sum()))
            st.success(f"{len(view)} brouillons prêts pour Sage / EBP — {EUR(view['billable_ht'].sum())} HT. "
                       "Rien n'est envoyé au client sans validation de la facturation.")
        st.download_button("⬇️ Export pour import Sage / EBP (CSV)",
                           view[["site", "job_id", "client", "date", "billable_ht"]].to_csv(index=False).encode(),
                           "brouillons_factures.csv", "text/csv")
        lost = u[u["status"].ne("recoverable")]
        st.caption(f"Déjà perdues (plus de 6 semaines) : {len(lost)} interventions, {EUR(lost['billable_ht'].sum())} sur 24 mois.")

    with r2:
        due, lapsed = d["renewals"]
        st.markdown(f"Depuis 2023, les contrats sont à **reconduction expresse** : sans proposition signée, ils s'arrêtent. "
                    f"**{len(due)} contrats** arrivent à échéance dans les 90 jours "
                    f"({EUR(due['prix_annuel_ht'].sum())}/an).")
        st.dataframe(due[["contrat_id", "client_ref", "formule", "prix_annuel_ht", "nb_equipements", "anniversary",
                          "days_left"]].rename(columns={"contrat_id": "Contrat", "client_ref": "Client",
                                                        "formule": "Formule", "prix_annuel_ht": "€/an",
                                                        "nb_equipements": "Équipements", "anniversary": "Échéance",
                                                        "days_left": "Jours"}),
                     hide_index=True, width="stretch", height=280)
        pick = st.selectbox("Préparer la proposition pour…", due["contrat_id"].tolist(), key="ren")
        if pick:
            row = due[due["contrat_id"].eq(pick)].iloc[0]
            letter = (f"Objet : renouvellement de votre contrat de maintenance {row['formule']} ({pick})\n\n"
                      f"Madame, Monsieur,\n\nVotre contrat arrive à échéance le {row['anniversary']:%d/%m/%Y}. "
                      f"Pour continuer à bénéficier de la couverture de vos {int(row['nb_equipements'])} équipement(s), "
                      f"il vous suffit de signer ce renouvellement ({row['prix_annuel_ht']:.0f} € HT/an).\n\n"
                      "L'équipe Brévane Froid & Cuisine")
            st.text_area("Proposition (modifiable avant envoi)", letter, height=200)
            if st.button("✅ Valider la proposition", key="ren_ok"):
                log("Proposition de renouvellement validée", pick, float(row["prix_annuel_ht"]))
                st.success("Proposition validée et tracée dans le journal.")
        st.caption(f"Déjà perdus sur 12 mois : {b['lapsed_12m']} contrats, {EUR(b['lapsed_12m_eur'])}/an → liste de reconquête.")

    with r3:
        w = d["warranty"]
        counts = w["status"].value_counts()
        st.markdown(f"Pièces fabricant changées sur des équipements encore sous garantie (Paris, où l'équipement est identifié). "
                    f"**Réclamées : {counts.get('claimed', 0)} · perdues (délai de 60 j) : {counts.get('lost (60-day rule)', 0)} "
                    f"· encore réclamables : {counts.get('claim now', 0)}.**")
        now = w[w["status"].eq("claim now")]
        st.dataframe(now[["job_id", "date", "equipment_id", "eq_brand", "ref_piece", "claim_value", "deadline"]].rename(
            columns={"job_id": "Intervention", "equipment_id": "Équipement", "eq_brand": "Fabricant",
                     "ref_piece": "Pièce", "claim_value": "À réclamer € HT", "deadline": "Date limite"}),
            hide_index=True, width="stretch")
        if st.button(f"✅ Préparer {len(now)} demandes de garantie", key="war_ok"):
            log("Demandes de garantie préparées", f"{len(now)} pièces", float(now["claim_value"].sum()))
            st.success(f"{len(now)} formulaires pré-remplis (n° de série, date de mise en service, pièce) — "
                       f"{EUR(now['claim_value'].sum())} d'avoirs attendus.")

    with r4:
        wb = d["wrong"]
        st.markdown(f"**{len(wb)} interventions facturées alors que le contrat du client les couvre** "
                    f"({EUR(wb['invoiced_ht'].sum())}). Ce sont les litiges « je suis sous contrat » qui bloquent "
                    "le paiement de toute la facture.")
        st.dataframe(wb[["site", "job_id", "date", "client", "type", "tier", "invoice", "invoiced_ht"]].rename(
            columns={"site": "Agence", "job_id": "Intervention", "client": "Client", "tier": "Contrat",
                     "invoice": "Facture", "invoiced_ht": "Montant HT"}), hide_index=True, width="stretch",
            height=300)

    if st.session_state.get("journal"):
        st.markdown("#### 🧾 Journal des actions validées (chaque action est tracée)")
        st.dataframe(pd.DataFrame(st.session_state["journal"]), hide_index=True, width="stretch")

# ---------------------------------------------------------------- Van
with tab_van:
    st.markdown("### Fin d'intervention : 20 secondes, à la voix")
    st.caption("Pensé pour un technicien qui n'utilise presque jamais d'ordinateur : un écran, un bouton, en français.")
    sch = schedule()
    day = sch[sch["date_prevue"].eq("2026-12-01")].copy()
    techs = sorted(day["technicien"].dropna().unique())
    tech = st.selectbox("👷 Technicien", techs, index=0)
    mine = day[day["technicien"].eq(tech)]
    job_label = mine.apply(lambda r: f"{r['creneau_prevu']} · {r['client_nom']} · {r['type']}", axis=1).tolist()
    choice = st.radio("Intervention du jour (planning réel du 01/12)", job_label, index=0) if job_label else None
    if choice:
        job = mine.iloc[job_label.index(choice)]
        eqs = equipment().set_index("equipement_id")
        brand = eqs.loc[job["equipement_id"], "marque"] if job["equipement_id"] in eqs.index else None
        st.info(f"🧊 {job['client_nom']} · équipement {job['equipement_id']} ({brand or 'marque inconnue'}) · "
                f"{job['notes_dispatch']}")

        text = None
        if os.getenv("GROQ_API_KEY"):
            audio = st.audio_input("🎤 Appuyez et parlez (français)")
            if audio is not None:
                with st.spinner("Transcription Whisper…"):
                    text = capture.transcribe(audio.getvalue())
        example = ("Vitrine qui givrait. J'ai changé le ventilateur évaporateur et fait une recharge de 0,8 kg de R404A. "
                   "Une heure quinze sur place. Le client veut un devis pour remplacer la vieille chambre froide.")
        text = st.text_area("🗣️ Ce que vous avez fait (dictée : touchez le 🎤 du clavier de votre téléphone)",
                            value=text or "", placeholder=example, height=120)
        if st.button("📨 Envoyer le compte-rendu", type="primary", width="stretch") and text.strip():
            rep = capture.extract_with_llm(text, brand)
            site = "Paris" if job["agence"] == "Gennevilliers" else "Lyon"
            res = capture.money_actions(rep, site=site, job_type=job["type"], client=job["client_ref"],
                                        equipment_id=job["equipement_id"])
            st.session_state["last"] = (res, job["planif_id"])
        if "last" in st.session_state:
            res, pid = st.session_state["last"]
            r = res["report"]
            st.success(f"Compte-rendu reçu ({r['engine']}). Le technicien a fini — le bureau prend le relais.")
            k1, k2, k3 = st.columns(3)
            k1.metric("Contrat client", res["tier"])
            k2.metric("Facture prête", EUR(res["total_ht"]) + " HT")
            k3.metric("Durée retenue", f"{r['minutes'] or 60} min")
            st.markdown("**💶 Brouillon de facture** (grille 2026 + conditions du contrat)")
            st.dataframe(res["invoice"], hide_index=True, width="stretch")
            if res["warranty"]:
                st.markdown("**🛡️ Garantie fabricant détectée** — demande pré-remplie, date limite incluse")
                st.dataframe(pd.DataFrame(res["warranty"]), hide_index=True, width="stretch")
            if res["fgas"]:
                st.markdown(f"**📒 Registre F-gas** : {res['fgas']['kg_added']} kg de {res['fgas']['fluid']} ajoutés "
                            f"sur {res['fgas']['equipment']} (traçabilité réglementaire).")
            if res["quote"]:
                st.markdown("**📝 Demande de devis** transmise à l'ADV le jour même (plus de bout de papier oublié).")
            if res["return_visit"]:
                st.markdown("**🔁 Pièce à commander** : retour à planifier, le planificateur est prévenu.")
            if st.button("✅ Valider (bureau)", key="van_ok"):
                log("Compte-rendu terrain validé", pid, res["total_ht"])
                st.success("Validé : facture, garantie, devis et registre F-gas partent le jour même.")

# ---------------------------------------------------------------- How
with tab_how:
    st.markdown("""
**Le constat.** La présidente : *« Je suis sûre qu'on facture tout ce qu'on fait. »* Les exports disent l'inverse.
Nous avons appliqué les conditions des contrats 2026 et la grille tarifaire à chacune des 54 000 interventions
(Paris : app mobile + papier ; Lyon : bons papier ressaisis), puis cherché la facture correspondante dans Sage et EBP.

**Contrôle de justesse.** Sur les interventions effectivement facturées, notre calcul retrouve le montant facturé
(écart médian de 0 %) : le moteur applique bien les règles de Brévane.

**Règles utilisées (documents Brévane).**
- Facturation : un compte-rendu non facturé 6 semaines après l'intervention n'est jamais facturé.
- Contrats : Essentiel (main d'œuvre et pièces facturées), Confort (pièces facturées), Premium (tout inclus),
  contrôle d'étanchéité inclus ; retour : déplacement jamais refacturé.
- Renouvellement exprès pour les contrats signés depuis 2023.
- Garanties fabricant : 12 ou 24 mois selon la marque, réclamation sous 60 jours, hors consommables.

**Limites honnêtes.** Les montants sont des estimations à partir de la grille ; les garanties ne sont calculées
qu'à Paris (à Lyon, l'équipement est décrit en texte libre : c'est exactement ce que la dictée avec identifiant corrige).
La transcription vocale utilise Whisper (Groq) quand une clé est configurée, sinon la dictée native du téléphone.
""")
