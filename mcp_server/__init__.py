"""Serveur MCP (Model Context Protocol) de TuniSovereign-AI.

Expose au modèle / à l'agent :
- une RESSOURCE : la politique de quota d'eau par gouvernorat (lecture seule, contexte) ;
- un OUTIL : le calcul d'allocation d'eau basé sur l'évapotranspiration (action de calcul).

La logique métier (pure, testable sans MCP) vit dans `tools.py`.
L'enregistrement MCP (FastMCP) vit dans `tunisovereign_mcp.py`.
"""
