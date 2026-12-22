#!/usr/bin/env python3
# release: core
"""
Purpose: The single-writer capture forcing-function for forge-track (the maturation loop).
         Writes to a capability's append-only JSONL ledger. This is the mechanism that
         REPLACES a prose "remember to log at close-out" law (which gets
         forgotten without a sound). A real close-out
         event (e.g. a submit script) calls `append`; an independent
         attestation event calls `attest`; setup calls `enroll`.

         Design laws enforced structurally here:
           - Single-writer: every write goes through this script + an flock, and the
             default ledger lives OUTSIDE any git working tree (branch-fork-immune) — the
             fix for the F3 "learnings forked across parallel worktrees" failure.
           - Append-only: records are only ever appended, never mutated. A later truth
             (an attestation that overrides a run's self-report) is a NEW record, so the
             history is auditable.
           - NONE-by-default: nothing is captured unless a real event calls this. There is
             no ambient scraper; over-capture is the dominant failure mode.
           - The writer stamps `ts` (the model never supplies it) and never judges
             cleanliness — cleanliness is decided later by evaluate_gate.py from the
             independent attestation record, never from the run's own self-report.

Input:   A subcommand (enroll | append | attest) with flags. See --help per subcommand.
Output:  Structured JSON on stdout: {"status": ..., "ledger": ..., "record": {...}}.
Usage:
  python3 track_run.py enroll --capability convergence --mode active \\
      --close-out-event "integration:submit" --min-clean-runs 2 --source <path>
  python3 track_run.py append --capability convergence --run-id TASK-12 \\
      --close-out-event "integration:submit" --terminal-state converged \\
      --harness-refinement none --branch claude/task-12 --residual 0
  python3 track_run.py attest --capability convergence --run-id TASK-12 \\
      --type eye-sign --verdict clean --by operator --ref "TASK-12 -> Done"

Environment:
  FORGE_TRACK_HOME — override the runtime data dir (default: ~/.claude/forge-track)

Exit codes:
  0 — written (or dry run)
  1 — error (bad args, unenrolled capability, eligibility violation)
  2 — blocked (reserved; consistent with other forge scripts)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"

VALID_MODES = {"learning", "active"}
VALID_ATTESTATION_TYPES = {"eye-sign", "independent-review", "no-miss-report"}
VALID_VERDICTS = {"clean", "not-clean"}


# --------------------------------------------------------------------------- #
# Path resolution — the runtime data dir is parallel to ~/.claude/learning-loops
# (where one exists), never inside it. forge-track is a distinct signal class; it does
# not extend the candidate-queue substrate.
# --------------------------------------------------------------------------- #
def track_home() -> Path:
    return Path(os.environ.get("FORGE_TRACK_HOME", str(Path.home() / ".claude" / "forge-track")))


def registry_path() -> Path:
    return track_home() / "registry.jsonl"


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def default_ledger_path(capability_id: str) -> Path:
    # Default: OUTSIDE any git tree → one physical file, immune to per-branch forking.
    return track_home() / "ledgers" / f"{slugify(capability_id)}.jsonl"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_registry() -> list[dict[str, Any]]:
    p = registry_path()
    if not p.exists():
        return []
    out = []
    for line in p.read_text().splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def find_enrollment(capability_id: str) -> dict[str, Any] | None:
    # Last matching registry line wins — re-running `enroll` for the same capability simply
    # re-appends a superseding line (append-only; no in-place mutation, no --replace flag needed).
    match = None
    for row in read_registry():
        if row.get("capability_id") == capability_id and row.get("record") == "enrollment":
            match = row
    return match


def resolve_ledger(capability_id: str, explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    enr = find_enrollment(capability_id)
    if enr and enr.get("ledger"):
        return Path(enr["ledger"]).expanduser()
    return default_ledger_path(capability_id)


# --------------------------------------------------------------------------- #
# Atomic, single-writer append. flock serializes concurrent writers (parallel
# worktrees / lanes) so records never interleave or clobber. O_APPEND keeps the
# write at EOF. fcntl is POSIX-only (macOS/Linux — the harness target).
# --------------------------------------------------------------------------- #
def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n"
    import fcntl

    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        os.write(fd, line.encode("utf-8"))
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


# --------------------------------------------------------------------------- #
# Subcommand: enroll
# --------------------------------------------------------------------------- #
def cmd_enroll(a: argparse.Namespace) -> dict[str, Any]:
    mode = a.mode
    if mode not in VALID_MODES:
        return {"status": "error", "message": f"--mode must be one of {sorted(VALID_MODES)}"}

    # THE ELIGIBILITY TEST — it gates the TIER, not adoption.
    # active (Tier 2) REQUIRES a machine-owned close-out event + a single-writer ledger.
    # Without a declared close-out event there is nothing to force capture and nothing to
    # fire the counter, so the capability may only ride in learning (Tier 1) mode until it
    # earns a close-out boundary (or is left to ordinary observation).
    if mode == "active" and not a.close_out_event:
        return {
            "status": "error",
            "message": (
                "ELIGIBILITY: active (Tier 2) requires --close-out-event (a deterministic "
                "event whose process appends the run-record). No close-out event → enroll as "
                "--mode learning (Tier 1), or leave to ordinary observation."
            ),
        }

    ledger = resolve_ledger(a.capability, a.ledger)
    record = {
        "record": "enrollment",
        "schema_version": SCHEMA_VERSION,
        "capability_id": a.capability,
        "mode": mode,
        "close_out_event": a.close_out_event,
        "graduation_gate": a.graduation_gate
        or (f"clean_count >= {a.min_clean_runs} AND attestation AND no_new_refinement" if mode == "active" else None),
        "min_clean_runs": a.min_clean_runs,
        "ok_terminal_states": [s.strip() for s in a.ok_terminal_states.split(",") if s.strip()],
        "ledger": str(ledger),
        "source": a.source,
        "enrolled_at": now_iso(),
    }
    if a.dry_run:
        return {"status": "dry_run", "registry": str(registry_path()), "record": record}

    append_jsonl(registry_path(), record)
    # Touch the ledger so status/evaluate have a file to read even before the first run.
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.touch(exist_ok=True)
    return {"status": "enrolled", "registry": str(registry_path()), "ledger": str(ledger), "record": record}


# --------------------------------------------------------------------------- #
# Subcommand: append (the run-record — the forcing function)
# --------------------------------------------------------------------------- #
def cmd_append(a: argparse.Namespace) -> dict[str, Any]:
    enr = find_enrollment(a.capability)
    if enr is None and not a.allow_unenrolled:
        return {
            "status": "error",
            "message": (
                f"capability '{a.capability}' is not enrolled. Run `track_run.py enroll` first, "
                "or pass --allow-unenrolled for an ad-hoc capture."
            ),
        }
    ledger = resolve_ledger(a.capability, a.ledger)
    record = {
        "record": "run",
        "schema_version": SCHEMA_VERSION,
        "capability_id": a.capability,
        "run_id": a.run_id,
        "ts": now_iso(),  # stamped by the writer, never supplied by the model
        "close_out_event": a.close_out_event,
        "terminal_state": a.terminal_state,
        "residual": a.residual,
        "harness_refinement": a.harness_refinement,  # "none" == clean-eligible
        "branch": a.branch,
        "notes": a.notes,
        # Self-declared placeholder. This NEVER counts as attested — an independent
        # `attestation` record is required before evaluate_gate.py will call the run clean.
        "attestation": {"type": "pending", "ref": None},
    }
    if a.dry_run:
        return {"status": "dry_run", "ledger": str(ledger), "record": record}

    append_jsonl(ledger, record)
    return {"status": "appended", "ledger": str(ledger), "record": record}


# --------------------------------------------------------------------------- #
# Subcommand: attest (the independent bit — can override a run's self-report)
# --------------------------------------------------------------------------- #
def cmd_attest(a: argparse.Namespace) -> dict[str, Any]:
    if a.type not in VALID_ATTESTATION_TYPES:
        return {"status": "error", "message": f"--type must be one of {sorted(VALID_ATTESTATION_TYPES)}"}
    if a.verdict not in VALID_VERDICTS:
        return {"status": "error", "message": f"--verdict must be one of {sorted(VALID_VERDICTS)}"}
    ledger = resolve_ledger(a.capability, a.ledger)
    record = {
        "record": "attestation",
        "schema_version": SCHEMA_VERSION,
        "capability_id": a.capability,
        "run_id": a.run_id,
        "ts": now_iso(),
        "attestation": {"type": a.type, "ref": a.ref},
        "verdict": a.verdict,  # 'not-clean' negates a run that self-reported converged (broken, but reported as done)
        "by": a.by,
    }
    if a.dry_run:
        return {"status": "dry_run", "ledger": str(ledger), "record": record}

    append_jsonl(ledger, record)
    return {"status": "attested", "ledger": str(ledger), "record": record}


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="forge-track single-writer capture (enroll | append | attest)")
    sub = p.add_subparsers(dest="cmd", required=True)

    pe = sub.add_parser("enroll", help="Enroll a capability into learning (Tier 1) or active (Tier 2) mode")
    pe.add_argument("--capability", required=True, help="Stable capability id (kebab-case recommended)")
    pe.add_argument("--mode", required=True, help="learning | active")
    pe.add_argument("--close-out-event", default=None, help="Deterministic event that appends the run-record (required for active)")
    pe.add_argument("--graduation-gate", default=None, help="Human-readable gate string (machine gate = --min-clean-runs)")
    pe.add_argument("--min-clean-runs", type=int, default=2, help="Clean attested runs required to fire graduation (default 2)")
    pe.add_argument("--ok-terminal-states", default="converged", help="Comma-list of terminal_state values that are clean-eligible")
    pe.add_argument("--ledger", default=None, help="Override ledger path (default: ~/.claude/forge-track/ledgers/<cap>.jsonl, OUTSIDE git)")
    pe.add_argument("--source", default=None, help="Path to the capability being enrolled (for discovery)")
    pe.add_argument("--dry-run", action="store_true")

    pa = sub.add_parser("append", help="Append a run-record at a close-out event (the forcing function)")
    pa.add_argument("--capability", required=True)
    pa.add_argument("--run-id", required=True, help="Unique run id (e.g. a ticket or issue key)")
    pa.add_argument("--close-out-event", required=True)
    pa.add_argument("--terminal-state", required=True, help="e.g. converged | residual | failed | abstained")
    pa.add_argument("--harness-refinement", required=True, help="'none' (clean-eligible) or a description of the change this run forced")
    pa.add_argument("--residual", type=int, default=None, help="Optional residual finding count")
    pa.add_argument("--branch", default=None)
    pa.add_argument("--notes", default=None)
    pa.add_argument("--ledger", default=None)
    pa.add_argument("--allow-unenrolled", action="store_true", help="Permit an ad-hoc capture for a not-yet-enrolled capability")
    pa.add_argument("--dry-run", action="store_true")

    pt = sub.add_parser("attest", help="Append an independent attestation for a run (may negate a self-report)")
    pt.add_argument("--capability", required=True)
    pt.add_argument("--run-id", required=True)
    pt.add_argument("--type", required=True, help="eye-sign | independent-review | no-miss-report")
    pt.add_argument("--verdict", required=True, help="clean | not-clean")
    pt.add_argument("--by", default=None, help="Who/what attested")
    pt.add_argument("--ref", default=None, help="Evidence pointer (URL, path, note)")
    pt.add_argument("--ledger", default=None)
    pt.add_argument("--dry-run", action="store_true")
    return p


def main() -> None:
    args = build_parser().parse_args()
    handlers = {"enroll": cmd_enroll, "append": cmd_append, "attest": cmd_attest}
    try:
        result = handlers[args.cmd](args)
    except Exception as e:  # noqa: BLE001 — surface any failure as structured JSON
        print(json.dumps({"status": "error", "message": str(e)}), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result.get("status") in {"enrolled", "appended", "attested", "dry_run"} else 1)


if __name__ == "__main__":
    main()
