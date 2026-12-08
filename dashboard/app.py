"""Dashboard Streamlit — TuniSovereign-AI (Lot E).

Lancement :
    streamlit run dashboard/app.py

Config (env) :
    DASHBOARD_API_URL   (def. http://localhost:8000/api)
    DASHBOARD_USER / DASHBOARD_PASSWORD  (identifiants pour le JWT)

Affiche : KPIs, carte Leaflet des parcelles, courbes de télémétrie, table des anomalies
et des reçus ZK on-chain.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

import os

import plotly.express as px
import streamlit as st

from dashboard.data import (
    TuniSovereignAPI,
    governorate_coords,
    readings_to_dataframe,
    severity_color,
    summarize_kpis,
)

st.set_page_config(page_title="TuniSovereign-AI", page_icon="💧", layout="wide")


@st.cache_resource
def get_api() -> TuniSovereignAPI:
    api = TuniSovereignAPI()
    user = os.getenv("DASHBOARD_USER")
    pwd = os.getenv("DASHBOARD_PASSWORD")
    if user and pwd:
        try:
            api.login(user, pwd)
        except Exception as exc:  # noqa: BLE001
            st.warning(f"Connexion API échouée : {exc}")
    return api


def main() -> None:
    st.title("💧 TuniSovereign-AI — Souveraineté hydrique")
    st.caption("Supervision des nappes & parcelles · détection d'anomalies · ancrage ZK")

    api = get_api()
    try:
        plots = api.plots()
        anomalies = api.anomalies()
        receipts = api.zk_receipts()
    except Exception as exc:  # noqa: BLE001
        st.error(f"Impossible de lire l'API ({exc}). Lance le serveur Django d'abord.")
        return

    # --- KPIs ---
    k = summarize_kpis(plots, anomalies, receipts)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Parcelles", k["total_plots"])
    c2.metric("Anomalies critiques", k["critical_anomalies"])
    c3.metric("Anomalies (total)", k["total_anomalies"])
    c4.metric("Reçus ZK on-chain", k["on_chain_receipts"])

    # --- Carte Leaflet (via st.map ou folium) ---
    st.subheader("🗺️ Carte des parcelles")
    try:
        import folium
        from streamlit_folium import st_folium

        fmap = folium.Map(location=[34.5, 9.3], zoom_start=6)
        for i, p in enumerate(plots):
            gov = p.get("governorate") or p.get("coop_governorate") or "Sidi Bouzid"
            lat, lon = governorate_coords(gov, jitter=0.03 * (i % 5))
            folium.CircleMarker(
                [lat, lon], radius=6, color="blue", fill=True,
                popup=p.get("node_code", "?"),
            ).add_to(fmap)
        st_folium(fmap, height=400, width=700)
    except Exception:
        st.info("Carte folium indisponible — installez folium + streamlit-folium.")

    # --- Télémétrie ---
    st.subheader("📈 Télémétrie d'une parcelle")
    codes = [p.get("node_code") for p in plots if p.get("node_code")]
    if codes:
        chosen = st.selectbox("Parcelle", codes)
        df = readings_to_dataframe(api.telemetry(chosen))
        if not df.empty:
            fig = px.line(df, x="timestamp", y="value", color="metric_type",
                          title=f"Mesures — {chosen}")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Pas encore de mesures pour cette parcelle.")

    # --- Anomalies ---
    st.subheader("⚠️ Anomalies détectées")
    for a in anomalies[:50]:
        sev = a.get("severity", "LOW")
        st.markdown(
            f"- :{severity_color(sev)}[{sev}] — {a.get('anomaly_type', '')} "
            f"(score {a.get('isolation_forest_score', '?')})"
        )

    # --- Reçus ZK ---
    st.subheader("🔗 Reçus ZK on-chain")
    st.dataframe(receipts, use_container_width=True)


if __name__ == "__main__":
    main()
