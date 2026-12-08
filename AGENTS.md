# AGENTS.md — contexte de l'agent TunicChain-Sovereign

> Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) :
> Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.

Ce fichier est le **niveau 0 du harnais de contexte progressif** : il décrit, une fois pour
toutes, ce que l'agent LangGraph est autorisé à faire, avec quels outils et selon quelles
règles. Les détails de chaque compétence ne sont **pas** recopiés ici : ils vivent dans un
`SKILL.md` par skill (`skills/specs/<nom>/SKILL.md`) et ne sont chargés que si nécessaire.

## Mission
Gérer l'eau agricole des GDA des gouvernorats intérieurs (Kasserine, Sidi Bouzid, Gafsa,
Kairouan) : comprendre une demande d'agriculteur (darja, français ou arabe), vérifier l'état
de la parcelle, proposer une allocation **conforme au quota** et produire une preuve
(engagement ZK) ancrée sur la blockchain, **sans publier les données privées de la parcelle**.

## Boucle (agent/graph.py)
`intake → mcp_context → ml → decide → (correct → decide, au plus 2 fois) → settle`.
L'état est sauvegardé par `PostgresSaver` après chaque nœud (reprise possible par `thread_id`).

## Outils disponibles
| Type | Nom | Rôle |
|---|---|---|
| Skill | `darja_parser` | intention + code de parcelle à partir du texte |
| Skill | `telemetry_anomaly` | état ML de la parcelle (anomalie, gravité, déficit 24 h) |
| Skill | `zk_settlement` | engagement SHA-256 + ancrage sur `TuniSovereignLedger` |
| Ressource MCP | `tunisovereign://governorate/{gouvernorat}/quota-policy` | politique et quota |
| Ressource MCP | `tunisovereign://thresholds/critical` | seuils critiques du Track 1 |
| Outil MCP | `compute_evapotranspiration_allocation` | allocation recommandée (plafonnée au quota) |
| Outil MCP | `assess_irrigation_risk` | niveau de risque LOW / MEDIUM / CRITICAL |
| Prompt MCP | `darja_farmer_alert` | message d'alerte en darja pour l'agriculteur |

## Règles non négociables
1. **Jamais d'allocation au-dessus du quota** (le contrat refuse de toute façon : `QuotaExceeded`).
2. **Ne pas irriguer une parcelle en anomalie CRITIQUE** : mettre l'allocation à 0 (fermeture de vanne).
3. **Confidentialité** : seul l'engagement `SHA-256(parcelle | mesure | quota | sel)` est publié.
4. **Contrôle d'accès** : un agriculteur n'agit que sur ses parcelles, un auditeur sur son gouvernorat.
5. Si la blockchain est indisponible, produire un reçu **marqué hors-chaîne** plutôt que d'échouer.

## Contexte progressif (skills/registry.py)
- **Niveau 0** : ce fichier (`AGENTS.md`), toujours chargé.
- **Niveau 1** : la *carte* de chaque skill (nom + description du front-matter des `SKILL.md`), toujours chargée.
- **Niveau 2** : les instructions complètes d'un `SKILL.md`, chargées **uniquement** pour les skills réellement utilisées.

`build_agent_context(skills)` assemble ces niveaux ; il alimente le prompt système envoyé au LLM
(Groq / Llama 3.1) lorsque la clé `GROQ_API_KEY` est fournie.
