"""Simulateur de capteurs TunicChain : génère 24 h de mesures réalistes et les envoie au serveur gRPC.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import argparse
import csv
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import grpc
import numpy as np

import tunisovereign_pb2 as pb2
import tunisovereign_pb2_grpc as pb2_grpc
from hmac_utils import compute_signature

TUNIS = ZoneInfo("Africa/Tunis")
STEP_MINUTES = 10                      # une mesure toutes les 10 minutes
ANOMALY_START, ANOMALY_END = 14, 18    # fuite injectée entre 14h et 18h


def simulate_day(rng, inject_anomaly):
    """Fabrique une journée de mesures : liste de (heure, type, valeur, est_une_anomalie)."""
    rows = []
    for step in range(24 * 60 // STEP_MINUTES):
        hour = step * STEP_MINUTES / 60
        is_anomaly = inject_anomaly and ANOMALY_START <= hour < ANOMALY_END

        # Température : cycle jour/nuit, maximum vers 15h
        temp = 22 + 12 * np.sin(2 * np.pi * (hour - 9) / 24) + rng.normal(0, 0.8)

        # Débit : la pompe d'irrigation tourne de 6h à 8h et de 18h à 20h
        pumping = 6 <= hour < 8 or 18 <= hour < 20
        flow = (45 if pumping else 2) + rng.normal(0, 1.5)

        # Humidité du sol : baisse quand il fait chaud
        moisture = 60 - 8 * np.sin(2 * np.pi * (hour - 9) / 24) + rng.normal(0, 1.2)

        if is_anomaly:
            progress = (hour - ANOMALY_START) / (ANOMALY_END - ANOMALY_START)
            moisture -= 15 + 15 * progress   # chute brutale : fuite ou vol d'eau
            flow += 55                       # l'eau s'échappe du tuyau

        rows.append((hour, "TEMP", round(temp, 2), False))
        rows.append((hour, "FLOW", round(max(flow, 0), 2), is_anomaly))
        rows.append((hour, "MOISTURE", round(min(max(moisture, 0), 100), 2), is_anomaly))
    return rows


def build_packets(rows, node_code, day_start):
    """Transforme chaque mesure en colis gRPC tamponné, puis ajoute un colis pirate."""
    for hour, metric, value, _ in rows:
        timestamp = (day_start + timedelta(hours=hour)).isoformat()
        yield pb2.TelemetryPacket(
            node_code=node_code,
            metric_type=metric,
            value=value,
            iso_timestamp=timestamp,
            signature_hmac=compute_signature(node_code, metric, value, timestamp),
        )

    # Colis pirate : fausse signature, il doit être rejeté par le serveur
    yield pb2.TelemetryPacket(
        node_code=node_code, metric_type="MOISTURE", value=99.0,
        iso_timestamp=day_start.isoformat(), signature_hmac="fausse-signature",
    )


def save_labels(rows, day_start, path="simulated_labels.csv"):
    """Sauvegarde la vérité terrain (où sont les vraies anomalies) pour évaluer le ML en semaine 2."""
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["timestamp", "metric_type", "value", "is_anomaly"])
        for hour, metric, value, is_anomaly in rows:
            timestamp = (day_start + timedelta(hours=hour)).isoformat()
            writer.writerow([timestamp, metric, value, int(is_anomaly)])


def main():
    parser = argparse.ArgumentParser(description="Simulateur de capteurs TunicChain")
    parser.add_argument("--node", default="SBZ-PLOT-01", help="code de la parcelle")
    parser.add_argument("--seed", type=int, default=42, help="graine du hasard (reproductibilité)")
    parser.add_argument("--no-anomaly", action="store_true", help="journée normale, sans fuite")
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    day_start = datetime(2026, 11, 17, tzinfo=TUNIS)
    rows = simulate_day(rng, inject_anomaly=not args.no_anomaly)
    save_labels(rows, day_start)

    with grpc.insecure_channel("localhost:50051") as channel:
        stub = pb2_grpc.TelemetryIngestServiceStub(channel)
        ack = stub.StreamTelemetry(build_packets(rows, args.node, day_start))
        print(f"Accusé de réception : {ack.accepted_count} mesures acceptées")
        print(f"Anomalie détectée : {ack.anomaly_triggered} (thread agent : {ack.agent_thread_id or '-'})")

        if ack.anomaly_triggered:
            audit = stub.TriggerUrgentAudit(
                pb2.AuditRequest(node_code=args.node, reason="Chute d'humidité critique (< 33 %)")
            )
            print(f"Audit urgent : {audit.status}")


if __name__ == "__main__":
    main()