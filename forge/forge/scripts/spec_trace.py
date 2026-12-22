#!/usr/bin/env python3
# release: core
"""
Purpose: Trace tasks -> requirements coverage across a spec triplet, reporting
         orphan tasks (reference a non-existent requirement) and uncovered
         requirements (no task references them). Works as a CI-style gate.
Input: A spec directory containing requirements.md + tasks.md (design.md optional).
Output: JSON to stdout —
  {
    "requirements": ["R1", ...],
    "tasks": [{"task": "T3", "refs": ["R1", "R4"]}, ...],
    "orphan_tasks": [...],            # tasks referencing an undeclared R
    "uncovered_requirements": [...],  # R with no referencing task
    "coverage": 0.0-1.0
  }
Usage: python3 scripts/spec_trace.py <spec-dir>

ID convention (shared with the spec template author — honored exactly):
  - Requirement IDs are declared in requirements.md as headings matching
    `^###\\s+R(\\d+)\\b`   e.g.  "### R1 — Account creation".
  - Tasks in tasks.md reference requirements in a trailing parenthetical matching
    `\\(R\\d+(?:\\s*,\\s*R\\d+)*\\)`   e.g.  "- [ ] T3 -> build endpoint (R1, R4)".
    The task id is the first `T<digits>` token on the line (optional).

Exit 1 if orphan_tasks is non-empty OR coverage < 1.0 (gate semantics);
exit 0 only on a full, clean trace. Bad input is reported to stderr.
"""

import argparse
import json
import re
import sys
from pathlib import Path

REQ_HEADING_RE = re.compile(r"^###\s+(R\d+)\b", re.MULTILINE)
TASK_ID_RE = re.compile(r"\b(T\d+)\b")
REFS_PAREN_RE = re.compile(r"\((R\d+(?:\s*,\s*R\d+)*)\)")
REF_TOKEN_RE = re.compile(r"R\d+")


def _req_sort_key(rid):
    """Sort R-ids numerically (R2 before R10) rather than lexically."""
    return int(rid[1:])


def parse_requirements(requirements_text):
    """Return an ordered, de-duplicated list of requirement ids declared as
    `### R<n>` headings, sorted numerically."""
    found = []
    seen = set()
    for m in REQ_HEADING_RE.finditer(requirements_text):
        rid = m.group(1)
        if rid not in seen:
            seen.add(rid)
            found.append(rid)
    return sorted(found, key=_req_sort_key)


def parse_tasks(tasks_text):
    """Parse tasks.md into a list of {task, refs} dicts.

    A line contributes a task entry only if it contains a trailing
    `(Rn, Rm, ...)` reference parenthetical. The task id is the first
    `T<digits>` token on that line, or null when the line has refs but no
    explicit T-id. Refs are de-duplicated per task, order preserved.
    """
    tasks = []
    for line in tasks_text.splitlines():
        paren = REFS_PAREN_RE.search(line)
        if not paren:
            continue
        refs = []
        seen = set()
        for tok in REF_TOKEN_RE.findall(paren.group(1)):
            if tok not in seen:
                seen.add(tok)
                refs.append(tok)
        if not refs:
            continue
        tid_match = TASK_ID_RE.search(line)
        task_id = tid_match.group(1) if tid_match else None
        tasks.append({"task": task_id, "refs": refs})
    return tasks


def trace(spec_dir):
    """Run the trace over a spec directory. Returns (report, fatal_error_or_None)."""
    path = Path(spec_dir)
    req_file = path / "requirements.md"
    tasks_file = path / "tasks.md"

    if not req_file.is_file():
        return None, "requirements.md not found in {0}".format(spec_dir)
    if not tasks_file.is_file():
        return None, "tasks.md not found in {0}".format(spec_dir)

    try:
        requirements = parse_requirements(req_file.read_text(encoding="utf-8"))
        tasks = parse_tasks(tasks_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        return None, "could not read spec files: {0}".format(exc)

    req_set = set(requirements)

    # Referenced requirement ids across all tasks
    referenced = set()
    for t in tasks:
        referenced.update(t["refs"])

    # Orphan tasks: any task referencing at least one undeclared requirement.
    orphan_tasks = []
    for t in tasks:
        bad = [r for r in t["refs"] if r not in req_set]
        if bad:
            orphan_tasks.append(
                {"task": t["task"], "refs": t["refs"], "missing": sorted(bad, key=_req_sort_key)}
            )

    # Uncovered requirements: declared but never referenced by any task.
    uncovered = sorted([r for r in requirements if r not in referenced], key=_req_sort_key)

    if requirements:
        covered = sum(1 for r in requirements if r in referenced)
        coverage = round(covered / len(requirements), 4)
    else:
        # No requirements declared: nothing to cover. Treat as full coverage
        # (1.0) so an empty-but-valid spec is not a false gate failure; the
        # orphan_tasks check still fires if tasks reference phantom Rs.
        coverage = 1.0

    report = {
        "requirements": requirements,
        "tasks": tasks,
        "orphan_tasks": orphan_tasks,
        "uncovered_requirements": uncovered,
        "coverage": coverage,
    }
    return report, None


def main():
    parser = argparse.ArgumentParser(
        description="Trace tasks -> requirements coverage across a spec triplet."
    )
    parser.add_argument("spec_dir", help="Spec directory (requirements.md + tasks.md)")
    args = parser.parse_args()

    if not Path(args.spec_dir).is_dir():
        print(
            json.dumps({"error": "not a directory: {0}".format(args.spec_dir)}),
            file=sys.stderr,
        )
        sys.exit(1)

    report, fatal = trace(args.spec_dir)
    if fatal is not None:
        print(json.dumps({"error": fatal}), file=sys.stderr)
        sys.exit(1)

    print(json.dumps(report, indent=2))

    clean = (not report["orphan_tasks"]) and report["coverage"] >= 1.0
    sys.exit(0 if clean else 1)


if __name__ == "__main__":
    main()
