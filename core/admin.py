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