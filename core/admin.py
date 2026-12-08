"""core/admin.py : module du projet TunicChain-Sovereign.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    StakeholderUser, CooperativeUnit, ResourceNodePlot, TelemetryReading,
    AnomalyAndForecastEvent, AgentLoopExecution, OnChainZKReceipt,
)


@admin.register(StakeholderUser)
class StakeholderUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Profil TunicChain", {"fields": ("role", "governorate", "wallet_address", "preferred_dialect")}),
    )
    list_display = ("username", "email", "role", "governorate", "is_staff")
    list_filter = ("role", "governorate")


for model in [CooperativeUnit, ResourceNodePlot, TelemetryReading,
              AnomalyAndForecastEvent, AgentLoopExecution, OnChainZKReceipt]:
    admin.site.register(model) 