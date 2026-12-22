#!/usr/bin/env python3
# release: core
"""
Purpose: Scan a Forge skill for security issues before publish.
Input: Path to a skill directory
Output: JSON report with severity-ranked findings
Usage: python3 scripts/security_scan.py /path/to/skill [--strict]

Severity levels:
  HIGH   — block publish (secrets, dangerous commands, code injection)
  MEDIUM — warn + require acknowledgment
  LOW    — informational

This script is a first-class quality gate. It runs automatically during
forge-build and forge-review. Publish is blocked on any HIGH finding.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


# --- Pattern definitions ---

HIGH_PATTERNS: list[tuple[str, str]] = [
    # Secrets / credentials
    (r"(?i)(api[_-]?key|apikey|secret[_-]?key|auth[_-]?token|access[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9+/]{16,}",
     "Possible hardcoded API key or token"),
    (r"(?i)(password|passwd|pwd)\s*[:=]\s*['\"][^'\"]{6,}['\"]",
     "Possible hardcoded password"),
    (r"sk-[A-Za-z0-9]{20,}",
     "Likely OpenAI / Anthropic API key"),
    (r"ghp_[A-Za-z0-9]{36}",
     "GitHub personal access token"),
    (r"AKIA[0-9A-Z]{16}",
     "AWS access key ID"),
    # Dangerous shell patterns
    (r"curl\s+[^\n]+\|\s*(ba)?sh",
     "curl-pipe-bash: executes arbitrary remote code"),
    (r"wget\s+[^\n]+\|\s*(ba)?sh",
     "wget-pipe-bash: executes arbitrary remote code"),
    (r"eval\s*\$\(",
     "eval $(…): arbitrary code execution via subshell"),
    (r"eval\s*`",
     "eval `…`: arbitrary code execution via backtick subshell"),
    (r"rm\s+-rf\s*/(?:\s|$)",
     "rm -rf / : deletes filesystem root"),
    (r"rm\s+-rf\s+~(?:\s|$|/)",
     "rm -rf ~/: deletes home directory"),
    # Unquoted shell variables in dangerous contexts
    (r"rm\s+-rf\s+\$[A-Za-z_][A-Za-z0-9_]*(?:\s|$)",
     "Unquoted shell variable passed to rm -rf"),
    (r"(?:DROP\s+TABLE|DELETE\s+FROM|TRUNCATE\s+TABLE)\s+['\$]",
     "SQL destructive operation with variable interpolation"),
]

MEDIUM_PATTERNS: list[tuple[str, str]] = [
    # Potentially dangerous but context-dependent
    (r"(?i)subprocess\.call\s*\(\s*shell\s*=\s*True",
     "subprocess.call(shell=True) allows command injection if input is not sanitized"),
    (r"os\.system\s*\(",
     "os.system() — prefer subprocess with explicit args to avoid shell injection"),
    (r"__import__\s*\(",
     "Dynamic import via __import__() — potential code injection"),
    (r"pickle\.loads?\s*\(",
     "pickle.load/loads can execute arbitrary code if data is untrusted"),
    (r"yaml\.load\s*\([^,)]+\)",
     "yaml.load without Loader argument is unsafe — use yaml.safe_load"),
    (r"(?i)--allow-root|--no-verify|--force(?:\s|$)",
     "Bypass/force flag in shell command — confirm this is intentional"),
    (r"chmod\s+[0-9]*7[0-9]*\s+",
     "World-writable chmod permission"),
    # Sensitive data patterns
    (r"(?i)(ssn|social.security|credit.card|cvv|card.number)\s*[:=]",
     "Possible PII / financial data reference in instructions"),
    (r"(?i)\.env(?:\s|$|/|'|\")",
     "Reference to .env file — confirm no secrets are read or logged"),
]

LOW_PATTERNS: list[tuple[str, str]] = [
    (r"https?://[^\s'\"]+\?[^\s'\"]*(?:key|token|secret|auth|password)=",
     "URL with credential-like query parameter"),
    (r"localhost:\d{4,5}",
     "Hardcoded localhost URL — may break in non-local environments"),
    (r"TODO.*(?i:security|auth|secret|token|password)",
     "Security-related TODO comment — should be resolved before publish"),
    (r"(?i)# noqa.*security",
     "Security lint suppression — confirm this is intentional"),
]

# Frontmatter fields that should never contain secrets
SENSITIVE_FM_FIELDS = {"metadata", "compatibility"}


def strip_markdown_code(text: str) -> str:
    """Remove content inside code fences and inline backtick spans to avoid false positives."""
    # Fenced code blocks: ```...``` (preserve line count)
    result = re.sub(
        r"```[^\n]*\n(.*?)```",
        lambda m: "```\n" + "\n" * m.group(1).count("\n") + "```",
        text,
        flags=re.DOTALL,
    )
    # Inline code spans: `...` on the same line (replace content with placeholder)
    result = re.sub(r"`[^`\n]+`", "`CODE`", result)
    return result


def scan_text(text: str, source_label: str) -> list[dict[str, Any]]:
    """Scan text for all severity patterns. Returns list of findings."""
    findings: list[dict[str, Any]] = []

    # Strip code in Markdown to avoid pattern-definition false positives
    if source_label.endswith(".md"):
        text = strip_markdown_code(text)

    for pattern, description in HIGH_PATTERNS:
        for match in re.finditer(pattern, text):
            findings.append({
                "severity": "HIGH",
                "source": source_label,
                "description": description,
                "line": text[:match.start()].count("\n") + 1,
                "snippet": _redact(match.group(0)),
            })

    for pattern, description in MEDIUM_PATTERNS:
        for match in re.finditer(pattern, text):
            findings.append({
                "severity": "MEDIUM",
                "source": source_label,
                "description": description,
                "line": text[:match.start()].count("\n") + 1,
                "snippet": match.group(0)[:80],
            })

    for pattern, description in LOW_PATTERNS:
        for match in re.finditer(pattern, text):
            findings.append({
                "severity": "LOW",
                "source": source_label,
                "description": description,
                "line": text[:match.start()].count("\n") + 1,
                "snippet": match.group(0)[:80],
            })

    return findings


def _redact(text: str) -> str:
    """Redact the likely-secret part of a matched string."""
    # Keep first 8 chars, replace rest with ***
    if len(text) > 12:
        return text[:8] + "***[REDACTED]"
    return "***[REDACTED]"


def scan_skill(skill_path: Path, strict: bool = False) -> dict[str, Any]:
    """Scan all relevant files in a skill directory."""
    all_findings: list[dict[str, Any]] = []

    # Scan SKILL.md
    skill_md = skill_path / "SKILL.md"
    if skill_md.exists():
        all_findings.extend(scan_text(skill_md.read_text(), "SKILL.md"))

    # Scan scripts/ (excluding this scanner itself to avoid self-matching pattern strings)
    scripts_dir = skill_path / "scripts"
    if scripts_dir.exists():
        for script in sorted(scripts_dir.rglob("*.py")):
            if script.name == "security_scan.py":
                continue  # Skip self — pattern strings would match themselves
            rel = str(script.relative_to(skill_path))
            all_findings.extend(scan_text(script.read_text(), rel))
        for script in sorted(scripts_dir.rglob("*.sh")):
            rel = str(script.relative_to(skill_path))
            all_findings.extend(scan_text(script.read_text(), rel))

    # Scan agent files
    agents_dir = skill_path / "agents"
    if agents_dir.exists():
        for agent in sorted(agents_dir.rglob("*.md")):
            rel = str(agent.relative_to(skill_path))
            all_findings.extend(scan_text(agent.read_text(), rel))

    # Scan sub-skills
    skills_dir = skill_path / "skills"
    if skills_dir.exists():
        for sub_skill_md in sorted(skills_dir.rglob("SKILL.md")):
            rel = str(sub_skill_md.relative_to(skill_path))
            all_findings.extend(scan_text(sub_skill_md.read_text(), rel))

    high = [f for f in all_findings if f["severity"] == "HIGH"]
    medium = [f for f in all_findings if f["severity"] == "MEDIUM"]
    low = [f for f in all_findings if f["severity"] == "LOW"]

    blocked = len(high) > 0
    if strict:
        blocked = blocked or len(medium) > 0

    return {
        "status": "blocked" if blocked else "pass",
        "path": str(skill_path),
        "findings_total": len(all_findings),
        "high_count": len(high),
        "medium_count": len(medium),
        "low_count": len(low),
        "blocked": blocked,
        "high": high,
        "medium": medium,
        "low": low,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Scan a Forge skill for security issues"
    )
    parser.add_argument("path", help="Path to skill directory")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Also block on MEDIUM findings (default: only block on HIGH)",
    )
    args = parser.parse_args()

    skill_path = Path(args.path).resolve()
    if not skill_path.is_dir():
        print(json.dumps({"status": "error", "message": f"Not a directory: {args.path}"}),
              file=sys.stderr)
        sys.exit(1)

    result = scan_skill(skill_path, strict=args.strict)
    print(json.dumps(result, indent=2))

    if result["blocked"]:
        print(f"\n[BLOCKED] {result['high_count']} HIGH finding(s) prevent publish.", file=sys.stderr)
        sys.exit(2)  # Exit 2 = blocking error (Claude Code hook convention)
    sys.exit(0)
