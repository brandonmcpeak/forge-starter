#!/usr/bin/env python3
# release: core
"""
Purpose: Detect skill-hygiene patterns forge must RAISE (never auto-fix):
         (1) version history carried in the SKILL.md body,
         (2) changelog-shaped frontmatter keys (incl. version entries piling up in
             `graduation_notes`),
         (3) a SKILL.md body over the line budget.
Convention: forge/references/anatomy.md § "Version history lives in references/changelog.md".
Input:  a skill directory, or --all <skills-root>
Output: JSON (default) or a markdown table (--table). Report-only; never edits a file.
Usage:  python3 skill_hygiene.py <skill_dir>
        python3 skill_hygiene.py --all ~/.claude/skills [--table] [--usage counts.tsv]
Exit:   0 always, unless --strict and any finding (then 1).

Why a body changelog matters and a frontmatter one mostly does not: Claude Code strips
frontmatter when a skill activates and injects the BODY whole. A body changelog costs its
full size on every activation. A frontmatter changelog costs 0 activation tokens; it is
flagged at lower severity because it is still in the wrong home (and `graduation_notes`
is owned by rules-conditional/skill-lifecycle-status.md as a forward-looking field).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

BODY_LINE_BUDGET = 500

# A heading whose WHOLE title is a version-log name. Deliberately exact: "Versioning
# Strategies" (API design content) and "Changelog Generation" (a skill that teaches
# changelog writing) must NOT match.
CHANGELOG_HEADING = re.compile(
    r"^(#{1,4})\s+(?:version history|versions?|changelog|change log|version log|evolution log|"
    r"update log|release log|version notes|"
    r"revision history|release history|release notes|history|recent changes|changes)"
    r"\s*(?:\([^)]*\))?\s*:?\s*$",
    re.I,
)
# A heading that IS a version entry: "### v1.3.0 (2026-09-01)". The `v` is required:
# bare "## 1.6 The audience axis" / "#### 2.1 Acceptance of Terms" are numbered sections.
VERSION_ENTRY_HEADING = re.compile(r"^(#{2,4})\s+v\d+\.\d+(?:\.\d+)?\b")
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s")
CHANGELOG_KEY = re.compile(
    r"^(\s*)(changelog\w*|version_history|version_log|history|revisions|"
    r"release_notes|recent_changes|changes|evolved)\s*:",
    re.I,
)
VERSION_TOKEN = re.compile(r"\bv\d+\.\d+(?:\.\d+)?\b")
DATE_TOKEN = re.compile(r"\b20\d\d-\d\d-\d\d\b")


def split_frontmatter(text: str) -> tuple[list[str], list[str]]:
    """Return (frontmatter_lines, body_lines). Body = what activation injects."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return [], lines
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], lines[i + 1:]
    return [], lines


def _block(lines: list[str], start: int) -> list[str]:
    """Lines of an indented YAML block that begins at `start` (the key line)."""
    indent = len(lines[start]) - len(lines[start].lstrip())
    out = [lines[start]]
    for ln in lines[start + 1:]:
        if ln.strip() and (len(ln) - len(ln.lstrip())) <= indent:
            break
        out.append(ln)
    return out


