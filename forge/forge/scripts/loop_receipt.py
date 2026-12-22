#!/usr/bin/env python3
# release: core
"""
Purpose: Produce a READ-ONLY receipt for one launchd loop stage, so "the loop is registered and
         healthy" is the output of a command, not a sentence in a close-out (forge loop-design,
         loop-checklist §D; per-layer/review-loop.md step 1).
Input:   a launchd label, optionally a plist path, a heartbeat file and a max heartbeat age.
Output:  JSON: loaded / last exit / program exists / trigger / log freshness / heartbeat age,
         plus a verdict ("ok" | "fail") and the list of reasons for a fail.

Usage:
  python3 forge/scripts/loop_receipt.py --label com.example.nightly
  python3 forge/scripts/loop_receipt.py --label com.example.nightly \
      --heartbeat /path/to/state.json --max-age-hours 26 --pretty

Exit codes: 0 = verdict ok · 1 = verdict fail · 2 = usage error.

What it never does: load, unload, bootstrap, kickstart or edit anything. It reads the plist,
`launchctl list`, and file modification times. A Claude Code scheduled task is NOT covered:
its registry is only visible from a live session through `list_scheduled_tasks`.

Why the verdict needs more than "loaded": a job can be loaded with a last exit of 1 for days,
point at a script that was moved, or write a heartbeat nobody refreshed. Each of those is
a reason line here.
"""

from __future__ import annotations

import argparse
import json
import plistlib
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

TRIGGER_KEYS = ("StartCalendarInterval", "StartInterval", "WatchPaths", "QueueDirectories", "KeepAlive")
INTERPRETER_NAMES = {"bash", "sh", "zsh", "python", "python3", "node", "env"}


def parse_launchctl_list(text: str) -> dict[str, dict[str, Any]]:
    """Parse `launchctl list` (PID<TAB>Status<TAB>Label) into {label: {pid, last_exit}}."""
    rows: dict[str, dict[str, Any]] = {}
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) != 3 or parts[2] == "Label":
            continue
        pid_s, status_s, label = parts
        pid = int(pid_s) if pid_s.strip().isdigit() else None  # "-" = not running
        try:
            last_exit = int(status_s)
        except ValueError:
            last_exit = None
        rows[label.strip()] = {"pid": pid, "last_exit": last_exit}
    return rows


def program_paths(program_args: list[str]) -> list[str]:
    """The absolute paths launchd will execute: the interpreter and, if it is one, the script."""
    if not program_args:
        return []
    paths = [program_args[0]]
    if Path(program_args[0]).name in INTERPRETER_NAMES and len(program_args) > 1:
        candidate = program_args[1]
        if candidate.startswith("/") or candidate.startswith("~"):
            paths.append(candidate)
    return paths


def _age_hours(path: Path, now: float) -> float | None:
    try:
        return round((now - path.stat().st_mtime) / 3600.0, 2)
    except OSError:
        return None


def evaluate(label: str, plist_path: Path, launchctl_text: str, heartbeat: Path | None,
             max_age_hours: float, now: float) -> dict[str, Any]:
    """Pure evaluation (no subprocesses), so tests can drive every failure shape."""
    reasons: list[str] = []
    out: dict[str, Any] = {"label": label, "plist": str(plist_path)}

    plist: dict[str, Any] = {}
    if not plist_path.is_file():
        reasons.append(f"no plist at {plist_path}")
        out["plist_exists"] = False
    else:
        out["plist_exists"] = True
        try:
            with plist_path.open("rb") as fh:
                plist = plistlib.load(fh)
        except Exception as exc:  # malformed plist is a finding, not a crash
            reasons.append(f"plist does not parse: {exc}")
        if plist and plist.get("Label") != label:
            reasons.append(f"plist Label is {plist.get('Label')!r}, not {label!r}")

    out["trigger"] = {k: plist[k] for k in TRIGGER_KEYS if k in plist} or None
    if plist and not out["trigger"] and not plist.get("RunAtLoad"):
        reasons.append("plist declares no trigger (no calendar, interval, WatchPaths, KeepAlive or RunAtLoad)")

    progs = program_paths(list(plist.get("ProgramArguments", []))) if plist else []
    missing = [p for p in progs if not Path(p).expanduser().exists()]
    out["program_paths"] = progs
    if missing:
        reasons.append("program path(s) do not exist: " + ", ".join(missing))

    env_path = (plist.get("EnvironmentVariables") or {}).get("PATH") if plist else None
    out["path_in_plist"] = env_path  # info only: a runner may export PATH itself

    logs: dict[str, Any] = {}
    for key in ("StandardOutPath", "StandardErrorPath"):
        if plist and key in plist:
            p = Path(plist[key]).expanduser()
            logs[key] = {"path": str(p), "age_hours": _age_hours(p, now)}
    out["logs"] = logs or None
    if plist and not logs:
        reasons.append("no StandardOutPath/StandardErrorPath: the job is unauditable")

    rows = parse_launchctl_list(launchctl_text)
    row = rows.get(label)
    out["loaded"] = row is not None
    out["pid"] = row["pid"] if row else None
    out["last_exit"] = row["last_exit"] if row else None
    if row is None:
        reasons.append("not loaded (absent from `launchctl list`)")
    elif row["pid"] is None and row["last_exit"] not in (0, None):
        reasons.append(f"last exit status {row['last_exit']} (non-zero)")

    if heartbeat is not None:
        age = _age_hours(heartbeat, now)
        out["heartbeat"] = {"path": str(heartbeat), "age_hours": age, "max_age_hours": max_age_hours}
        if age is None:
            reasons.append(f"heartbeat missing at {heartbeat}")
        elif age > max_age_hours:
            reasons.append(f"heartbeat is {age}h old (max {max_age_hours}h)")

    out["reasons"] = reasons
    out["verdict"] = "fail" if reasons else "ok"
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--label", required=True, help="launchd label")
    ap.add_argument("--plist", help="plist path (default ~/Library/LaunchAgents/<label>.plist)")
    ap.add_argument("--heartbeat", help="heartbeat file the loop writes every run")
    ap.add_argument("--max-age-hours", type=float, default=26.0, help="max heartbeat age (default 26)")
    ap.add_argument("--pretty", action="store_true", help="indented JSON")
    ap.add_argument("--json", action="store_true", help="accepted for symmetry; output is always JSON")
    args = ap.parse_args(argv)

    plist_path = Path(args.plist).expanduser() if args.plist else \
        Path.home() / "Library" / "LaunchAgents" / f"{args.label}.plist"
    try:
        lc = subprocess.run(["launchctl", "list"], capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"label": args.label, "verdict": "fail",
                          "reasons": [f"could not run `launchctl list`: {exc}"]}))
        return 1
    hb = Path(args.heartbeat).expanduser() if args.heartbeat else None
    result = evaluate(args.label, plist_path, lc, hb, args.max_age_hours, time.time())
    print(json.dumps(result, indent=2 if args.pretty else None, default=str))
    return 0 if result["verdict"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
