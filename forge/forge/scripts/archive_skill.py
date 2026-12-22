#!/usr/bin/env python3
# release: core
"""
Purpose: Lifecycle management for installed Claude Code skills. Archive
         skills you're not using without deleting source; reactivate when
         needed. Produces an append-only audit log at
         ~/.claude/skills/_archive/archive_log.jsonl.

Status:  DRAFT v0 (2026-04-23). Not wired into forge SKILL.md yet.
         Run manually until approved:
           python3 scripts/archive_skill.py <subcommand> [args]

Input:   Skill name as it appears in ~/.claude/skills/ (e.g., "ads-meta")
Output:  Filesystem changes (symlink removal or dir move) + JSONL log append

Design:  see references/archive-system-design-2026-04-23.md

Subcommands:
  archive       Deactivate one skill
  reactivate    Restore a previously archived skill
  list          Browse archive log (optionally filter by tag/status)
  status        Show history for one skill
  bulk-archive  Archive many skills from a newline-delimited file

Safety:
  - Plugin-namespaced skills (contain ':' in source) are rejected.
  - Orchestrator-dependent skills emit a warning; --force bypasses.
  - --dry-run shows intended actions without touching disk.
  - Append-only log; a reactivate event doesn't erase the archive event.

Exit codes:
  0 — success
  1 — error (skill not found, plugin skill, log I/O failure, etc.)
  2 — safety block (dependents found without --force; missing --reason)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

# --- Paths ---
HOME = Path.home()
SKILLS_DIR = HOME / ".claude" / "skills"
ARCHIVE_DIR = SKILLS_DIR / "_archive"
LOG_PATH = ARCHIVE_DIR / "archive_log.jsonl"

# Orchestrators to scan for dependents. Extendable; these are the ones we
# know route to sub-skills via their SKILL.md Quick Reference / routing blocks.
ORCHESTRATOR_CANDIDATES = [
    "ads",
    "ads-audit",
    "chief-of-staff",
    "legal",
    "legal-review",
    "seo",
    "seo-audit",
    "forge",
]

PLUGIN_MARKERS = (":",)  # plugin-namespaced skills contain a colon


# ---------- Logging ----------

def ensure_archive_dir() -> None:
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)


def iso_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_log() -> list[dict[str, Any]]:
    if not LOG_PATH.exists():
        return []
    events: list[dict[str, Any]] = []
    with LOG_PATH.open("r", encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError as err:
                print(
                    f"WARN: archive_log.jsonl line {lineno} is not valid JSON: {err}",
                    file=sys.stderr,
                )
    return events


def append_log(event: dict[str, Any]) -> None:
    ensure_archive_dir()
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def current_status(name: str) -> dict[str, Any] | None:
    """Return the most recent event for `name`, or None if never logged."""
    last = None
    for event in read_log():
        if event.get("name") == name:
            last = event
    return last


# ---------- Skill-type detection ----------

def classify_skill(name: str) -> tuple[str, Path, str | None]:
    """
    Returns (type, path_in_claude, symlink_target_or_none).

    type is one of: 'symlink', 'directory', 'missing', 'plugin'.
    Plugin is determined by naming convention (colon in the ref), but in the
    filesystem plugin skills usually don't live here at all — this is a guard.
    """
    path = SKILLS_DIR / name

    if any(marker in name for marker in PLUGIN_MARKERS):
        return "plugin", path, None

    if not path.exists() and not path.is_symlink():
        return "missing", path, None

    if path.is_symlink():
        target = os.readlink(path)
        return "symlink", path, target

    if path.is_dir():
        return "directory", path, None

    return "missing", path, None  # file or other; treat as missing


# ---------- Dependent detection ----------

def find_dependents(name: str) -> list[str]:
    """
    Grep candidate orchestrator SKILL.md files for the target name.
    Returns list of orchestrator names that reference the target.
    Cheap heuristic, not authoritative.
    """
    dependents: list[str] = []
    pattern = re.compile(rf"\b{re.escape(name)}\b")

    for orch in ORCHESTRATOR_CANDIDATES:
        if orch == name:
            continue
        orch_md = SKILLS_DIR / orch / "SKILL.md"
        if not orch_md.exists():
            continue
        try:
            content = orch_md.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if pattern.search(content):
            dependents.append(orch)
    return dependents


# ---------- Subcommands ----------

def cmd_archive(args: argparse.Namespace) -> int:
    name = args.name
    kind, path, target = classify_skill(name)

    if kind == "plugin":
        print(
            f"ERROR: '{name}' looks plugin-namespaced (contains ':').",
            "Archive via plugin management, not this tool.",
            file=sys.stderr,
        )
        return 2

    if kind == "missing":
        print(f"ERROR: '{name}' not found at {path}", file=sys.stderr)
        return 1

    current = current_status(name)
    if current and current.get("event") == "archive":
        print(
            f"ERROR: '{name}' is already archived (at {current['timestamp']}).",
            "Use 'reactivate' first if you want to re-archive.",
            file=sys.stderr,
        )
        return 1

    if not args.reason:
        print(
            f"ERROR: --reason is required (archive without reason is not permitted).",
            file=sys.stderr,
        )
        return 2

    dependents = find_dependents(name)
    dependents_warning = None
    if dependents:
        dependents_warning = (
            f"Orchestrator(s) {dependents} reference '{name}' in their SKILL.md. "
            "Archiving may leave routing dangling."
        )
        print(f"WARNING: {dependents_warning}", file=sys.stderr)
        if not args.force:
            print(
                "Use --force to archive anyway, or resolve the dependency first.",
                file=sys.stderr,
            )
            return 2

    event = {
        "event": "archive",
        "name": name,
        "timestamp": iso_now(),
        "type": kind,
        "original_path": str(path),
        "target": target,
        "reason": args.reason,
        "tags": list(args.tag or []),
        "dependents": dependents,
        "dependents_warning": dependents_warning,
    }

    if args.dry_run:
        print("[DRY RUN] would append event:")
        print(json.dumps(event, indent=2))
        print(f"[DRY RUN] would {'unlink' if kind == 'symlink' else 'move'} {path}")
        return 0

    # Mutate filesystem
    if kind == "symlink":
        path.unlink()
    elif kind == "directory":
        ensure_archive_dir()
        dest = ARCHIVE_DIR / name
        if dest.exists():
            print(
                f"ERROR: archive destination {dest} already exists. Manual cleanup needed.",
                file=sys.stderr,
            )
            return 1
        shutil.move(str(path), str(dest))

    append_log(event)
    print(f"Archived '{name}' (type={kind}). Event logged at {LOG_PATH}.")
    if args.update_registry:
        print("TODO: --update-registry is a planned flag; no-op in v0.")
    return 0


def cmd_reactivate(args: argparse.Namespace) -> int:
    name = args.name
    current = current_status(name)

    if current is None:
        print(f"ERROR: no archive history for '{name}'.", file=sys.stderr)
        return 1

    if current.get("event") != "archive":
        print(
            f"ERROR: '{name}' is not currently archived (last event: {current.get('event')} "
            f"at {current.get('timestamp')}).",
            file=sys.stderr,
        )
        return 1

    kind = current["type"]
    original_path = Path(current["original_path"])
    target = current.get("target")

    if args.dry_run:
        print(f"[DRY RUN] would reactivate '{name}' (type={kind})")
        if kind == "symlink":
            print(f"[DRY RUN]   symlink {original_path} -> {target}")
        else:
            print(f"[DRY RUN]   move {ARCHIVE_DIR / name} -> {original_path}")
        return 0

    if original_path.exists() or original_path.is_symlink():
        print(
            f"ERROR: {original_path} already exists. Manual resolution needed.",
            file=sys.stderr,
        )
        return 1

    if kind == "symlink":
        if not target:
            print(f"ERROR: archive record for '{name}' missing target.", file=sys.stderr)
            return 1
        os.symlink(target, original_path)
    elif kind == "directory":
        src = ARCHIVE_DIR / name
        if not src.exists():
            print(f"ERROR: {src} not found — cannot reactivate.", file=sys.stderr)
            return 1
        shutil.move(str(src), str(original_path))
    else:
        print(f"ERROR: unknown archive type '{kind}' in log.", file=sys.stderr)
        return 1

    append_log({
        "event": "reactivate",
        "name": name,
        "timestamp": iso_now(),
        "reason": args.reason or None,
    })
    print(f"Reactivated '{name}'.")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    events = read_log()
    # Fold to current status per skill
    by_name: dict[str, dict[str, Any]] = {}
    for ev in events:
        name = ev.get("name")
        if name:
            by_name[name] = ev

    rows: list[dict[str, Any]] = []
    for name, last in by_name.items():
        status = "archived" if last["event"] == "archive" else "active"
        tags = last.get("tags") or []
        if args.archived_only and status != "archived":
            continue
        if args.reactivated_only and status != "active":
            continue
        if args.tag and args.tag not in tags:
            continue
        rows.append({
            "name": name,
            "status": status,
            "timestamp": last["timestamp"],
            "tags": tags,
            "reason": last.get("reason") or "",
        })
    rows.sort(key=lambda r: (r["status"], r["name"]))

    if not rows:
        print("No archive events match filter.")
        return 0

    # Human table
    name_w = max(len(r["name"]) for r in rows) + 2
    status_w = max(len(r["status"]) for r in rows) + 2
    for r in rows:
        print(
            f"{r['name']:<{name_w}}{r['status']:<{status_w}}"
            f"{r['timestamp']:<22}{','.join(r['tags']):<30}{r['reason']}"
        )
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    events = [e for e in read_log() if e.get("name") == args.name]
    if not events:
        print(f"No archive history for '{args.name}'.")
        return 0
    for ev in events:
        print(json.dumps(ev, indent=2))
    return 0


def cmd_bulk_archive(args: argparse.Namespace) -> int:
    names_path = Path(args.from_file).expanduser()
    if not names_path.exists():
        print(f"ERROR: {names_path} not found.", file=sys.stderr)
        return 1

    names = [
        line.strip() for line in names_path.read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    # Dedupe preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for n in names:
        if n not in seen:
            seen.add(n)
            unique.append(n)

    if not unique:
        print(f"ERROR: no names found in {names_path}.", file=sys.stderr)
        return 1

    print(f"Bulk archive: {len(unique)} skills from {names_path}")
    failures: list[tuple[str, int]] = []
    for n in unique:
        print(f"\n-- {n} --")
        sub_args = argparse.Namespace(
            name=n,
            reason=args.reason,
            tag=args.tag or [],
            dry_run=args.dry_run,
            force=args.force,
            update_registry=args.update_registry,
        )
        rc = cmd_archive(sub_args)
        if rc != 0:
            failures.append((n, rc))
    print()
    if failures:
        print(f"FAILURES ({len(failures)}):")
        for name, rc in failures:
            print(f"  {name} (exit {rc})")
        return 1
    print(f"Bulk archive complete: {len(unique)} skills.")
    return 0


# ---------- Entry ----------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="archive_skill",
        description="Skill lifecycle management for Forge (archive/reactivate).",
    )
    sub = p.add_subparsers(dest="subcommand", required=True)

    pa = sub.add_parser("archive", help="Deactivate an installed skill")
    pa.add_argument("name")
    pa.add_argument("--reason", required=False, help="Required; why archive")
    pa.add_argument("--tag", action="append", help="Can repeat")
    pa.add_argument("--dry-run", action="store_true")
    pa.add_argument("--force", action="store_true",
                    help="Skip dependent-orchestrator warning")
    pa.add_argument("--update-registry", action="store_true",
                    help="Rewrite SKILLS_REGISTRY.md Archived section (planned, v0 no-op)")
    pa.set_defaults(func=cmd_archive)

    pr = sub.add_parser("reactivate", help="Restore an archived skill")
    pr.add_argument("name")
    pr.add_argument("--reason")
    pr.add_argument("--dry-run", action="store_true")
    pr.add_argument("--update-registry", action="store_true")
    pr.set_defaults(func=cmd_reactivate)

    pl = sub.add_parser("list", help="Browse archive log")
    pl.add_argument("--tag")
    pl.add_argument("--archived-only", action="store_true")
    pl.add_argument("--reactivated-only", action="store_true")
    pl.set_defaults(func=cmd_list)

    ps = sub.add_parser("status", help="Show history for one skill")
    ps.add_argument("name")
    ps.set_defaults(func=cmd_status)

    pb = sub.add_parser("bulk-archive", help="Archive many skills from a file")
    pb.add_argument("--from-file", required=True,
                    help="Newline-delimited skill names; # for comments")
    pb.add_argument("--reason", required=True)
    pb.add_argument("--tag", action="append")
    pb.add_argument("--dry-run", action="store_true")
    pb.add_argument("--force", action="store_true")
    pb.add_argument("--update-registry", action="store_true")
    pb.set_defaults(func=cmd_bulk_archive)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
