#!/usr/bin/env python3
# release: core
"""
Purpose: The deterministic counter/threshold evaluator for forge-track. Reads a
         capability's append-only JSONL ledger and decides — WITHOUT any model
         re-read — whether the graduation gate is met. This is the F4 fix: a
         system-fired trigger, not "the agent happened to reflect" or "the operator asked".

         The load-bearing "clean" definition lives HERE and only here (single source
         of truth; emit_signal.py does not re-derive it). A run counts CLEAN iff:
           (1) a `run` record exists for it with terminal_state in the enrolled
               ok-set AND harness_refinement == "none"  (self-reported success), AND
           (2) the LATEST `attestation` record for that run_id has verdict == "clean"
               and an attestation.type in {eye-sign, independent-review, no-miss-report}
               (independent corroboration).
         A run with no attestation is PENDING (never clean). A run whose latest
         attestation verdict is "not-clean" is REJECTED — this is the case where
         the gate self-reported "converged" while the section was visibly broken and only
         an independent eye-sign caught it. Self-report can never graduate on its own.

         Deterministic detection only — never a model judging itself. No eval() of a gate
         string: the machine gate is the structured `min_clean_runs` integer; the
         "AND attestation AND no_new_refinement" clauses are STRUCTURALLY enforced by the
         clean definition above, not re-parsed from prose.

Input:   --capability <id> [--ledger <path>] [--announce] [--json]
Output:  Structured JSON verdict: gate_met, counts, per-run status, reasons.
         With --announce, also prints a loud human line to stderr when the gate is met.
Usage:
  python3 evaluate_gate.py --capability convergence --json
  python3 evaluate_gate.py --capability convergence --announce   # for a close-out event

Environment:
  FORGE_TRACK_HOME — override the runtime data dir (default: ~/.claude/forge-track)

Exit codes:
  0 — gate NOT met (or evaluated fine in --json mode)
  10 — gate MET (distinct code so a close-out script can branch on graduation)
  1 — error (unenrolled / unreadable ledger)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

VALID_ATTESTATION_TYPES = {"eye-sign", "independent-review", "no-miss-report"}
GATE_MET_EXIT = 10


def track_home() -> Path:
    return Path(os.environ.get("FORGE_TRACK_HOME", str(Path.home() / ".claude" / "forge-track")))


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def read_registry() -> list[dict[str, Any]]:
    p = track_home() / "registry.jsonl"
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
    match = None
    for row in read_registry():
        if row.get("capability_id") == capability_id and row.get("record") == "enrollment":
            match = row
    return match


def resolve_ledger(capability_id: str, explicit: str | None, enr: dict[str, Any] | None) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    if enr and enr.get("ledger"):
        return Path(enr["ledger"]).expanduser()
    return track_home() / "ledgers" / f"{slugify(capability_id)}.jsonl"


def read_ledger(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def evaluate(capability_id: str, ledger_path: str | None) -> dict[str, Any]:
    enr = find_enrollment(capability_id)
    ledger = resolve_ledger(capability_id, ledger_path, enr)

    ok_states = set((enr or {}).get("ok_terminal_states") or ["converged"])
    min_clean = int((enr or {}).get("min_clean_runs") or 2)
    mode = (enr or {}).get("mode")

    records = read_ledger(ledger)

    # Fold records per run_id keyed by APPEND ORDER (the enumerate index), never wall-clock ts.
    # This ledger is single-writer + append-only, so last-occurrence-in-read-order IS the most
    # recent write, independent of the system clock. Using the index (not ts) closes two gaps the
    # ts-compare had: (a) a backward clock step can't make a later not-clean override lose to an
    # earlier clean one (the not-clean-wins safety property), and (b) run supersession and attestation
    # freshness are now measured on the SAME axis, which lets us require an attestation to post-date
    # its run record (see att_current below).
    runs: dict[str, tuple[int, dict[str, Any]]] = {}
    attest_latest: dict[str, tuple[int, dict[str, Any]]] = {}
    graduations: list[dict[str, Any]] = []
    for i, r in enumerate(records):
        rec = r.get("record")
        if rec == "run":
            rid = r.get("run_id")
            if rid is not None:
                runs[rid] = (i, r)  # last run record for an id wins (a re-run supersedes)
        elif rec == "attestation":
            rid = r.get("run_id")
            if rid is not None:
                attest_latest[rid] = (i, r)  # last attestation in append order wins
        elif rec == "graduation":
            graduations.append(r)

    per_run = []
    clean_runs = []
    for rid, (run_idx, run) in runs.items():
        self_ok = (run.get("terminal_state") in ok_states) and (run.get("harness_refinement") == "none")
        att_entry = attest_latest.get(rid)
        att = att_entry[1] if att_entry else None
        # An attestation only counts if it was appended AFTER the latest run record for this id. A
        # silent re-run (a new run record with the same id) therefore invalidates a prior
        # attestation until the re-run is independently re-attested — this stops a stale "clean"
        # bit from carrying unattested new work, which would partially reopen the self-report path.
        att_current = bool(att_entry and att_entry[0] > run_idx)
        att_type = ((att or {}).get("attestation") or {}).get("type")  # None-safe: an attestation:null record must not crash the read
        attested_clean = bool(att_current and att.get("verdict") == "clean" and att_type in VALID_ATTESTATION_TYPES)
        if not self_ok:
            status = "not-eligible"  # residual, failed, or forced a harness refinement
        elif att is None or not att_current:
            status = "pending-attestation"  # never attested, OR the attestation predates a newer run record
        elif att.get("verdict") == "not-clean":
            status = "rejected"  # independent review negated the self-report
        elif attested_clean:
            status = "clean"
        else:
            status = "pending-attestation"
        if status == "clean":
            clean_runs.append(rid)
        per_run.append(
            {
                "run_id": rid,
                "terminal_state": run.get("terminal_state"),
                "harness_refinement": run.get("harness_refinement"),
                "attestation_type": att_type if att_current else None,
                "attestation_verdict": att.get("verdict") if (att and att_current) else None,
                "status": status,
            }
        )

    clean_count = len(clean_runs)
    already_graduated = len(graduations) > 0
    gate_met = (mode == "active") and (clean_count >= min_clean) and not already_graduated

    reasons = []
    if mode != "active":
        reasons.append(f"mode is '{mode}' (only active/Tier-2 capabilities can fire a graduation gate)")
    if already_graduated:
        reasons.append("already graduated (a graduation record exists in the ledger)")
    if clean_count < min_clean:
        pending = [p["run_id"] for p in per_run if p["status"] == "pending-attestation"]
        reasons.append(
            f"clean attested runs {clean_count}/{min_clean}"
            + (f"; awaiting attestation on {pending}" if pending else "")
        )
    if gate_met:
        reasons = [f"{clean_count} clean attested runs >= threshold {min_clean}; ready to graduate"]

    return {
        "status": "ok",
        "capability_id": capability_id,
        "enrolled": enr is not None,
        "mode": mode,
        "ledger": str(ledger),
        "gate_met": gate_met,
        "graduation_gate": (enr or {}).get("graduation_gate"),
        "min_clean_runs": min_clean,
        "clean_count": clean_count,
        "clean_runs": clean_runs,
        "run_count": len(runs),
        "already_graduated": already_graduated,
        "per_run": per_run,
        "reasons": reasons,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="forge-track deterministic graduation-gate evaluator (pure read)")
    ap.add_argument("--capability", required=True)
    ap.add_argument("--ledger", default=None, help="Override ledger path")
    ap.add_argument("--announce", action="store_true", help="Print a loud line to stderr when the gate is met (for close-out events)")
    args = ap.parse_args()

    try:
        verdict = evaluate(args.capability, args.ledger)
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "error", "message": str(e)}), file=sys.stderr)
        sys.exit(1)

    print(json.dumps(verdict, indent=2))

    if args.announce and verdict.get("gate_met"):
        cap = verdict["capability_id"]
        print(
            f"\n🎓 GRADUATION THRESHOLD MET for '{cap}' "
            f"({verdict['clean_count']}/{verdict['min_clean_runs']} clean attested runs).\n"
            f"   Fire the decision surface: /forge track check {cap}\n",
            file=sys.stderr,
        )

    sys.exit(GATE_MET_EXIT if verdict.get("gate_met") else 0)


if __name__ == "__main__":
    main()
