"""Harnais de contexte progressif des Agent Skills (AGENTS.md + SKILL.md).

Trois niveaux, pour ne donner au LLM que le contexte utile :
- niveau 0 : AGENTS.md (mission, outils, règles), toujours chargé ;
- niveau 1 : la *carte* de chaque skill (front-matter `name` + `description` des SKILL.md) ;
- niveau 2 : les instructions complètes d'un SKILL.md, chargées seulement pour les skills utilisées.

Auteurs (TunicChain-Sovereign, DS2 2026-2027, Track 1, ISG Tunis BI1-G4) : Maram Ben Ali, Ranim Trabelsi, Shahed Seddik, Saoud Nour, Rania Labidi.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

SPECS_DIR = Path(__file__).resolve().parent / "specs"
AGENTS_MD = Path(__file__).resolve().parent.parent / "AGENTS.md"


def _split_front_matter(text: str) -> tuple[dict, str]:
    """Sépare le front-matter YAML simple (clé: valeur) du corps Markdown."""
    if not text.startswith("---"):
        return {}, text
    _, head, body = text.split("---", 2)
    meta = {}
    for line in head.strip().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta, body.strip()


def list_skill_cards(specs_dir: Path = SPECS_DIR) -> list[dict]:
    """Niveau 1 : nom + description de chaque skill (sans charger les instructions)."""
    cards = []
    for path in sorted(specs_dir.glob("*/SKILL.md")):
        meta, _ = _split_front_matter(path.read_text(encoding="utf-8"))
        cards.append({"name": meta.get("name", path.parent.name), "description": meta.get("description", "")})
    return cards


def load_skill_instructions(name: str, specs_dir: Path = SPECS_DIR) -> str:
    """Niveau 2 : instructions complètes d'une skill (corps du SKILL.md)."""
    path = specs_dir / name / "SKILL.md"
    if not path.exists():
        raise KeyError(f"Skill inconnue : {name}")
    return _split_front_matter(path.read_text(encoding="utf-8"))[1]


def build_agent_context(used_skills: Optional[Iterable[str]] = None, agents_md: Path = AGENTS_MD) -> str:
    """Assemble le contexte progressif : AGENTS.md + cartes + détails des seules skills utilisées."""
    parts = [agents_md.read_text(encoding="utf-8").strip() if agents_md.exists() else ""]
    parts.append("## Skills disponibles (niveau 1)")
    parts += [f"- {c['name']} : {c['description']}" for c in list_skill_cards()]
    for name in dict.fromkeys(used_skills or []):  # sans doublon, ordre conservé
        parts.append(f"## Instructions de la skill {name} (niveau 2)")
        parts.append(load_skill_instructions(name))
    return "\n\n".join(p for p in parts if p)
