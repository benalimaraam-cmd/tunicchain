# TunicChain-Sovereign — DS2 2026-2027 (Track 1)

Groupe : BI1 – G4 — Saoud Nour, Seddik Chahed, Maram Ben Ali
Livrable : Semaine 1 — Fondation multi-protocole Django 6 (REST + GraphQL + gRPC + JWT)

## Le projet

Plateforme de surveillance de l'eau agricole pour les GDA des gouvernorats intérieurs
(Kasserine, Sidi Bouzid, Gafsa, Kairouan). Des capteurs simulés envoient l'humidité du sol,
le débit et la température. La plateforme les enregistre, détecte les situations critiques
et contrôle l'accès aux données selon le rôle de chaque acteur.

## Réalisé en semaine 1

| Élément | Fichiers |
|---|---|
| 7 modèles Django (TextChoices, index, contraintes) | core/models.py |
| Utilisateur à 4 rôles + authentification JWT | core/models.py, core/serializers.py, core/views.py |
| Permissions par rôle | core/permissions.py |
| API REST /api/v1/ avec filtres et validation | core/views.py, core/urls.py |
| API GraphQL /graphql/ avec DataLoaders (anti N+1) | core/schema.py |
| Service gRPC proto3 avec signature HMAC | protos/tunisovereign.proto, grpc_server.py, hmac_utils.py |
| Simulateur de capteurs reproductible | simulator.py |
| Diagrammes UML (classes + 2 séquences) | docs/ |

Reste à faire pour la semaine 1 : PostgreSQL et Redis dans docker-compose.yml.
Le projet utilise SQLite en attendant.

## Installation

1. `python -m venv venv`
2. `venv\Scripts\activate`
3. `pip install -r requirements.txt`
4. Copier `.env.example` en `.env` et remplir les valeurs
5. `python manage.py migrate`
6. `python manage.py createsuperuser`
7. Dans /admin : donner le rôle Administrateur national au superutilisateur,
   puis créer une coopérative et une parcelle de code SBZ-PLOT-01

## Lancement (3 terminaux)

| Terminal | Commande | Rôle |
|---|---|---|
| 1 | python manage.py runserver | Django : admin, REST, GraphQL |
| 2 | python grpc_server.py | Serveur gRPC (port 50051) |
| 3 | python simulator.py | Simulateur de capteurs |

Options du simulateur : --node SBZ-PLOT-02, --seed 7, --no-anomaly

## Adresses principales

| Adresse | Contenu |
|---|---|
| /api/auth/register/ | Inscription (rôles admin et agent interdits) |
| /api/auth/login/ | Connexion : badges JWT avec rôle et gouvernorat |
| /api/auth/refresh/ | Renouvellement du badge |
| /api/auth/me/ | Profil de l'utilisateur connecté |
| /api/v1/ | API REST : cooperatives, plots, telemetry, anomalies, zk-receipts |
| /graphql/ | GraphiQL : coopératives, parcelles, mesures, anomalies |

## Contrôle d'accès

| Rôle | Données visibles |
|---|---|
| Agriculteur | Ses propres parcelles et mesures |
| Auditeur régional | Tout son gouvernorat |
| Admin national et Agent IA | Tout |

## Prochaines étapes

- Semaine 2 : IsolationForest + Precision/Recall/F1, serveur FastMCP, 3 Agent Skills
- Semaine 3 : agent LangGraph, smart contract Solidity, couche ZK
- Semaine 4 : dashboard, n8n, Docker Compose complet, vidéo