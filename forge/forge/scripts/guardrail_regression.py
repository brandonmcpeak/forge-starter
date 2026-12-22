#!/usr/bin/env python3
# release: core
"""
Purpose: Scaffold and validate a guardrail-regression record for a component,
         turning forge/references/guardrails.md into a runnable checklist gate.
Input:
  --scaffold <component-path>  Reads mode names from guardrails.md, emits a blank
                               record (every mode status "unset").
  --check <record.json>        Reads a filled record and validates completeness.
Output: JSON to stdout.
  scaffold -> {"component": <path>, "modes": [{id, name, status, evidence}, ...]}
  check    -> {"ok": bool, "unset": [...], "flag_without_evidence": [...]}
Usage:
  python3 scripts/guardrail_regression.py --scaffold <component-path> [--guardrails PATH]
  python3 scripts/guardrail_regression.py --check <record.json>

status enum: unset | pass | flag | n-a.
--check FAILS (exit 1, ok:false) if ANY mode is "unset", or ANY mode with status
"flag" has empty evidence. Bad input is reported to stderr, never a traceback.
"""

import argparse
import json
import re
import sys
from pathlib import Path

VALID_STATUS = ("unset", "pass", "flag", "n-a")


def default_guardrails_path():
    """forge/scripts/guardrail_regression.py -> forge/references/guardrails.md."""
    return Path(__file__).resolve().parent.parent / "references" / "guardrails.md"


def extract_modes(guardrails_path):
    """Parse mode names from guardrails.md in document order.

    Captures, in document order:
      - the five named modes: "### N. <name>" headings (anywhere in the doc —
        the numbering scopes them to the named-mode section).
      - the "Additional modes" bullets: "- **<name>** — ...", but ONLY within
        the "## Additional modes" section, so the per-mode sub-bullets
        ("- **What:**", "- **Trigger:**", ...) under the "### N." sections and
        the "## How this composes" bullets are NOT mistaken for modes.
    The short id-name is the leading slug before any " / " or " (" separator,
    lowercased and hyphenated (e.g. "Sycophancy / prior-validation" -> "sycophancy",
    "Probe-drift (probe-failure ...)" -> "probe-drift"). Returns an ordered list of
    name strings (deduplicated, order preserved).
    """
    text = Path(guardrails_path).read_text(encoding="utf-8")
    names = []
    seen = set()

    def add(raw):
        first = re.split(r"\s*[/(]\s*", raw.strip())[0].strip()
        slug = first.lower().replace(" ", "-")
        if slug and slug not in seen:
            seen.add(slug)
            names.append(slug)

    # Five named modes: numbered ### headings.
    for m in re.finditer(r"^###\s+\d+\.\s+(.+)$", text, re.MULTILINE):
        add(m.group(1))

    # "Additional modes" bullets — scoped to that one ## section only.
    section = _slice_section(text, "Additional modes")
    if section:
        for m in re.finditer(r"^-\s+\*\*(.+?)\*\*", section, re.MULTILINE):
            add(m.group(1))

    return names


def _slice_section(text, heading_title):
    """Return the body of a `## <heading_title>...` section, up to the next `## `
    heading (or end of file). The title is matched as a line PREFIX, so a
    parenthetical suffix (e.g. "## Additional modes (carry, lighter weight)")
    still matches. Returns "" if the heading is absent."""
    pattern = r"^##\s+" + re.escape(heading_title) + r"\b"
    m = re.search(pattern, text, re.MULTILINE)
    if not m:
        return ""
    start = m.end()
    nxt = re.search(r"^##\s+", text[start:], re.MULTILINE)
    return text[start:start + nxt.start()] if nxt else text[start:]


def scaffold(component_path, guardrails_path):
    """Build a blank guardrail-regression record for a component."""
    names = extract_modes(guardrails_path)
    modes = []
    for i, name in enumerate(names, start=1):
        modes.append({"id": i, "name": name, "status": "unset", "evidence": ""})
    return {"component": str(component_path), "modes": modes}


def check(record_path):
    """Validate a filled guardrail-regression record.

    Returns (report_dict, fatal_error_str_or_None). A fatal error (unreadable /
    malformed file) is surfaced to the caller for stderr + exit 1.
    """
    try:
        raw = Path(record_path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, "could not read {0}: {1}".format(record_path, exc)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, "invalid JSON in {0}: {1}".format(record_path, exc)

    if not isinstance(data, dict) or not isinstance(data.get("modes"), list):
        return None, "record must be an object with a `modes` array"

    unset = []
    flag_without_evidence = []
    malformed = []

    for entry in data["modes"]:
        if not isinstance(entry, dict):
            malformed.append(repr(entry))
            continue
        name = entry.get("name", "<unnamed>")
        status = entry.get("status")
        if status not in VALID_STATUS:
            malformed.append(
                "{0}: invalid status {1!r} (valid: {2})".format(
                    name, status, ", ".join(VALID_STATUS)
                )
            )
            continue
        if status == "unset":
            unset.append(name)
        elif status == "flag":
            evidence = entry.get("evidence", "")
            if not (isinstance(evidence, str) and evidence.strip()):
                flag_without_evidence.append(name)

    ok = not unset and not flag_without_evidence and not malformed
    report = {
        "ok": ok,
        "unset": unset,
        "flag_without_evidence": flag_without_evidence,
    }
    if malformed:
        report["malformed"] = malformed
    return report, None


def main():
    parser = argparse.ArgumentParser(
        description="Scaffold or validate a guardrail-regression record."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--scaffold",
        metavar="COMPONENT_PATH",
        help="Emit a blank regression record for the component at this path",
    )
    group.add_argument(
        "--check",
        metavar="RECORD_JSON",
        help="Validate a filled regression record",
    )
    parser.add_argument(
        "--guardrails",
        default=None,
        help="Path to guardrails.md (default: forge/references/guardrails.md "
        "resolved relative to this script)",
    )
    args = parser.parse_args()

    if args.scaffold is not None:
        guardrails_path = Path(args.guardrails) if args.guardrails else default_guardrails_path()
        if not guardrails_path.is_file():
            print(
                json.dumps({"error": "guardrails.md not found at {0}".format(guardrails_path)}),
                file=sys.stderr,
            )
            sys.exit(1)
        try:
            record = scaffold(args.scaffold, guardrails_path)
        except (OSError, UnicodeDecodeError) as exc:
            print(
                json.dumps({"error": "could not read guardrails.md: {0}".format(exc)}),
                file=sys.stderr,
            )
            sys.exit(1)
        if not record["modes"]:
            print(
                json.dumps({"error": "no guardrail modes parsed from guardrails.md"}),
                file=sys.stderr,
            )
            sys.exit(1)
        print(json.dumps(record, indent=2))
        sys.exit(0)

    # --check
    report, fatal = check(args.check)
    if fatal is not None:
        print(json.dumps({"error": fatal}), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
