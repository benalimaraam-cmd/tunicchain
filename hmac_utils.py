"""Signature HMAC des paquets de télémétrie : prouve qu'un paquet vient d'un vrai capteur.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
import hashlib
import hmac
import os

from dotenv import load_dotenv

load_dotenv()
SECRET = os.getenv("GRPC_HMAC_SECRET", "").encode()


def compute_signature(node_code, metric_type, value, iso_timestamp):
    message = f"{node_code}|{metric_type}|{value:.4f}|{iso_timestamp}".encode()
    return hmac.new(SECRET, message, hashlib.sha256).hexdigest()


def is_valid_signature(packet):
    expected = compute_signature(
        packet.node_code, packet.metric_type, packet.value, packet.iso_timestamp
    )
    return hmac.compare_digest(expected, packet.signature_hmac)