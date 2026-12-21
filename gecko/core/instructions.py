"""Roles and their instructions (SPEC §5 point 3): core base → role pieces → shared → subject pack.

Pieces are markdown files in gecko/prompts/, read fresh every turn so edits apply immediately.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

PROMPTS = Path(__file__).resolve().parents[1] / "prompts"


@dataclass(frozen=True)
class RoleSpec:
    pieces: tuple[str, ...]
    tools: tuple[str, ...]  # core tools this role may call (pack checkers are always added)


SPEAK = ("say", "ask", "hint", "mark")
ROLES: dict[str, RoleSpec] = {
    "goal_setter": RoleSpec(("goal",), ("say", "ask:goal", "set_goal")),
    "guide": RoleSpec(("guide",), SPEAK + ("commit_solution", "conclude", "offer_detour", "start_detour")),
    "checker": RoleSpec(("check",), SPEAK + ("commit_solution",)),
    "prober": RoleSpec(("learn",), ("say", "ask:probe", "probe_done", "end_detour")),
    "teacher": RoleSpec(("teach",), ("say", "teach", "ask:teach", "plan", "grade", "end_detour")),
    "practitioner": RoleSpec(("practise",), ("say", "ask", "hint", "mark")),
}
ROLE_FOR_MODE = {"guide": "guide", "conversation": "guide", "check": "checker", "learn": "prober",
                 "practise": "practitioner"}
SHARED = ("rules", "voice")


def _piece(name: str) -> str:
    path = PROMPTS / f"{name}.md"
    return path.read_text(encoding="utf-8").strip() if path.exists() else ""


def instructions(role: str, pack_prompt: str, refined: bool = False) -> str:
    parts = [_piece("base"), *(_piece(p) for p in ROLES[role].pieces), *(_piece(p) for p in SHARED), pack_prompt]
    if refined and role in ("teacher", "prober"):
        parts.append(_piece("lesson-refinement"))
    return "\n\n---\n\n".join(p for p in parts if p)
