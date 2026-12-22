#!/usr/bin/env python3
# release: core
"""
Purpose: Phase-0 triage gate — score user intent against the ecosystem index and
         decide whether to CREATE, USE_EXISTING, IMPROVE, COMPOSE, or CLARIFY.
Input:   Intent string (natural language)
Output:  JSON triage result with decision, confidence, and matched skills
Usage:   python3 scripts/triage_intent.py "intent string" [--json] [--threshold 80]

Exit codes:
  0 — CREATE (proceed to build)
  1 — USE_EXISTING or IMPROVE or COMPOSE (existing coverage found)
  2 — CLARIFY (intent too ambiguous to route)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# Default confidence thresholds (match triage-gates.md)
THRESHOLD_USE_EXISTING = 80   # ≥80% → USE_EXISTING
THRESHOLD_IMPROVE_LOW = 50    # 50–79% → IMPROVE
# <50% → CREATE

# Max tokens for rough content estimate (not used for exact scoring — heuristic only)
_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "that", "this", "it", "i", "you", "we", "they", "my", "your", "their",
    "skill", "skills", "want", "need", "build", "create", "make", "help",
    "me", "when", "how", "what", "which", "do", "can", "use", "using",
    "new", "existing", "add",
}


def _tokenize(text: str) -> list[str]:
    """Lowercase, strip punctuation, remove stopwords."""
    words = re.findall(r"[a-z][a-z0-9_-]*", text.lower())
    return [w for w in words if w not in _STOPWORDS and len(w) > 2]


def _score_match(intent_tokens: list[str], skill: dict[str, Any]) -> float:
    """
    Heuristic confidence score (0–100) for how well a skill covers the intent.

    Scoring factors:
    - Description keyword overlap (weight: 0.5)
    - Trigger phrase matching (weight: 0.35)
    - Tag/domain similarity (weight: 0.15)
    """
    if not intent_tokens:
        return 0.0

    intent_set = set(intent_tokens)

    # --- Description overlap ---
    desc_tokens = set(_tokenize(skill.get("description", "")))
    desc_overlap = len(intent_set & desc_tokens) / max(len(intent_set), 1)
    desc_score = min(desc_overlap * 2.0, 1.0)  # cap at 1.0, generous overlap

    # --- Trigger phrase matching ---
    triggers = skill.get("triggers", [])
    trigger_score = 0.0
    for trigger in triggers:
        t_tokens = set(_tokenize(trigger))
        overlap = len(intent_set & t_tokens) / max(len(intent_set | t_tokens), 1)
        if overlap > trigger_score:
            trigger_score = overlap

    # --- Tag similarity ---
    tags = set(skill.get("tags", []))
    tag_tokens = set()
    for tag in tags:
        tag_tokens.update(_tokenize(tag))
    tag_score = len(intent_set & tag_tokens) / max(len(intent_set), 1)
    tag_score = min(tag_score, 1.0)

    combined = (
        0.5 * desc_score +
        0.35 * trigger_score +
        0.15 * tag_score
    )
    return round(combined * 100, 1)


def load_ecosystem(cache_path: Path) -> list[dict[str, Any]]:
    """Load ecosystem index. Returns empty list if missing."""
    if not cache_path.exists():
        return []
    try:
        return json.loads(cache_path.read_text())
    except (json.JSONDecodeError, OSError):
        return []


def triage(
    intent: str,
    ecosystem: list[dict[str, Any]],
    threshold_use: int = THRESHOLD_USE_EXISTING,
    threshold_improve: int = THRESHOLD_IMPROVE_LOW,
) -> dict[str, Any]:
    """
    Run triage and return a structured result dict.

    Result fields:
      decision        — CREATE | USE_EXISTING | IMPROVE | COMPOSE | CLARIFY
      confidence      — top match confidence (0–100)
      top_match       — dict with name, description, score
      all_matches     — list of {name, score} for scores >= threshold_improve
      reasoning       — human-readable explanation
    """
    if not intent or not intent.strip():
        return {
            "decision": "CLARIFY",
            "confidence": 0,
            "top_match": None,
            "all_matches": [],
            "reasoning": "Intent string is empty. Please describe what you want the skill to do.",
        }

    intent_tokens = _tokenize(intent)
    if len(intent_tokens) < 2:
        return {
            "decision": "CLARIFY",
            "confidence": 0,
            "top_match": None,
            "all_matches": [],
            "reasoning": (
                "Intent is too short or composed only of common words. "
                "Please provide more context about what the skill should do."
            ),
        }

    if not ecosystem:
        return {
            "decision": "CREATE",
            "confidence": 0,
            "top_match": None,
            "all_matches": [],
            "reasoning": "Ecosystem index is empty or missing. Proceeding to CREATE (no conflicts possible).",
        }

    scored: list[tuple[float, dict[str, Any]]] = []
    for skill in ecosystem:
        score = _score_match(intent_tokens, skill)
        scored.append((score, skill))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_score, top_skill = scored[0]

    # Collect partial matches (above improve threshold)
    partial_matches = [
        {"name": s["name"], "description": s.get("description", ""), "score": sc}
        for sc, s in scored
        if sc >= threshold_improve
    ]

    # --- Decision logic (mirrors triage-gates.md) ---
    if top_score >= threshold_use:
        decision = "USE_EXISTING"
        reasoning = (
            f"High-confidence match ({top_score}%) to '{top_skill['name']}'. "
            "A skill already covers this intent — recommend using or extending it."
        )
    elif top_score >= threshold_improve:
        # Check for COMPOSE: multiple partial matches, no single dominant one
        high_partials = [m for m in partial_matches if m["score"] >= threshold_improve]
        if len(high_partials) >= 2 and top_score < (threshold_use - 10):
            decision = "COMPOSE"
            names = " + ".join(m["name"] for m in high_partials[:3])
            reasoning = (
                f"Intent spans {len(high_partials)} existing skills ({names}). "
                "Consider building an orchestrator or composition layer."
            )
        else:
            decision = "IMPROVE"
            reasoning = (
                f"Partial match ({top_score}%) to '{top_skill['name']}'. "
                "The closest skill covers part of this intent but has gaps. "
                "Recommend improving it via `/forge evolve` rather than building new."
            )
    else:
        decision = "CREATE"
        reasoning = (
            f"No existing skill covers this intent with sufficient confidence "
            f"(best match: {top_score}% for '{top_skill['name']}'). Proceeding to plan."
        )

    return {
        "decision": decision,
        "confidence": top_score,
        "top_match": {
            "name": top_skill["name"],
            "description": top_skill.get("description", ""),
            "score": top_score,
            "path": top_skill.get("path", ""),
        },
        "all_matches": partial_matches[:5],  # top 5 partial matches
        "reasoning": reasoning,
    }


def user_message(result: dict[str, Any]) -> str:
    """Format a user-facing message for the triage result."""
    decision = result["decision"]
    top = result.get("top_match")

    if decision == "USE_EXISTING":
        name = top["name"] if top else "unknown"
        path = top.get("path", "") if top else ""
        loc = f" at `{path}`" if path else ""
        return (
            f"A skill for this already exists: `{name}`{loc} "
            f"(confidence: {result['confidence']}%). Want to see it?"
        )
    elif decision == "IMPROVE":
        name = top["name"] if top else "unknown"
        return (
            f"The closest match is `{name}` (score: {result['confidence']}%) "
            f"but it doesn't fully cover your intent. Want to improve it instead via `/forge evolve`?"
        )
    elif decision == "COMPOSE":
        names = ", ".join(f"`{m['name']}`" for m in result["all_matches"][:3])
        return (
            f"Your intent spans multiple existing skills: {names}. "
            "Should we build an orchestrator that composes them?"
        )
    elif decision == "CLARIFY":
        return (
            "I need a bit more context — could you describe what the skill should "
            "do in a bit more detail? What triggers it, and what does it produce?"
        )
    else:  # CREATE
        return (
            f"No existing skill covers this intent with sufficient confidence "
            f"(best match: {result['confidence']}%). Proceeding to plan..."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase-0 triage gate for Forge")
    parser.add_argument("intent", help="Natural language description of the desired skill")
    parser.add_argument(
        "--cache",
        default=str(Path.home() / ".cache" / "forge" / "ecosystem.json"),
        help="Path to ecosystem index JSON (default: ~/.cache/forge/ecosystem.json)",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=THRESHOLD_USE_EXISTING,
        help=f"USE_EXISTING confidence threshold (default: {THRESHOLD_USE_EXISTING})",
    )
    parser.add_argument(
        "--json",
        dest="json_output",
        action="store_true",
        help="Output raw JSON instead of human-readable message",
    )
    args = parser.parse_args()

    ecosystem = load_ecosystem(Path(args.cache))
    result = triage(args.intent, ecosystem, threshold_use=args.threshold)

    if args.json_output:
        print(json.dumps(result, indent=2))
    else:
        print(f"[{result['decision']}] {user_message(result)}")
        if result["all_matches"]:
            print("\nTop matches:")
            for m in result["all_matches"]:
                print(f"  {m['score']:5.1f}%  {m['name']}")

    # Exit codes: 0=CREATE, 1=existing coverage found, 2=CLARIFY
    decision = result["decision"]
    if decision == "CREATE":
        sys.exit(0)
    elif decision == "CLARIFY":
        sys.exit(2)
    else:
        sys.exit(1)
