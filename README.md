# TunicChain-Sovereign — DS2 2026-2027 (Track 1)

**ISG Tunis — 3-BI · Groupe BI1 – G4**
Maram Ben Ali · Ranim Trabelsi · Shahed Seddik · Saoud Nour · Rania Labidi

Plateforme souveraine de gestion de l'eau agricole pour les GDA des gouvernorats intérieurs
(Kasserine, Sidi Bouzid, Gafsa, Kairouan) : des capteurs envoient humidité du sol, débit et
température ; un modèle ML détecte fuites et vols d'eau ; un **agent LangGraph** comprend les
messages des agriculteurs en **darja**, interroge un **serveur MCP**, décide d'une allocation
d'eau conforme au quota, puis **ancre un engagement ZK** sur un smart contract — sans jamais
publier les données privées de la parcelle.

---

## Lancement (une seule commande)

Prérequis : **Docker Desktop démarré**.

```bash
cp .env.example .env          # valeurs de développement prêtes à l'emploi
docker compose up --build     # 1re fois : 10-20 min ; ensuite quelques secondes
```

| Service | Rôle | Adresse |
|---|---|---|
| `db` | PostgreSQL 16 (données + checkpoints de l'agent) | 5432 |
| `redis` | Cache / couche Channels | 6379 |
| `anvil` | Blockchain EVM locale (Foundry, chain id 31337) | http://localhost:8545 |
| `deployer` | Déploie `TuniSovereignLedger.sol` puis s'arrête | — |
| `web` | Django 6 ASGI (Daphne) : admin, REST, GraphQL | http://localhost:8000 |
| `grpc` | Ingestion binaire des capteurs | 50051 |

Premières données :
```bash
docker compose exec web python manage.py createsuperuser
# /admin : rôle « Administrateur national », une coopérative, une parcelle SBZ-PLOT-01
docker compose exec grpc python simulator.py              # 24 h de mesures + fuite 14h-18h
docker compose exec web python manage.py run_ml --node SBZ-PLOT-01   # Precision / Recall / F1
```

Dashboard (Lot E) : `streamlit run dashboard/app.py` (voir `dashboard/`).

Tests : `docker compose exec web pytest -q` → **51 passed**

---

## Architecture (6 couches)

```
 Simulateur capteurs ──gRPC (proto3, HMAC)──►  grpc_server ──► PostgreSQL
                                                    │ signal telemetry_ingested
                                                    ▼
                                          ML : IsolationForest + z-score  ──► AnomalyAndForecastEvent
 Message darja ──REST POST /api/v1/darja-intent/──┐
                                                  ▼
            Agent LangGraph (StateGraph cyclique + checkpoint PostgresSaver)
   intake ─► mcp_context ─► ml ─► decide ──(violation)──► correct ─┐
   (darja      (serveur      (Lot A)   │ ◄────────────────────────┘ boucle d'auto-correction
    skill)      FastMCP)               ▼
                                     settle : engagement ZK SHA-256 ─► Web3.py ─► TuniSovereignLedger.sol (Anvil)
                                                    │
 Dashboard Streamlit ◄── REST / GraphQL ────────────┘      n8n ◄── alertes (webhook)
```

| Couche | Technologies | Dossier | Lot / responsable |
|---|---|---|---|
| Socle, modèles, JWT 4 rôles, REST, GraphQL, gRPC | Django 6, DRF, SimpleJWT, Strawberry, grpcio | `config/`, `core/`, `protos/`, `grpc_server.py`, `simulator.py` | Socle — Maram |
| ML anomalies + prévision | scikit-learn, pandas | `core/ml/`, `core/management/` | A — Ranim |
| Serveur MCP + 3 Agent Skills + contexte progressif (`AGENTS.md`, `skills/specs/*/SKILL.md`) | `mcp` (FastMCP) | `mcp_server/`, `skills/` | B — Shahed |
| Agent LangGraph + API darja | LangGraph, PostgresSaver, Groq (optionnel) | `agent/` | C — Maram |
| Smart contract + ZK | Solidity, Web3.py, Foundry Anvil | `contracts/`, `web3_client/` | D — Saoud |
| Dashboard + automatisation | Streamlit, Plotly, Folium, n8n | `dashboard/` | E — Rania |

---

## API

| Adresse | Contenu |
|---|---|
| `POST /api/auth/register/` · `login/` · `refresh/` · `GET me/` | JWT (claims : rôle, gouvernorat, wallet) |
| `/api/v1/cooperatives/`, `plots/`, `telemetry/`, `anomalies/`, `zk-receipts/` | REST filtré par rôle |
| `POST /api/v1/darja-intent/` | `{"text": "famma fuite fi SBZ-PLOT-01"}` → lance l'agent, renvoie décision + reçu ZK |
| `GET /api/v1/stream/anomalies/` | Flux temps réel **SSE** (`text/event-stream`) des anomalies, filtré par rôle (ASGI / Daphne) |
| `/graphql/` | GraphiQL : coopératives → parcelles → mesures / anomalies (DataLoader, sans N+1) |
| gRPC `TelemetryIngestService` | `StreamTelemetry` (client-streaming) + `TriggerUrgentAudit` |

## Contrôle d'accès

| Rôle | Données visibles |
|---|---|
| Agriculteur (`COOP_MEMBER`) | Ses propres parcelles et mesures |
| Auditeur régional | Tout son gouvernorat |
| Admin national, Agent IA | Tout |

## Résultats

- ML (journée simulée, fuite 14h-18h) : **Precision 0.686 · Recall 1.0 · F1 0.814** (graine fixe 42, reproductible)
- gRPC : 432 mesures signées acceptées, paquet pirate (fausse signature HMAC) rejeté
- Agent : darja → 3 skills + outils MCP → allocation sous quota → reçu ancré sur Anvil

## Documentation

UML (PlantUML, sources `.puml` + rendus `.png`/`.svg`) dans `docs/uml/` :
- 2 diagrammes de classes : modèle de données (`01`) et architecture applicative des 6 couches (`02`) ;
- 5 diagrammes de séquence avec fragments `loop`, `alt`, `opt`, `ref` : authentification et RBAC (`03`),
  ingestion gRPC (`04`), détection ML (`05`), agent darja avec auto-correction (`06`), ancrage ZK (`07`).

Régénérer : `java -jar plantuml.jar -tpng -tsvg docs/uml/*.puml`
Secrets : uniquement dans `.env` (jamais commité) ; `.env.example` contient des valeurs de développement.
