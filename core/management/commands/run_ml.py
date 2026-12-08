"""Commande Django : évalue le détecteur (Precision/Recall/F1) et/ou analyse une parcelle.

Exemples :
    python manage.py run_ml                      # évalue sur simulated_labels.csv
    python manage.py run_ml --node SBZ-PLOT-01   # analyse une parcelle (lit la base)
    python manage.py run_ml --node SBZ-PLOT-01 --persist   # + enregistre l'anomalie

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from django.core.management.base import BaseCommand

from core.ml.evaluate import evaluate_from_labels
from core.ml.service import analyze_node


class Command(BaseCommand):
    help = "Évalue le module ML (P/R/F1) et/ou analyse une parcelle."

    def add_arguments(self, parser):
        parser.add_argument("--labels", default="simulated_labels.csv",
                            help="CSV de vérité terrain produit par le simulateur")
        parser.add_argument("--node", default=None, help="code de parcelle à analyser")
        parser.add_argument("--persist", action="store_true",
                            help="enregistre un AnomalyAndForecastEvent si anomalie")
        parser.add_argument("--contamination", type=float, default=0.15)

    def handle(self, *args, **opts):
        try:
            metrics = evaluate_from_labels(opts["labels"], contamination=opts["contamination"])
            self.stdout.write(self.style.MIGRATE_HEADING("Évaluation du détecteur (IsolationForest)"))
            self.stdout.write(f"  Points analysés : {metrics['n_points']} "
                              f"(dont {metrics['n_anomalies']} anomalies connues)")
            self.stdout.write(f"  Precision : {metrics['precision']}")
            self.stdout.write(f"  Recall    : {metrics['recall']}")
            self.stdout.write(self.style.SUCCESS(f"  F1-Score  : {metrics['f1']}"))
        except FileNotFoundError:
            self.stdout.write(self.style.WARNING(
                f"  (pas de fichier {opts['labels']} — lance d'abord le simulateur)"))

        if opts["node"]:
            self.stdout.write(self.style.MIGRATE_HEADING(f"\nAnalyse de la parcelle {opts['node']}"))
            res = analyze_node(opts["node"], persist=opts["persist"])
            for k, v in res.items():
                self.stdout.write(f"  {k} : {v}")
