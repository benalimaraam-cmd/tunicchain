"""Point d'entrée REST de l'agent : POST /api/v1/darja-intent/ (sujet DS2 §4.2).

Reçoit un message en darja (texte, ex. transmis par n8n depuis Telegram/WhatsApp),
lance la boucle LangGraph et renvoie la décision de l'agent + le reçu ZK.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from core.models import OnChainZKReceipt, ResourceNodePlot, StakeholderUser
from skills.darja_parser import DarjaDialectParserSkill

from .run import run_agent

Role = StakeholderUser.Role


def _can_act_on(user, node: ResourceNodePlot) -> bool:
    """Même règle de visibilité que l'API REST : chacun n'agit que sur ses données."""
    if user.role in (Role.NATIONAL_ADMIN, Role.AGENT_SERVICE):
        return True
    if user.role == Role.REGIONAL_AUDITOR:
        return node.coop.governorate == user.governorate
    return node.owner_id == user.id


class DarjaIntentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        text = (request.data.get("text") or "").strip()
        if not text:
            return Response({"detail": "Le champ 'text' (message en darja) est obligatoire."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Code de parcelle : celui du message darja, sinon celui fourni dans la requête.
        parsed = DarjaDialectParserSkill().run({"text": text})
        node_code = parsed.get("node_code") or request.data.get("node_code")
        if not node_code:
            return Response({"detail": "Aucune parcelle trouvée (ex. 'SBZ-PLOT-01')."},
                            status=status.HTTP_400_BAD_REQUEST)

        node = (ResourceNodePlot.objects.select_related("coop")
                .filter(node_code=node_code).first())
        if node is None:
            return Response({"detail": f"Parcelle {node_code} inconnue."},
                            status=status.HTTP_404_NOT_FOUND)
        if not _can_act_on(request.user, node):
            return Response({"detail": "Cette parcelle ne vous est pas accessible."},
                            status=status.HTTP_403_FORBIDDEN)

        execution = run_agent("Darja_Voice", node_code, darja_text=text)
        receipt = OnChainZKReceipt.objects.filter(agent_execution=execution).first()

        return Response(
            {
                "thread_id": execution.thread_id,
                "parsed_intent": execution.parsed_intent_json,
                "skills_executed": execution.skills_executed,
                "mcp_tools_invoked": execution.mcp_tools_invoked,
                "final_recommendation": execution.final_recommendation,
                "confidence_score": execution.confidence_score,
                "zk_receipt": None if receipt is None else {
                    "zk_commitment_hash": receipt.zk_commitment_hash,
                    "tx_hash": receipt.tx_hash,
                    "block_number": receipt.block_number,
                    "network_name": receipt.network_name,
                    "is_verified_on_chain": receipt.is_verified_on_chain,
                },
            },
            status=status.HTTP_201_CREATED,
        )
