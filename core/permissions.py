"""core/permissions.py : module du projet TunicChain-Sovereign.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from rest_framework.permissions import BasePermission
from .models import StakeholderUser

Role = StakeholderUser.Role


class HasRole(BasePermission):
    """Vigile de base : laisse passer seulement les rôles de la liste allowed_roles."""
    allowed_roles = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.allowed_roles)


class IsCoopMember(HasRole):
    allowed_roles = (Role.COOP_MEMBER,)


class IsRegionalAuditor(HasRole):
    allowed_roles = (Role.REGIONAL_AUDITOR, Role.NATIONAL_ADMIN)


class IsNationalAdmin(HasRole):
    allowed_roles = (Role.NATIONAL_ADMIN,)


class IsAgentService(HasRole):
    allowed_roles = (Role.AGENT_SERVICE, Role.NATIONAL_ADMIN)