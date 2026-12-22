#!/usr/bin/env python3
# release: core
"""
Purpose: Record a graduation and feed the setup's ticket queue, where one exists, with a
         per-capability, lifecycle-bounded pointer. Called ONLY after
         evaluate_gate.py has confirmed gate_met (this script does NOT re-derive the clean
         definition — it takes the qualifying run ids as input, so the load-bearing logic
         stays single-sourced in evaluate_gate.py).

         Two effects, both POINTER-THIN (never a copy of the run history — that stays in the
         one ledger; the queue must not become one more storage silo):
           1. Append a `graduation` record to the capability's own ledger (closes the loop;
              a graduation record also makes evaluate_gate.py stop re-firing).
           2. Feed the queue by dropping a pointer into the EXISTING ticket queue via
              forge/scripts/aiops_emit.py (reuse, don't fork), AND appending a durable
              one-line pointer to a local outbox (~/.claude/forge-track/graduation-signals.jsonl)
              so the signal survives even if the queue script can't be located.

Input:   --capability <id> --run-ids <csv> [--what-changed <str>] [--ledger <path>] [--dry-run]
Output:  Structured JSON: {"status": ..., "graduation": {...}, "aiops": {...}}.
Usage:
  python3 emit_signal.py --capability convergence --run-ids TASK-12,TASK-19 \\
      --what-changed "converge graduates EXPERIMENTAL -> default"

Environment:
  FORGE_TRACK_HOME    — runtime data dir (default: ~/.claude/forge-track)
  FORGE_SCRIPTS_DIR   — override the location of forge/scripts (for aiops_emit.py discovery)
  FORGE_TRACK_PARENT_TICKET — optional id of a standing ticket that collects these signals;
                        added to the queue entry as a tag and named in its body. Without it,
                        a "parent_ticket=" line in forge/assets/local-setup.txt is used, if there

Exit codes:
  0 — recorded (or dry run); 1 — error
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def track_home() -> Path:
    return Path(os.environ.get("FORGE_TRACK_HOME", str(Path.home() / ".claude" / "forge-track")))


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_registry() -> list[dict[str, Any]]:
    p = track_home() / "registry.jsonl"
    if not p.exists():
        return []
    rows = []
    for line in p.read_text().splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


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


def locate_aiops_emit() -> Path | None:
    """Find forge/scripts/aiops_emit.py across staging + deployed layouts."""
    candidates: list[Path] = []
    env = os.environ.get("FORGE_SCRIPTS_DIR")
    if env:
        candidates.append(Path(env) / "aiops_emit.py")
    # Walk up from this script looking for a forge/scripts/aiops_emit.py sibling tree.
    here = Path(__file__).resolve()
    for parent in list(here.parents)[:8]:
        candidates.append(parent / "forge" / "scripts" / "aiops_emit.py")
    # Deployed symlink location.
    candidates.append(Path.home() / ".claude" / "skills" / "forge" / "scripts" / "aiops_emit.py")
    for c in candidates:
        if c.exists():
            return c
    return None


def parent_ticket() -> str:
    """The standing ticket that collects these signals: the environment first, then this setup's local file."""
    if "FORGE_TRACK_PARENT_TICKET" in os.environ:
        return os.environ["FORGE_TRACK_PARENT_TICKET"].strip()
    local = Path(__file__).resolve().parents[3] / "forge" / "assets" / "local-setup.txt"
    if local.is_file():
        for line in local.read_text().splitlines():
            if line.startswith("parent_ticket="):
                return line.split("=", 1)[1].strip()
    return ""


def queue_repo(emit: Path) -> list[str]:
    """Name the repo that owns the ticket queue as '<parent>/<repo>', when this Forge sits inside one."""
    for parent in emit.resolve().parents:
        if (parent / "projects" / "aiops-queue" / "queue").is_dir():
            return ["/".join(parent.parts[-2:])]
    return []


