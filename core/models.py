"""core/models.py : module du projet TunicChain-Sovereign.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser


class Governorate(models.TextChoices):
    KASSERINE = "Kasserine", "Kasserine"
    SIDI_BOUZID = "Sidi_Bouzid", "Sidi Bouzid"
    GAFSA = "Gafsa", "Gafsa"
    KAIROUAN = "Kairouan", "Kairouan"


class StakeholderUser(AbstractUser):
    class Role(models.TextChoices):
        COOP_MEMBER = "COOP_MEMBER", "Agriculteur / membre de coopérative"
        REGIONAL_AUDITOR = "REGIONAL_AUDITOR", "Auditeur régional GDA"
        NATIONAL_ADMIN = "NATIONAL_ADMIN", "Administrateur national"
        AGENT_SERVICE = "AGENT_SERVICE", "Compte de service de l'agent IA"

    role = models.CharField(max_length=24, choices=Role.choices, default=Role.COOP_MEMBER)
    governorate = models.CharField(
        max_length=64, choices=Governorate.choices,
        default=Governorate.KASSERINE, db_index=True,
    )
    wallet_address = models.CharField(max_length=42, blank=True, null=True)
    preferred_dialect = models.CharField(max_length=16, default="ar-TN")

    def __str__(self):
        return f"{self.username} ({self.role})"


class CooperativeUnit(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120)
    governorate = models.CharField(max_length=64, choices=Governorate.choices, db_index=True)
    daily_quota_limit = models.FloatField(help_text="Quota d'eau journalier maximal (m3)")
    contract_address = models.CharField(max_length=42, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(daily_quota_limit__gte=0),
                name="coop_quota_positive",
            )
        ]

    def __str__(self):
        return f"{self.name} - {self.governorate}"


class ResourceNodePlot(models.Model):
    coop = models.ForeignKey(CooperativeUnit, on_delete=models.CASCADE, related_name="nodes")
    owner = models.ForeignKey(StakeholderUser, on_delete=models.CASCADE, related_name="owned_nodes")
    node_code = models.CharField(max_length=32, unique=True)
    crop_or_sector_type = models.CharField(max_length=64)
    allocated_share_pct = models.FloatField(default=10.0)
    is_valve_or_dispatch_active = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(allocated_share_pct__gte=0) & models.Q(allocated_share_pct__lte=100),
                name="plot_share_between_0_and_100",
            )
        ]

    def __str__(self):
        return self.node_code


class TelemetryReading(models.Model):
    class MetricType(models.TextChoices):
        SOIL_MOISTURE = "MOISTURE", "Humidité du sol (%)"
        AQUIFER_FLOW = "FLOW", "Débit d'eau (L/min)"
        TEMPERATURE = "TEMP", "Température (°C)"
        PRESSURE_OR_STOCK = "STOCK", "Niveau piézométrique de la nappe (m)"

    class Protocol(models.TextChoices):
        GRPC = "gRPC", "gRPC"
        REST = "REST", "REST"
        GRAPHQL = "GraphQL", "GraphQL"

    node = models.ForeignKey(ResourceNodePlot, on_delete=models.CASCADE, related_name="readings")
    timestamp = models.DateTimeField(db_index=True)
    metric_type = models.CharField(max_length=16, choices=MetricType.choices)
    value = models.FloatField()
    ingestion_protocol = models.CharField(max_length=16, choices=Protocol.choices, default=Protocol.GRPC)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [models.Index(fields=["node", "metric_type", "-timestamp"])]

    def __str__(self):
        return f"{self.node.node_code} {self.metric_type}={self.value}"


class AnomalyAndForecastEvent(models.Model):
    class Severity(models.TextChoices):
        LOW = "LOW", "Faible"
        MEDIUM = "MEDIUM", "Moyenne"
        CRITICAL = "CRITICAL", "Critique (fuite / vol / stress)"

    node = models.ForeignKey(ResourceNodePlot, on_delete=models.CASCADE, related_name="anomalies")
    detected_at = models.DateTimeField(auto_now_add=True)
    anomaly_type = models.CharField(max_length=64)
    severity = models.CharField(max_length=16, choices=Severity.choices)
    isolation_forest_score = models.FloatField()
    forecasted_deficit_24h = models.FloatField(default=0.0)

    class Meta:
        ordering = ["-detected_at"]
        indexes = [models.Index(fields=["severity", "-detected_at"])]

    def __str__(self):
        return f"{self.anomaly_type} ({self.severity}) sur {self.node.node_code}"


class AgentLoopExecution(models.Model):
    class TriggerSource(models.TextChoices):
        DARJA_VOICE = "Darja_Voice", "Message vocal / texte en darja"
        GRPC_ANOMALY = "gRPC_Anomaly", "Anomalie détectée via gRPC"
        SCHEDULED_AUDIT = "Scheduled_Audit", "Audit planifié"

    thread_id = models.CharField(max_length=64, db_index=True)
    trigger_source = models.CharField(max_length=64, choices=TriggerSource.choices)
    darja_transcript = models.TextField(blank=True)
    parsed_intent_json = models.JSONField(default=dict, blank=True)
    mcp_tools_invoked = models.JSONField(default=list, blank=True)
    skills_executed = models.JSONField(default=list, blank=True)
    final_recommendation = models.TextField(blank=True)
    confidence_score = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Agent {self.thread_id} ({self.trigger_source})"


class OnChainZKReceipt(models.Model):
    agent_execution = models.OneToOneField(
        AgentLoopExecution, on_delete=models.CASCADE, related_name="zk_receipt"
    )
    zk_commitment_hash = models.CharField(max_length=66, unique=True)
    public_inputs_json = models.JSONField(default=dict)
    tx_hash = models.CharField(max_length=66, unique=True)
    block_number = models.PositiveIntegerField()
    network_name = models.CharField(max_length=32, default="Foundry-Anvil-Local")
    is_verified_on_chain = models.BooleanField(default=True)

    def __str__(self):
        return f"Tx {self.tx_hash[:12]}..."