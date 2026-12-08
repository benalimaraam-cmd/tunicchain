"""Serveur gRPC TunicChain : reçoit le flux de mesures des capteurs et les enregistre dans Django.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import os
import uuid
from concurrent import futures
from datetime import datetime

import django
import grpc

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from core.models import ResourceNodePlot, TelemetryReading
from core.ml.signals import any_critical, telemetry_ingested
import tunisovereign_pb2 as pb2
import tunisovereign_pb2_grpc as pb2_grpc
from hmac_utils import is_valid_signature

CRITICAL_MOISTURE = 33.0  # seuil critique du guide (Track 1)
GRPC_PORT = 50051


class TelemetryIngestServicer(pb2_grpc.TelemetryIngestServiceServicer):

    def StreamTelemetry(self, request_iterator, context):
        nodes = {node.node_code: node for node in ResourceNodePlot.objects.all()}
        readings = []
        rejected = 0
        anomaly = False

        for packet in request_iterator:
            node = nodes.get(packet.node_code)
            if node is None or not is_valid_signature(packet):
                rejected += 1
                continue

            readings.append(TelemetryReading(
                node=node,
                timestamp=datetime.fromisoformat(packet.iso_timestamp),
                metric_type=packet.metric_type,
                value=packet.value,
                ingestion_protocol=TelemetryReading.Protocol.GRPC,
            ))
            if packet.metric_type == "MOISTURE" and packet.value < CRITICAL_MOISTURE:
                anomaly = True

        TelemetryReading.objects.bulk_create(readings)

        # Lot A : le ML (IsolationForest + z-score) analyse automatiquement le lot reçu.
        windows = {}
        for r in readings:
            start, end = windows.get(r.node.node_code, (r.timestamp, r.timestamp))
            windows[r.node.node_code] = (min(start, r.timestamp), max(end, r.timestamp))
        if windows:
            responses = telemetry_ingested.send(sender=self.__class__, windows=windows)
            anomaly = anomaly or any_critical(responses)

        print(f"[gRPC] {len(readings)} mesures enregistrées, {rejected} rejetées, anomalie = {anomaly}")

        return pb2.IngestAck(
            accepted_count=len(readings),
            anomaly_triggered=anomaly,
            agent_thread_id=f"thread-{uuid.uuid4().hex[:12]}" if anomaly else "",
        )

    def TriggerUrgentAudit(self, request, context):
        if not ResourceNodePlot.objects.filter(node_code=request.node_code).exists():
            context.abort(grpc.StatusCode.NOT_FOUND, f"Parcelle {request.node_code} inconnue")
        print(f"[gRPC] Audit urgent demandé pour {request.node_code} : {request.reason}")
        return pb2.AuditResponse(status="AUDIT_QUEUED", tx_hash="")


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    pb2_grpc.add_TelemetryIngestServiceServicer_to_server(TelemetryIngestServicer(), server)
    server.add_insecure_port(f"[::]:{GRPC_PORT}")
    server.start()
    print(f"Serveur gRPC TunicChain en écoute sur le port {GRPC_PORT}...")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()