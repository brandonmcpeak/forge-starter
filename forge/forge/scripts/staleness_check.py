#!/usr/bin/env python3
# release: core
"""
Purpose: Check a Forge skill for staleness signals — outdated dates, pinned
         library versions, deprecated model names, or missing last_verified fields.
Input: Path to a skill directory or SKILL.md file
Output: JSON report with staleness findings

Usage: python3 scripts/staleness_check.py /path/to/skill [--days-threshold N]

Staleness does NOT block publish (unlike security_scan.py). It produces warnings
that inform the evolve workflow and optionally emit /aiops goals.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any


DEFAULT_DAYS_THRESHOLD = 180  # 6 months

# Model names that are known-deprecated or likely stale if pinned
STALE_MODEL_PATTERNS: list[tuple[str, str]] = [
    (r"claude-1\b", "claude-1.x is deprecated — use claude-3.5-sonnet or later"),
    (r"claude-2\b", "claude-2.x is deprecated — use claude-3.5-sonnet or later"),
    (r"claude-instant", "claude-instant is deprecated — use haiku or sonnet"),
    (r"gpt-3\.5-turbo-0301", "gpt-3.5-turbo-0301 is a pinned snapshot that may be retired"),
    (r"gpt-4-0314", "gpt-4-0314 is a pinned snapshot that may be retired"),
]

# Library version pinning patterns
PINNED_VERSION_PATTERNS: list[tuple[str, str]] = [
    (r"(?:requires?|install|pip\s+install)\s+\S+==[\d.]+",
     "Pinned library version — check if upgrade is available"),
    (r"npm\s+install\s+\S+@[\d.]+",
     "Pinned npm package version — check if upgrade is available"),
    (r"anthropic[_-]?sdk\s*==?\s*[\d.]+",
     "Pinned Anthropic SDK version — may miss new features"),
]

# Date patterns that look stale
DATE_PATTERNS = [
    re.compile(r"\b(20\d{2})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\b"),  # YYYY-MM-DD
]


def _parse_date(date_str: str) -> date | None:
    """Try to parse a date string in common formats."""
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    return None


def check_frontmatter_staleness(
    fm: dict[str, Any],
    days_threshold: int,
    today: date,
) -> list[dict[str, Any]]:
    """Check frontmatter fields for staleness indicators."""
    findings: list[dict[str, Any]] = []

    # Check last_verified / last-verified field
    last_verified_raw = fm.get("last_verified") or fm.get("last-verified") or fm.get("metadata", {})
    if isinstance(last_verified_raw, dict):
        last_verified_raw = last_verified_raw.get("last_verified") or last_verified_raw.get("last-verified")

    if not last_verified_raw:
        findings.append({
            "type": "missing_field",
            "field": "last_verified",
            "message": "No 'last_verified' date in frontmatter — add to track freshness",
            "severity": "MEDIUM",
        })
    else:
        lv_date = _parse_date(str(last_verified_raw))
        if lv_date:
            age_days = (today - lv_date).days
            if age_days > days_threshold:
                findings.append({
                    "type": "stale_date",
                    "field": "last_verified",
                    "value": str(last_verified_raw),
                    "age_days": age_days,
                    "threshold_days": days_threshold,
                    "message": f"last_verified is {age_days} days old (threshold: {days_threshold})",
                    "severity": "MEDIUM",
                })

    # Check model field
    model_val = fm.get("model", "")
    if model_val and model_val not in ("inherit", "sonnet", "opus", "haiku"):
        for pattern, desc in STALE_MODEL_PATTERNS:
            if re.search(pattern, model_val, re.IGNORECASE):
                findings.append({
                    "type": "stale_model",
                    "field": "model",
                    "value": model_val,
                    "message": desc,
                    "severity": "HIGH",
                })

    return findings


def check_body_staleness(
    body: str,
    days_threshold: int,
    today: date,
) -> list[dict[str, Any]]:
    """Check body text for staleness indicators."""
    findings: list[dict[str, Any]] = []
    lines = body.split("\n")

    # Check for stale model references
    for pattern, desc in STALE_MODEL_PATTERNS:
        for i, line in enumerate(lines, 1):
            if re.search(pattern, line, re.IGNORECASE):
                findings.append({
                    "type": "stale_model_reference",
                    "line": i,
                    "snippet": line.strip()[:80],
                    "message": desc,
                    "severity": "MEDIUM",
                })

    # Check for pinned library versions
    for pattern, desc in PINNED_VERSION_PATTERNS:
        for match in re.finditer(pattern, body, re.IGNORECASE):
            line_num = body[:match.start()].count("\n") + 1
            findings.append({
                "type": "pinned_version",
                "line": line_num,
                "snippet": match.group(0)[:80],
                "message": desc,
                "severity": "LOW",
            })

    # Check for dates in body that are significantly old
    for date_pattern in DATE_PATTERNS:
        for match in date_pattern.finditer(body):
            date_str = match.group(0)
            parsed = _parse_date(date_str)
            if parsed:
                age_days = (today - parsed).days
                if age_days > days_threshold * 2:  # 2× threshold for body dates (less strict)
                    line_num = body[:match.start()].count("\n") + 1
                    # Skip dates in headings that look like changelog entries
                    context_line = lines[line_num - 1] if line_num <= len(lines) else ""
                    if not re.match(r"^#{1,3}\s+", context_line):
                        findings.append({
                            "type": "old_date_in_body",
                            "line": line_num,
                            "value": date_str,
                            "age_days": age_days,
                            "message": f"Date {date_str} is {age_days} days old — verify still accurate",
                            "severity": "LOW",
                        })

    return findings


def parse_frontmatter_simple(content: str) -> tuple[dict[str, Any], str]:
    """Minimal frontmatter parser (stdlib only)."""
    if not content.startswith("---"):
        return {}, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content
    yaml_text = parts[1].strip()
    body = parts[2].strip()
    fm: dict[str, Any] = {}
    for line in yaml_text.split("\n"):
        match = re.match(r"^([a-z_-]+):\s*(.*)", line.strip())
        if match:
            key, value = match.group(1), match.group(2).strip()
            fm[key] = value.strip('"').strip("'")
    return fm, body


def check_staleness(
    skill_path: Path,
    days_threshold: int = DEFAULT_DAYS_THRESHOLD,
) -> dict[str, Any]:
    """Run staleness check on a skill directory."""
    today = date.today()
    all_findings: list[dict[str, Any]] = []

    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        return {"status": "error", "message": f"SKILL.md not found in {skill_path}"}

    content = skill_md.read_text()
    fm, body = parse_frontmatter_simple(content)

    all_findings.extend(check_frontmatter_staleness(fm, days_threshold, today))
    all_findings.extend(check_body_staleness(body, days_threshold, today))

    # Check scripts too
    scripts_dir = skill_path / "scripts"
    if scripts_dir.exists():
        for script in sorted(scripts_dir.rglob("*.py")):
            script_text = script.read_text()
            script_findings = check_body_staleness(script_text, days_threshold, today)
            rel = str(script.relative_to(skill_path))
            for f in script_findings:
                f["source"] = rel
            all_findings.extend(script_findings)

    high = [f for f in all_findings if f.get("severity") == "HIGH"]
    medium = [f for f in all_findings if f.get("severity") == "MEDIUM"]
    low = [f for f in all_findings if f.get("severity") == "LOW"]

    return {
        "status": "pass" if not all_findings else "warn",
        "path": str(skill_path),
        "today": str(today),
        "days_threshold": days_threshold,
        "findings_total": len(all_findings),
        "high_count": len(high),
        "medium_count": len(medium),
        "low_count": len(low),
        "high": high,
        "medium": medium,
        "low": low,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Check a Forge skill for staleness signals"
    )
    parser.add_argument("path", help="Path to skill directory")
    parser.add_argument(
        "--days-threshold",
        type=int,
        default=DEFAULT_DAYS_THRESHOLD,
        help=f"Days before last_verified is considered stale (default: {DEFAULT_DAYS_THRESHOLD})",
    )
    parser.add_argument(
        "--emit-aiops",
        action="store_true",
        help="Create an /aiops queue entry when MEDIUM/HIGH findings are present",
    )
    args = parser.parse_args()

    skill_path = Path(args.path).resolve()
    if not skill_path.is_dir():
        print(json.dumps({"status": "error", "message": f"Not a directory: {args.path}"}),
              file=sys.stderr)
        sys.exit(1)

    result = check_staleness(skill_path, args.days_threshold)
    print(json.dumps(result, indent=2))

    # Optional: emit staleness goal to /aiops queue
    if args.emit_aiops and (result.get("high_count", 0) + result.get("medium_count", 0)) > 0:
        try:
            import subprocess as _sp
            aiops_script = Path(__file__).resolve().parent / "aiops_emit.py"
            skill_name = skill_path.name
            last_v = ""
            if result.get("high"):
                last_v = result["high"][0].get("message", "")
            elif result.get("medium"):
                last_v = result["medium"][0].get("message", "")
            _sp.run([
                sys.executable, str(aiops_script),
                "--type", "goal",
                "--title", f"Staleness: {skill_name}",
                "--tags", "staleness,refresh",
                "--priority", "p4",
                "--body", f"Skill '{skill_name}' has staleness findings: {last_v}",
            ], check=False)
        except Exception:
            pass  # /aiops emit failure never blocks staleness check

    sys.exit(0)  # staleness never blocks (unlike security_scan.py)