def frontmatter_findings(fm: list[str]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for i, ln in enumerate(fm):
        m = CHANGELOG_KEY.match(ln)
        if m:
            blk = _block(fm, i)
            findings.append({
                "kind": "frontmatter-changelog-key",
                "severity": "LOW",
                "detail": f"frontmatter key `{m.group(2)}` ({len(blk)} lines) is a version log",
                "lines": len(blk),
                "chars": len("\n".join(blk)),
            })
        elif re.match(r"^\s*graduation_notes\s*:", ln):
            blk = _block(fm, i)
            entries = [b for b in blk if VERSION_TOKEN.search(b) and DATE_TOKEN.search(b)]
            if len(entries) >= 2:
                findings.append({
                    "kind": "graduation-notes-version-log",
                    "severity": "LOW",
                    "detail": (f"`graduation_notes` carries {len(entries)} dated version entries; "
                               "it is a forward-looking field (skill-lifecycle-status.md), "
                               "version history belongs in references/changelog.md"),
                    "lines": len(blk),
                    "chars": len("\n".join(blk)),
                })
    return findings


def body_findings(body: list[str]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    in_fence = False
    heads: list[tuple[int, int]] = []  # (line index, level) of real headings
    for i, ln in enumerate(body):
        if FENCE.match(ln):
            in_fence = not in_fence
            continue
        if not in_fence:
            h = HEADING.match(ln)
            if h:
                heads.append((i, len(h.group(1))))

    def section_end(idx: int, level: int) -> int:
        for j, lv in heads:
            if j > idx and lv <= level:
                return j
        return len(body)

    version_entry_run: list[int] = []
    flagged: list[tuple[int, int]] = []  # spans already reported as changelog sections
    for idx, level in heads:
        ln = body[idx]
        if CHANGELOG_HEADING.match(ln):
            end = section_end(idx, level)
            sect = body[idx:end]
            content = [s for s in sect[1:] if s.strip()]
            # Tolerated: a pointer-only section ("see references/changelog.md").
            if len(content) <= 1 and any("changelog.md" in s for s in content):
                continue
            flagged.append((idx, end))
            findings.append({
                "kind": "body-changelog-section",
                "severity": "MEDIUM",
                "detail": f"body section `{ln.strip()}` at body line {idx + 1} ({len(sect)} lines)",
                "line": idx + 1,
                "lines": len(sect),
                "chars": len("\n".join(sect)),
            })
        elif VERSION_ENTRY_HEADING.match(ln) and not any(a < idx < b for a, b in flagged):
            version_entry_run.append(idx)
    if len(version_entry_run) >= 2:
        findings.append({
            "kind": "body-version-entry-headings",
            "severity": "MEDIUM",
            "detail": (f"{len(version_entry_run)} headings named as versions "
                       f"(first at body line {version_entry_run[0] + 1})"),
            "line": version_entry_run[0] + 1,
            "lines": None,
            "chars": None,
        })
    n = len(body)
    if n > BODY_LINE_BUDGET:
        findings.append({
            "kind": "body-over-budget",
            "severity": "MEDIUM",
            "detail": f"SKILL.md body is {n} lines (budget {BODY_LINE_BUDGET}); propose a split along how the skill is used (phases, modes, callers), not by biggest chunk; do not auto-split",
            "lines": n,
            "chars": len("\n".join(body)),
        })
    return findings


def check(skill_dir: Path) -> dict[str, Any]:
    skill_md = skill_dir / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    fm, body = split_frontmatter(text)
    real = os.path.realpath(skill_dir)
    return {
        "skill": skill_dir.name,
        "realpath": real,
        "upstream": "/upstream/" in real,
        "body_lines": len(body),
        "body_chars": len("\n".join(body)),
        "has_changelog_file": (skill_dir / "references" / "changelog.md").exists(),
        "findings": frontmatter_findings(fm) + body_findings(body),
    }


def load_usage(path: str | None) -> dict[str, int]:
    usage: dict[str, int] = {}
    if not path:
        return usage
    for ln in Path(path).read_text().splitlines():
        parts = ln.split()
        if len(parts) >= 2 and parts[0].isdigit():
            usage[parts[1]] = int(parts[0])
    return usage


def table(results: list[dict[str, Any]], usage: dict[str, int]) -> str:
    rows = []
    for r in results:
        if not r["findings"]:
            continue
        acts = usage.get(r["skill"], 0)
        waste = sum((f["chars"] or 0) for f in r["findings"]
                    if f["kind"] == "body-changelog-section")
        rows.append((waste // 4 * acts, r, acts, waste))
    rows.sort(key=lambda t: (-t[0], -t[1]["body_lines"]))
    out = ["| Rank | Skill | Activations (30d) | Body lines | Body-changelog tokens/activation | "
           "Tokens wasted (30d) | Findings |",
           "|---|---|---|---|---|---|---|"]
    for i, (score, r, acts, waste) in enumerate(rows, 1):
        kinds = "; ".join(f["detail"] for f in r["findings"])
        tag = " (upstream)" if r["upstream"] else ""
        out.append(f"| {i} | `{r['skill']}`{tag} | {acts} | {r['body_lines']} | ~{waste // 4:,} | "
                   f"~{score:,} | {kinds} |")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("skill_dir", nargs="?")
    ap.add_argument("--all", metavar="ROOT", help="scan every <ROOT>/*/SKILL.md (realpath-deduped)")
    ap.add_argument("--table", action="store_true", help="markdown table instead of JSON")
    ap.add_argument("--usage", help="`uniq -c` style file: '<count> <skill>' per line")
    ap.add_argument("--strict", action="store_true", help="exit 1 if any finding")
    a = ap.parse_args()
    if not a.skill_dir and not a.all:
        ap.error("give a skill_dir or --all ROOT")
    dirs: list[Path] = []
    if a.all:
        seen: set[str] = set()
        for d in sorted(Path(os.path.expanduser(a.all)).iterdir()):
            if (d / "SKILL.md").is_file():
                rp = os.path.realpath(d)
                if rp not in seen:
                    seen.add(rp)
                    dirs.append(d)
    else:
        dirs = [Path(os.path.expanduser(a.skill_dir))]
    results = [check(d) for d in dirs]
    if a.table:
        print(table(results, load_usage(a.usage)))
    else:
        print(json.dumps(results if a.all else results[0], indent=2))
    return 1 if a.strict and any(r["findings"] for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
