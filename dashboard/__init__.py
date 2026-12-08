"""Dashboard souverain de TuniSovereign-AI (Lot E).

- `data.py` : couche d'accès à l'API REST (JWT) + transformations pures (testable).
- `app.py`  : interface Streamlit (carte Leaflet/folium + courbes Plotly + KPIs).
- `n8n_workflow.json` : automatisation (audit planifié -> alerte si anomalie critique).
"""
