"""config/urls.py : module du projet TunicChain-Sovereign.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from django.contrib import admin
from django.urls import path, include
from django.views.decorators.csrf import csrf_exempt

from core.schema import schema, TunicChainGraphQLView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("core.urls")),
    path("graphql/", csrf_exempt(TunicChainGraphQLView.as_view(schema=schema))),
]