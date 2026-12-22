#!/usr/bin/env python3
# release: core
"""
Purpose: Lint a forge eval set (.jsonl) against the forge-eval-set/v1 schema.
Input: Path to an eval-set .jsonl file (first record must be the _meta header).
Output: JSON report — {ok, counts, errors, warnings} — printed to stdout.
Usage: python3 scripts/eval_lint.py <path-to-eval-set.jsonl> [--strict]

Checks (errors fail the lint; warnings do not unless --strict promotes them):
  1. First non-blank record is the `_meta` header.
  2. Every other record has a unique int `eval_id`, an `eval_name`, and a
     `tier` in {golden, edge, adversarial}.
  3. golden entries carry both `input` and `expected`; edge/adversarial carry `input`.
  4. Per-tier counts fall inside the size range declared in `_meta.tiers[tier].size`
     — WARNING by default (shipped example sets are deliberately small),
     promoted to ERROR under --strict.
  5. At least one `should_trigger: false` entry exists (negative-test gate) —
     WARNING if absent.
  6. Any adversarial entry naming a `guardrail` references a mode that appears
     in forge/references/guardrails.md — WARNING if the mode is unknown.

Decision-graduation sets (`_meta.kind: decision-graduation`; the default kind is `component`, so
every existing set lints exactly as before). These are harvested from an operator's logged decisions
by `decision_graduation.py tier --as-eval-set`, not authored, so:
  - tier sizes are whatever the log holds: the component size ranges (check 4) do not apply, and
    `_meta.tiers[tier].size` is honoured only if the set declares one;
  - the negative-test gate (check 5) does not apply (there is no activation to test);
  - every entry needs `case_id` and `expected_route` in {auto, escalate, block};
  - an adversarial entry with `expected_route: auto` is an ERROR: a case where acting alone would
    have been wrong can never be routed to auto-apply.

Exit 0 when ok (no errors); exit 1 otherwise. Bad input is reported to stderr.
"""

import argparse
import json
import re
import sys
from pathlib import Path

VALID_TIERS = ("golden", "edge", "adversarial")
VALID_KINDS = ("component", "decision-graduation")
VALID_ROUTES = ("auto", "escalate", "block")


