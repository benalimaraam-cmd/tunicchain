"""Contrat commun à toutes les Agent Skills."""
from __future__ import annotations

from abc import ABC, abstractmethod


class BaseAgentSkill(ABC):
    """Une compétence = un nom, une description, et une méthode `run(payload) -> dict`.

    Toutes les skills renvoient un dictionnaire sérialisable (facile à logguer, à
    passer dans l'état de l'agent, et à inspecter à l'oral).
    """

    name: str = "base"
    description: str = ""

    @abstractmethod
    def run(self, payload: dict) -> dict:
        """Exécute la compétence. `payload` et le retour sont des dicts simples."""
        raise NotImplementedError

    def __call__(self, payload: dict) -> dict:
        return self.run(payload)

    def __repr__(self) -> str:  # pragma: no cover - cosmétique
        return f"<Skill {self.name}>"
