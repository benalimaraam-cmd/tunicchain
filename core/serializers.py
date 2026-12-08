"""core/serializers.py : module du projet TunicChain-Sovereign.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import (
    StakeholderUser, CooperativeUnit, ResourceNodePlot, TelemetryReading,
    AnomalyAndForecastEvent, OnChainZKReceipt,
)


# =========================================================
# 1. AUTHENTIFICATION (déjà testé à l'étape 3)
# =========================================================

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    class Meta:
        model = StakeholderUser
        fields = ["id", "username", "email", "password", "role",
                  "governorate", "wallet_address", "preferred_dialect"]

    def validate_role(self, value):
        allowed = [StakeholderUser.Role.COOP_MEMBER, StakeholderUser.Role.REGIONAL_AUDITOR]
        if value not in allowed:
            raise serializers.ValidationError(
                "Ce rôle ne peut être attribué que par un administrateur national."
            )
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = StakeholderUser(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = StakeholderUser
        fields = ["id", "username", "email", "role", "governorate",
                  "wallet_address", "preferred_dialect"]


class TunicChainTokenSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["governorate"] = user.governorate
        token["wallet_address"] = user.wallet_address or ""
        return token


# =========================================================
# 2. DONNÉES MÉTIER (nouveau, étape 4)
# =========================================================

class CooperativeUnitSerializer(serializers.ModelSerializer):
    nodes_count = serializers.IntegerField(source="nodes.count", read_only=True)

    class Meta:
        model = CooperativeUnit
        fields = ["id", "name", "governorate", "daily_quota_limit",
                  "contract_address", "created_at", "nodes_count"]
        read_only_fields = ["id", "created_at"]

    def validate_daily_quota_limit(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le quota journalier doit être strictement positif.")
        return value


class ResourceNodePlotSerializer(serializers.ModelSerializer):
    coop_name = serializers.CharField(source="coop.name", read_only=True)
    owner_username = serializers.CharField(source="owner.username", read_only=True)

    class Meta:
        model = ResourceNodePlot
        fields = ["id", "node_code", "coop", "coop_name", "owner", "owner_username",
                  "crop_or_sector_type", "allocated_share_pct", "is_valve_or_dispatch_active"]

    def validate_allocated_share_pct(self, value):
        if not 0 <= value <= 100:
            raise serializers.ValidationError("La part allouée doit être comprise entre 0 et 100 %.")
        return value


class TelemetryReadingSerializer(serializers.ModelSerializer):
    node_code = serializers.SlugRelatedField(
        source="node", slug_field="node_code", queryset=ResourceNodePlot.objects.all()
    )

    class Meta:
        model = TelemetryReading
        fields = ["id", "node_code", "timestamp", "metric_type", "value", "ingestion_protocol"]
        read_only_fields = ["id", "ingestion_protocol"]

    def validate(self, data):
        physical_limits = {
            "MOISTURE": (0, 100),
            "TEMP": (-10, 60),
            "FLOW": (0, 10000),
            "STOCK": (0, 500),
        }
        low, high = physical_limits[data["metric_type"]]
        if not low <= data["value"] <= high:
            raise serializers.ValidationError(
                {"value": f"Valeur impossible physiquement (doit être entre {low} et {high})."}
            )
        return data


class AnomalySerializer(serializers.ModelSerializer):
    node_code = serializers.CharField(source="node.node_code", read_only=True)

    class Meta:
        model = AnomalyAndForecastEvent
        fields = ["id", "node_code", "detected_at", "anomaly_type", "severity",
                  "isolation_forest_score", "forecasted_deficit_24h"]


class ZKReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = OnChainZKReceipt
        fields = ["id", "agent_execution", "zk_commitment_hash", "public_inputs_json",
                  "tx_hash", "block_number", "network_name", "is_verified_on_chain"]