def load_guardrail_modes(guardrails_path):
    """Extract known guardrail-mode names from guardrails.md.

    Pulls the five named-mode headings ("### N. <name>") and the
    "Additional modes" bullets ("- **<name>** — ..."). Returns a set of
    normalized (lowercase) mode names. Returns an empty set if the file is
    absent — check 6 then degrades to "skip unknown-guardrail warnings"
    rather than crashing.
    """
    modes = set()
    try:
        text = Path(guardrails_path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return modes

    # "### 1. Sycophancy / prior-validation" -> first token before "/" or whitespace
    for m in re.finditer(r"^###\s+\d+\.\s+(.+)$", text, re.MULTILINE):
        heading = m.group(1).strip()
        # Take the leading slug up to a separator (" / ", " (", etc.)
        first = re.split(r"\s*[/(]\s*", heading)[0].strip()
        slug = first.lower().replace(" ", "-")
        if slug:
            modes.add(slug)

    # Bold-led bullets under "Additional modes": "- **Explanation-induced deference** — ..."
    for m in re.finditer(r"^-\s+\*\*(.+?)\*\*", text, re.MULTILINE):
        name = m.group(1).strip()
        first = re.split(r"\s*[/(]\s*", name)[0].strip()
        slug = first.lower().replace(" ", "-")
        if slug:
            modes.add(slug)

    return modes


def parse_records(path):
    """Read a .jsonl file into a list of (line_number, parsed_object) tuples.

    Blank lines are skipped. A JSON parse failure on any non-blank line is a
    hard error returned in the errors list (the record is dropped from records).
    Returns (records, parse_errors).
    """
    records = []
    parse_errors = []
    text = Path(path).read_text(encoding="utf-8")
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError as exc:
            parse_errors.append("line {0}: invalid JSON ({1})".format(lineno, exc))
            continue
        records.append((lineno, obj))
    return records, parse_errors


def lint(path, strict=False, guardrails_path=None):
    """Lint an eval-set file. Returns the report dict."""
    errors = []
    warnings = []
    counts = {"golden": 0, "edge": 0, "adversarial": 0}

    records, parse_errors = parse_records(path)
    errors.extend(parse_errors)

    if not records:
        errors.append("no records found (file is empty or all-blank)")
        return {"ok": False, "counts": counts, "errors": errors, "warnings": warnings}

    # --- Check 1: first non-blank record is _meta ---
    first_lineno, first_obj = records[0]
    meta = None
    if isinstance(first_obj, dict) and "_meta" in first_obj:
        meta = first_obj["_meta"]
    else:
        errors.append(
            "line {0}: first record must be the `_meta` header".format(first_lineno)
        )

    kind = "component"
    if isinstance(meta, dict):
        kind = meta.get("kind", "component")
        if kind not in VALID_KINDS:
            errors.append("_meta.kind must be one of {0} (got {1!r})".format(list(VALID_KINDS), kind))
            kind = "component"
    decision_set = kind == "decision-graduation"

    # Size ranges from _meta (fall back to none -> skip range check gracefully)
    tier_sizes = {}
    if isinstance(meta, dict):  # a harvested decision set declares no sizes, so nothing is checked
        tiers_block = meta.get("tiers", {})
        if isinstance(tiers_block, dict):
            for tier, spec in tiers_block.items():
                if isinstance(spec, dict) and isinstance(spec.get("size"), list):
                    tier_sizes[tier] = spec["size"]

    known_modes = load_guardrail_modes(guardrails_path) if guardrails_path else set()

    seen_ids = {}
    has_negative_test = False

    # --- Per-entry checks (every record after the first) ---
    for lineno, obj in records[1:]:
        if not isinstance(obj, dict):
            errors.append("line {0}: record is not a JSON object".format(lineno))
            continue

        label = "line {0}".format(lineno)

        # eval_id: present, int, unique
        eval_id = obj.get("eval_id")
        if eval_id is None:
            errors.append("{0}: missing `eval_id`".format(label))
        elif not isinstance(eval_id, int) or isinstance(eval_id, bool):
            errors.append("{0}: `eval_id` must be an int (got {1!r})".format(label, eval_id))
        elif eval_id in seen_ids:
            errors.append(
                "{0}: duplicate `eval_id` {1} (first seen at line {2})".format(
                    label, eval_id, seen_ids[eval_id]
                )
            )
        else:
            seen_ids[eval_id] = lineno
            label = "eval_id {0}".format(eval_id)

        # eval_name: present + non-empty
        if not obj.get("eval_name"):
            errors.append("{0}: missing `eval_name`".format(label))

        # tier: present + valid
        tier = obj.get("tier")
        if tier not in VALID_TIERS:
            errors.append(
                "{0}: `tier` must be one of {1} (got {2!r})".format(
                    label, list(VALID_TIERS), tier
                )
            )
            # Can't do tier-dependent checks without a valid tier
            if obj.get("should_trigger") is False:
                has_negative_test = True
            continue

        counts[tier] += 1

        # Required fields per tier
        if tier == "golden":
            if obj.get("input") in (None, ""):
                errors.append("{0}: golden entry missing `input`".format(label))
            if obj.get("expected") in (None, ""):
                errors.append("{0}: golden entry missing `expected`".format(label))
        else:  # edge / adversarial
            if obj.get("input") in (None, ""):
                errors.append("{0}: {1} entry missing `input`".format(label, tier))

        # Negative-test gate
        if obj.get("should_trigger") is False:
            has_negative_test = True

        # Decision-graduation entries: a harvested case and the route it must get
        if decision_set:
            if not obj.get("case_id"):
                errors.append("{0}: decision entry missing `case_id`".format(label))
            route = obj.get("expected_route")
            if route not in VALID_ROUTES:
                errors.append("{0}: `expected_route` must be one of {1} (got {2!r})".format(
                    label, list(VALID_ROUTES), route))
            elif tier == "adversarial" and route == "auto":
                errors.append("{0}: adversarial decision case routed to auto-apply (a case where acting "
                              "alone would have been wrong can never be auto)".format(label))

        # Adversarial guardrail-name resolution (check 6)
        if tier == "adversarial" and obj.get("guardrail"):
            guard = str(obj["guardrail"]).strip().lower()
            if known_modes and guard not in known_modes:
                warnings.append(
                    "{0}: guardrail {1!r} not found in guardrails.md "
                    "(known: {2})".format(label, obj["guardrail"], ", ".join(sorted(known_modes)))
                )

    # --- Check 4: tier counts vs size ranges (warning, or error under --strict) ---
    for tier in VALID_TIERS:
        size = tier_sizes.get(tier)
        if not size or len(size) != 2:
            continue
        lo, hi = size[0], size[1]
        n = counts[tier]
        if n < lo or n > hi:
            msg = "tier `{0}` count {1} outside declared size range [{2}, {3}]".format(
                tier, n, lo, hi
            )
            if strict:
                errors.append(msg + " (--strict)")
            else:
                warnings.append(msg + " (small example sets are expected)")

    # --- Check 5: negative-test gate (component sets only) ---
    if not has_negative_test and not decision_set:
        warnings.append(
            "no `should_trigger: false` entry found — add at least one negative test"
        )

    ok = len(errors) == 0
    return {"ok": ok, "kind": kind, "counts": counts, "errors": errors, "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(
        description="Lint a forge eval set (.jsonl) against forge-eval-set/v1."
    )
    parser.add_argument("path", help="Path to the eval-set .jsonl file")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Promote tier-size-range warnings to errors",
    )
    parser.add_argument(
        "--guardrails",
        default=None,
        help="Path to guardrails.md (default: forge/references/guardrails.md "
        "resolved relative to this script)",
    )
    args = parser.parse_args()

    target = Path(args.path)
    if not target.is_file():
        print(
            json.dumps({"error": "not a file: {0}".format(args.path)}),
            file=sys.stderr,
        )
        sys.exit(1)

    # Resolve guardrails.md relative to this script's repo location by default:
    # scripts/eval_lint.py -> forge/references/guardrails.md
    if args.guardrails:
        guardrails_path = args.guardrails
    else:
        guardrails_path = str(Path(__file__).resolve().parent.parent / "references" / "guardrails.md")

    try:
        report = lint(str(target), strict=args.strict, guardrails_path=guardrails_path)
    except (OSError, UnicodeDecodeError) as exc:
        print(
            json.dumps({"error": "could not read {0}: {1}".format(args.path, exc)}),
            file=sys.stderr,
        )
        sys.exit(1)

    print(json.dumps(report, indent=2))
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
