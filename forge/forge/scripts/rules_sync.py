#!/usr/bin/env python3
# release: core
"""rules_sync.py: generate native rule copies from canonical conditional rules (load scopes).

The canonical rule file always lives in ~/.claude/rules-conditional/<rule>.md. Its frontmatter
declares how it loads:

    load_scope: router | shape | subtree-lazy | subtree-eager | always
    load_targets: [user] | [<subtree name from _subtrees.yaml>, ...]
    paths: ["<glob>", ...]          # shape and subtree-lazy only

This script writes a COPY of the rule into each native Claude Code rules folder the scope names
(~/.claude/rules/ for shape/always; <subtree root>/.claude/rules/ for subtree scopes). Copies are
never hand-edited: they carry `generated_from:` and `source_sha256:` in their frontmatter, and
`check` fails when they drift. Validation is fail-closed: a rule that breaks a rule of the
doctrine gets NO copy (its old copies are removed) and stays router-only.

Why copies, not symlinks or @imports (proof tests 2026-12-03, Claude Code 2.1.334 and 2.1.288):
  - a symlinked rule with `paths:` inside a subtree .claude/rules folder never loads;
  - a stub rule that @imports the canonical file loads without the imported body (imports from
    outside a project need a per-project approval);
  - user-level `paths:` globs match only files inside the chat's own folder, relative to it, so
    shape globs must start with `**/`; subtree globs are relative to the subtree root.

Only for a setup with a rule router (~/.claude/rules-conditional/ exists). Without one, write the rule
straight into ~/.claude/rules/my-claude/ and do not run this script.

Commands:
  sync    [--rule R] [--dry-run]   write / refresh / remove copies; exit 1 on any error
  check   [--rule R]               no writes; exit 1 on drift, orphans, hand-made files,
                                   validation errors, or unacknowledged tripwire alerts
  remove  --rule R                 delete a rule's copies (set load_scope: router to keep it off)
  status                           list scoped rules and their copy state
  report  [--days N] [--json]      read the InstructionsLoaded log: loads, cost, tripwire flags
  ack-tripwire                     mark current tripwire alerts as reviewed
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob as globmod
import hashlib
import json
import os
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("rules_sync.py needs PyYAML (pip install pyyaml)")

HOME = Path(os.environ.get("RULES_SYNC_HOME", str(Path.home())))
CANON = Path(os.environ.get("RULES_SYNC_CANON", str(HOME / ".claude" / "rules-conditional")))
USER_DIR = Path(os.environ.get("RULES_SYNC_USER_DIR", str(HOME / ".claude" / "rules")))
LOG_DIR = Path(os.environ.get("RULES_SYNC_LOG_DIR", str(HOME / ".claude" / "logs")))
REGISTRY = CANON / "_subtrees.yaml"
SCOPES = ("router", "shape", "subtree-lazy", "subtree-eager", "always")
DEFAULT_CAPS = {"auto_load_kb": 10, "eager_chain_kb": 12, "eager_single_kb": 3, "session_alert_ktok": 20}
DEFAULT_CATCHALL = ["**", "**/*", "*", "*.md", "**/*.md", "**/*.*", "**/AGENTS.md", "**/CLAUDE.md", "**/SKILL.md"]
FM_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)


# ---------------------------------------------------------------- helpers
def expand(p: str) -> Path:
    """~ expands to HOME (which tests can point at a temp folder via RULES_SYNC_HOME)."""
    return HOME / p[2:] if p.startswith("~/") else Path(p)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_fm(text: str):
    m = FM_RE.match(text)
    if not m:
        return None, text
    return m.group(1), text[m.end():]


def parse_fm(text: str) -> dict:
    fm, _ = split_fm(text)
    if fm is None:
        return {}
    try:
        data = yaml.safe_load(fm)
        return data if isinstance(data, dict) else {}
    except yaml.YAMLError:
        return {"__yaml_error__": True}


def load_registry() -> dict:
    if not REGISTRY.exists():
        return {"subtrees": {}, "caps": DEFAULT_CAPS, "catchall_globs": DEFAULT_CATCHALL, "unmanaged_eager": []}
    reg = yaml.safe_load(REGISTRY.read_text()) or {}
    reg.setdefault("subtrees", {})
    reg["caps"] = {**DEFAULT_CAPS, **(reg.get("caps") or {})}
    reg.setdefault("catchall_globs", DEFAULT_CATCHALL)
    reg.setdefault("unmanaged_eager", [])
    return reg


def subtree_root(reg: dict, name: str) -> Path | None:
    st = reg["subtrees"].get(name)
    return expand(st["root"]) if st and st.get("root") else None


def native_dirs(reg: dict) -> list[Path]:
    dirs = [USER_DIR]
    for name in reg["subtrees"]:
        r = subtree_root(reg, name)
        if r:
            dirs.append(r / ".claude" / "rules")
    return dirs


def canonical_rules(only: str | None = None) -> list[Path]:
    out = []
    for p in sorted(CANON.glob("*.md")):
        if p.name.startswith(("INDEX_", "_")):
            continue
        if only and p.name not in (only, f"{only}.md"):
            continue
        out.append(p)
    return out


def under(p: Path, root: Path) -> bool:
    try:
        p.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def has_paths(text: str) -> bool:
    fm = parse_fm(text)
    return bool(fm.get("paths"))


# ---------------------------------------------------------------- validation
def validate(rule: Path, text: str, reg: dict) -> tuple[list[str], list[Path]]:
    """Return (errors, target_dirs). A rule with errors gets no copies."""
    errs: list[str] = []
    fm, size = parse_fm(text), len(text.encode())
    if fm.get("__yaml_error__"):
        raw, _ = split_fm(text)
        if "load_scope:" not in (raw or ""):
            return [], []  # an old router rule with loose YAML is not this script's business
        return [f"{rule.name}: frontmatter is not valid YAML"], []
    scope = fm.get("load_scope", "router") or "router"
    if scope not in SCOPES:
        return [f"{rule.name}: load_scope '{scope}' is not one of {', '.join(SCOPES)}"], []
    if scope == "router":
        return [], []
    caps = reg["caps"]
    targets = fm.get("load_targets") or (["user"] if scope in ("shape", "always") else [])
    if isinstance(targets, str):
        targets = [targets]
    paths = fm.get("paths") or []
    if isinstance(paths, str):
        paths = [paths]
    dirs: list[Path] = []

    if scope in ("shape", "always"):
        if targets != ["user"]:
            errs.append(f"{rule.name}: {scope} rules target [user] only (got {targets})")
        dirs = [USER_DIR]
    else:
        if not targets:
            errs.append(f"{rule.name}: {scope} needs load_targets naming subtrees from _subtrees.yaml")
        for t in targets:
            root = subtree_root(reg, t)
            if t == "user" or root is None:
                errs.append(f"{rule.name}: load_target '{t}' is not a subtree in _subtrees.yaml")
            else:
                dirs.append(root / ".claude" / "rules")

    if scope in ("shape", "subtree-lazy"):
        if not paths:
            errs.append(f"{rule.name}: {scope} needs a non-empty paths: list (fail-closed: no copy without paths)")
        for g in paths:
            if not isinstance(g, str) or not g.strip():
                errs.append(f"{rule.name}: empty or non-string glob in paths:")
                continue
            if g.startswith(("/", "~")):
                errs.append(f"{rule.name}: glob '{g}' is absolute or ~-based; those never match (proof case 7)")
            if g in reg["catchall_globs"] and not fm.get("catchall_approved"):
                errs.append(f"{rule.name}: glob '{g}' is a catch-all; needs catchall_approved: <date>")
            if scope == "shape" and not g.startswith("**/"):
                errs.append(f"{rule.name}: shape glob '{g}' must start with **/ (user globs are relative to the chat folder)")
    else:  # subtree-eager / always
        if paths:
            errs.append(f"{rule.name}: {scope} must not have paths: (use subtree-lazy or shape instead)")

    if scope == "always" and not fm.get("always_approved"):
        errs.append(f"{rule.name}: always scope needs always_approved: <date> (the owner's dated yes)")
    if scope == "subtree-eager" and size > caps["eager_single_kb"] * 1024 and not fm.get("eager_approved"):
        errs.append(f"{rule.name}: eager rule is {size/1024:.1f} KB (> {caps['eager_single_kb']} KB); needs eager_approved: <date>")
    if size > caps["auto_load_kb"] * 1024 and not fm.get("size_approved"):
        errs.append(f"{rule.name}: {size/1024:.1f} KB is over the {caps['auto_load_kb']} KB auto-load cap; needs size_approved: <date>")
    return errs, (dirs if not errs else [])


def eager_chain(reg: dict, plan: dict[Path, list[Path]]) -> tuple[list[str], list[str]]:
    """Sum chat-start bytes along every ancestor chain of rule folders.

    A chat opened in folder X loads every eager rule folder at X or above it (proof cases 10-11),
    plus every `always` rule. Over the cap is an ERROR when the chain includes a managed eager copy
    (adding it would cause the overload) and a WARNING when only hand-made folders are over.
    """
    cap = reg["caps"]["eager_chain_kb"] * 1024
    managed: dict[Path, int] = {}
    always_bytes = 0
    for rule, dirs in plan.items():
        text = rule.read_text()
        scope = parse_fm(text).get("load_scope")
        if scope == "always" and dirs:
            always_bytes += len(text.encode())
        if scope == "subtree-eager":
            for d in dirs:
                managed[d.parent.parent] = managed.get(d.parent.parent, 0) + len(text.encode())
    unmanaged: dict[Path, int] = {}
    for u in reg.get("unmanaged_eager") or []:
        d = expand(u)
        if d.is_dir():
            n = sum(len(f.read_bytes()) for f in d.glob("*.md") if not has_paths(f.read_text(errors="replace")))
            if n:
                unmanaged[d.parent.parent] = n
    errs, warns = [], []
    for leaf in set(managed) | set(unmanaged):
        chain_m = sum(b for r, b in managed.items() if under(leaf, r))
        chain_u = sum(b for r, b in unmanaged.items() if under(leaf, r))
        total = always_bytes + chain_m + chain_u
        if total > cap:
            msg = f"a chat opened at {leaf} would load {total/1024:.1f} KB of rules at start (cap {cap//1024} KB)"
            (errs if chain_m or always_bytes else warns).append(msg)
    return errs, warns


# ---------------------------------------------------------------- copies
def render_copy(rule: Path, text: str) -> str:
    fm, body = split_fm(text)
    stamp = f"generated_from: {rule}\nsource_sha256: {sha256(text.encode())}\n"
    head = "# GENERATED by rules_sync.py. Do not edit; edit the canonical file and re-run sync.\n"
    return f"---\n{head}{stamp}{fm}\n---\n{body}"


def existing_copies(reg: dict) -> dict[Path, dict]:
    """All files in native dirs -> {generated_from, source_sha256} (None values = hand-made)."""
    out = {}
    for d in native_dirs(reg):
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.md")):
            fm = parse_fm(f.read_text(errors="replace"))
            out[f] = {"generated_from": fm.get("generated_from"), "source_sha256": fm.get("source_sha256")}
    return out


def build_plan(reg: dict, only: str | None):
    plan: dict[Path, list[Path]] = {}
    errors: list[str] = []
    for rule in canonical_rules(only):
        errs, dirs = validate(rule, rule.read_text(), reg)
        errors += errs
        plan[rule] = dirs
    full = plan if only is None else {r: validate(r, r.read_text(), reg)[1] for r in canonical_rules()}
    chain_errs, chain_warns = eager_chain(reg, full)
    errors += chain_errs
    return plan, errors, chain_warns


def sync(reg: dict, only: str | None, dry: bool) -> dict:
    plan, errors, warns = build_plan(reg, only)
    res = {"written": [], "unchanged": [], "removed": [], "errors": errors, "warnings": list(warns)}
    if errors and any(e.startswith("a chat opened at") for e in errors):
        # an over-cap eager chain blocks every eager copy in it: fail closed for eager rules
        for rule in list(plan):
            if parse_fm(rule.read_text()).get("load_scope") == "subtree-eager":
                plan[rule] = []
    wanted: set[Path] = set()
    for rule, dirs in plan.items():
        text = rule.read_text()
        copy = render_copy(rule, text)
        for d in dirs:
            dest = d / rule.name
            wanted.add(dest)
            if dest.is_symlink() or (dest.exists() and dest.read_text(errors="replace") != copy):
                if not dry:
                    if dest.is_symlink():
                        dest.unlink()
                    dest.write_text(copy)
                res["written"].append(str(dest))
            elif not dest.exists():
                if not dry:
                    d.mkdir(parents=True, exist_ok=True)
                    dest.write_text(copy)
                res["written"].append(str(dest))
            else:
                res["unchanged"].append(str(dest))
    scoped_names = {r.name for r in plan}
    for f, meta in existing_copies(reg).items():
        src = meta["generated_from"]
        if src is None:
            where = "error" if under(f, USER_DIR) else "warning"
            res["errors" if where == "error" else "warnings"].append(
                f"hand-made file in a native rules folder: {f} (native folders hold generated copies only)")
            continue
        if f in wanted:
            continue
        if only and Path(src).name not in scoped_names:
            continue  # single-rule sync leaves other rules' copies alone
        if not dry:
            f.unlink()
        res["removed"].append(str(f))
    return res


def check(reg: dict, only: str | None) -> dict:
    res = sync(reg, only, dry=True)
    problems = list(res["errors"])
    problems += [f"needs sync (missing or stale): {p}" for p in res["written"]]
    problems += [f"orphan copy (source gone or no longer targets this folder): {p}" for p in res["removed"]]
    for f, meta in existing_copies(reg).items():
        src = meta["generated_from"]
        if src and Path(src).exists() and meta["source_sha256"] != sha256(Path(src).read_bytes()):
            msg = f"stale copy (canonical changed since sync): {f}"
            if msg not in problems:
                problems.append(msg)
    alerts = unacked_tripwire()
    problems += [f"tripwire: {a}" for a in alerts]
    return {"ok": not problems, "problems": problems, "warnings": res["warnings"]}


def remove(reg: dict, rule_name: str) -> list[str]:
    name = rule_name if rule_name.endswith(".md") else f"{rule_name}.md"
    gone = []
    for f, meta in existing_copies(reg).items():
        if meta["generated_from"] and Path(meta["generated_from"]).name == name:
            f.unlink()
            gone.append(str(f))
    return gone


def status(reg: dict) -> list[dict]:
    rows = []
    copies = existing_copies(reg)
    for rule in canonical_rules():
        fm = parse_fm(rule.read_text())
        scope = fm.get("load_scope", "router") or "router"
        if scope == "router":
            continue
        mine = [str(f) for f, m in copies.items() if m["generated_from"] and Path(m["generated_from"]).name == rule.name]
        rows.append({"rule": rule.name, "scope": scope, "targets": fm.get("load_targets"),
                     "paths": fm.get("paths"), "kb": round(rule.stat().st_size / 1024, 1), "copies": mine})
    return rows


# ---------------------------------------------------------------- telemetry
def log_rows(days: int) -> list[dict]:
    rows = []
    cutoff = dt.date.today() - dt.timedelta(days=days - 1)
    for f in sorted(LOG_DIR.glob("instructions-loaded-*.jsonl")):
        try:
            day = dt.date.fromisoformat(f.stem.replace("instructions-loaded-", ""))
        except ValueError:
            continue
        if day < cutoff:
            continue
        for line in f.read_text(errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def tripwire_file() -> Path:
    return LOG_DIR / "rules-tripwire.jsonl"


def unacked_tripwire() -> list[str]:
    f = tripwire_file()
    if not f.exists():
        return []
    ack = LOG_DIR / "rules-tripwire.ack"
    since = ack.read_text().strip() if ack.exists() else ""
    out = []
    for line in f.read_text(errors="replace").splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("ts", "") > since:
            out.append(f"{d.get('ts')} {d.get('reason')}: {d.get('file_path')}")
    return out


def report(days: int) -> dict:
    rows = log_rows(days)
    caps = load_registry()["caps"]
    per_rule: dict[str, dict] = {}
    per_session: dict[str, int] = {}
    flags = []
    for r in rows:
        fp = r.get("file_path") or ""
        if "/.claude/rules/" not in fp:
            continue
        name = Path(fp).name
        reason = r.get("load_reason") or "?"
        try:
            size = Path(fp).stat().st_size
        except OSError:
            size = 0
        d = per_rule.setdefault(name, {"loads": 0, "bytes": 0, "reasons": {}})
        d["loads"] += 1
        d["bytes"] += size
        d["reasons"][reason] = d["reasons"].get(reason, 0) + 1
        sid = r.get("session_id") or "?"
        per_session[sid] = per_session.get(sid, 0) + size
        if reason == "session_start" and r.get("globs_in_file"):
            flags.append(f"path-scoped rule loaded at session start: {fp}")
    heavy = {s: b for s, b in per_session.items() if b / 4 / 1000 > caps["session_alert_ktok"]}
    for s, b in heavy.items():
        flags.append(f"session {s} auto-loaded {b/4/1000:.1f}K tokens of rules")
    table = sorted(({"rule": k, "loads": v["loads"], "ktok": round(v["bytes"] / 4 / 1000, 1), "reasons": v["reasons"]}
                    for k, v in per_rule.items()), key=lambda x: -x["ktok"])
    return {"days": days, "events": len(rows), "sessions": len(per_session), "rules": table,
            "flags": flags + unacked_tripwire()}


# ---------------------------------------------------------------- cli
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sync"); s.add_argument("--rule"); s.add_argument("--dry-run", action="store_true")
    c = sub.add_parser("check"); c.add_argument("--rule")
    r = sub.add_parser("remove"); r.add_argument("--rule", required=True)
    sub.add_parser("status")
    p = sub.add_parser("report"); p.add_argument("--days", type=int, default=7); p.add_argument("--json", action="store_true")
    sub.add_parser("ack-tripwire")
    a = ap.parse_args(argv)
    reg = load_registry()

    if a.cmd == "sync":
        res = sync(reg, a.rule, a.dry_run)
        print(json.dumps(res, indent=2))
        return 1 if res["errors"] else 0
    if a.cmd == "check":
        res = check(reg, a.rule)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if a.cmd == "remove":
        print(json.dumps({"removed": remove(reg, a.rule)}, indent=2))
        return 0
    if a.cmd == "status":
        print(json.dumps(status(reg), indent=2))
        return 0
    if a.cmd == "report":
        res = report(a.days)
        if a.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"last {res['days']} days: {res['events']} load events, {res['sessions']} sessions with rule loads")
            for row in res["rules"]:
                print(f"  {row['ktok']:>7.1f}K tok  {row['loads']:>5} loads  {row['rule']}  {row['reasons']}")
            for f in res["flags"]:
                print(f"  FLAG {f}")
        return 1 if res["flags"] else 0
    if a.cmd == "ack-tripwire":
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        (LOG_DIR / "rules-tripwire.ack").write_text(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        print("tripwire alerts acknowledged")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