def feed_aiops(capability_id: str, run_ids: list[str], what_changed: str, ledger: Path, dry_run: bool) -> dict[str, Any]:
    """Drop a POINTER into the existing ticket queue for its standing loop to consolidate."""
    emit = locate_aiops_emit()
    parent = parent_ticket()
    body = (
        f"## forge-track graduation signal{f' (feeds {parent})' if parent else ''}\n\n"
        f"Capability `{capability_id}` crossed its graduation threshold.\n\n"
        f"- **Qualifying clean+attested runs:** {', '.join(run_ids)}\n"
        f"- **What changed:** {what_changed}\n"
        f"- **Run-record ledger (pointer, not a copy):** `{ledger}`\n\n"
        f"This is a thin tributary signal — the full run history stays in the ledger above. "
        f"{parent or 'Whatever consolidates this queue'} must not copy the substrate."
    )
    if emit is None:
        return {"emitted": False, "reason": "aiops_emit.py not found; outbox still written", "body": body}
    if dry_run:
        return {"emitted": False, "dry_run": True, "via": str(emit), "body": body}
    try:
        # NOTE — CONTRACT DEPENDENCY: this hardcodes aiops_emit.py's CLI flags
        # (--type/--title/--tags/--priority/--systems/--body). If that sibling's interface drifts,
        # the call fails its return-code check below and degrades to outbox-only (never silent data
        # loss — the durable graduation-signals.jsonl outbox is always written by main()). If you
        # change aiops_emit.py's flags, update this call.
        proc = subprocess.run(
            [
                sys.executable, str(emit),
                "--type", "goal",
                "--title", f"forge-track graduation: {capability_id}",
                "--tags", "harness-maturation,forge-track,graduation" + (f",{parent.lower()}" if parent else ""),
                "--priority", "p3",
                "--systems", ",".join(["~/.claude/forge-track", *queue_repo(emit)]),
                "--body", body,
            ],
            capture_output=True, text=True, timeout=30,
        )
        if proc.returncode == 0:
            try:
                out = json.loads(proc.stdout)
            except json.JSONDecodeError:
                out = {"raw": proc.stdout.strip()}
            return {"emitted": True, "via": str(emit), "aiops": out}
        return {"emitted": False, "reason": f"aiops_emit exit {proc.returncode}: {proc.stderr.strip()}"}
    except Exception as e:  # noqa: BLE001
        return {"emitted": False, "reason": f"aiops_emit call failed: {e}"}


def verify_gate(capability_id: str, ledger: str | None, run_ids: list[str]) -> dict[str, Any]:
    """Guard against a spurious/premature graduation. Re-invokes evaluate_gate.py — the SINGLE
    source of truth for 'clean' (never re-derived here) — and requires gate_met AND that every
    claimed run is actually in the evaluator's clean set. This closes the inversion where a bare
    `emit_signal --run-ids X` could write a graduation record that then suppresses the next
    legitimate fire (already_graduated). It also composes with the surface-then-confirm flow: at
    the confirmed graduation-commit the gate is genuinely met; a decline never calls this at all."""
    evaluator = Path(__file__).resolve().parent / "evaluate_gate.py"
    if not evaluator.exists():
        return {"ok": False, "reason": f"evaluate_gate.py not found next to this script ({evaluator})"}
    cmd = [sys.executable, str(evaluator), "--capability", capability_id]
    if ledger:
        cmd += ["--ledger", str(ledger)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "reason": f"could not run evaluate_gate.py: {e}"}
    try:
        verdict = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "reason": f"evaluate_gate.py produced no parseable verdict (exit {proc.returncode})"}
    if not verdict.get("gate_met"):
        return {"ok": False, "reason": f"gate not met — refusing to record graduation: {verdict.get('reasons')}"}
    clean = set(verdict.get("clean_runs") or [])
    unknown = [r for r in run_ids if r not in clean]
    if unknown:
        return {"ok": False, "reason": f"run-ids not in the evaluator's clean set {sorted(clean)}: {unknown}"}
    return {"ok": True, "verdict": verdict}


def main() -> None:
    ap = argparse.ArgumentParser(description="forge-track graduation recorder + ticket-queue pointer feed")
    ap.add_argument("--capability", required=True)
    ap.add_argument("--run-ids", required=True, help="Comma-separated qualifying clean+attested run ids")
    ap.add_argument("--what-changed", default="graduation threshold met", help="One-line summary for the signal")
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    run_ids = [r.strip() for r in args.run_ids.split(",") if r.strip()]
    if not run_ids:
        print(json.dumps({"status": "error", "message": "--run-ids must list at least one qualifying run"}), file=sys.stderr)
        sys.exit(1)

    enr = find_enrollment(args.capability)
    ledger = resolve_ledger(args.capability, args.ledger, enr)

    # GUARD: never write a graduation the deterministic gate hasn't actually cleared.
    gate = verify_gate(args.capability, args.ledger, run_ids)
    if not gate["ok"] and not args.dry_run:
        print(json.dumps({"status": "refused", "reason": gate["reason"], "ledger": str(ledger)}, indent=2), file=sys.stderr)
        sys.exit(1)

    aiops = feed_aiops(args.capability, run_ids, args.what_changed, ledger, args.dry_run)

    graduation = {
        "record": "graduation",
        "schema_version": "1.0",
        "capability_id": args.capability,
        "ts": now_iso(),
        "qualifying_runs": run_ids,
        "what_changed": args.what_changed,
        "aiops_ref": (aiops.get("aiops") or {}).get("id") if aiops.get("emitted") else None,
    }

    if args.dry_run:
        print(json.dumps({"status": "dry_run", "gate": gate, "graduation": graduation, "aiops": aiops, "ledger": str(ledger)}, indent=2))
        sys.exit(0)

    # 1) Close the loop in the capability's own ledger (also stops evaluate_gate re-firing).
    append_jsonl(ledger, graduation)
    # 2) Durable thin outbox — survives even if the queue script wasn't found.
    append_jsonl(track_home() / "graduation-signals.jsonl", {**graduation, "ledger": str(ledger)})

    print(json.dumps({"status": "recorded", "graduation": graduation, "aiops": aiops, "ledger": str(ledger)}, indent=2))
    sys.exit(0)


if __name__ == "__main__":
    main()
