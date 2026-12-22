#!/usr/bin/env python3
# release: core
"""
meta_skill_gate.py: the meta-skill change gate.

Design decided 2026-12-08. The rule it enforces: a change that nothing loads or runs did not ship
(~/.claude/rules-conditional/wire-or-it-did-not-ship.md, where a rule router carries it).

Two layers:
  1. REACH CHECK (free, every commit touching a meta skill). Does anything on the
     normal path load or run each file the commit adds or changes? Warn-only until
     BLOCK_FROM, then the commit is blocked with the fix named.
  2. CROSS-LINEAGE REVIEW (Gemini via agy, AI Pro plan, no Claude usage), only on a
     capability commit (adds a file, or adds a step/heading to a SKILL.md). Started
     detached after the commit lands; never blocks. Findings surface at SessionStart
     (`status --line`) and in the Friday system-work slot until acknowledged.

Subcommands
  reach FILE...                      check files; exit 1 if any is unreached
  pre --command CMD --cwd DIR        commit-time gate (commit-test-gate.js check C)
  watch --repo R --old-head H --files F...   detached: wait for the commit, then review
  review --repo R --sha S            build packet + brief, run the review, ledger row
  status [--line]                    open reviews + shadow would-blocks
  ack SHA --note TEXT                disposition a review (and commit its files)
  retry-queued                       rerun reviews queued while every lane was down
  probes [--due] [--run]             Use-probe trailers 14+ days old (used / unused)

Exit codes: reach 0 ok / 1 unreached; pre 0 allow / 2 block; others 0 ok / 1 error.
Kill switch: CCD_REACH_CHECK=off (whole gate) | warn (never block).
             CCD_META_REVIEW=off (no background review).
Logs (append-only JSONL): ~/.claude/logs/reach-check.jsonl,
                          ~/.claude/logs/meta-skill-reviews.jsonl,
                          ~/.claude/logs/use-probes.jsonl
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shlex
import subprocess
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

HOME = Path.home()
CLAUDE = Path(os.environ.get("MSG_CLAUDE_HOME", HOME / ".claude"))
SKILLS = Path(os.environ.get("MSG_SKILLS_DIR", CLAUDE / "skills"))
LOGS = Path(os.environ.get("MSG_LOG_DIR", CLAUDE / "logs"))
LAUNCH_DIR = Path(os.environ.get("MSG_LAUNCH_DIR", HOME / "Library" / "LaunchAgents"))
REACH_LOG = LOGS / "reach-check.jsonl"
REVIEW_LOG = LOGS / "meta-skill-reviews.jsonl"
PROBE_LOG = LOGS / "use-probes.jsonl"
BLOCK_FROM = os.environ.get("MSG_BLOCK_FROM", "2026-12-15")  # shadow week 12-08..12-14
# The Forge source folder is wherever the installed forge skill links to; the repo that holds it is two up.
FORGE_SRC = (SKILLS / "forge").resolve().parent
AIOPS_REPO = Path(os.environ.get("MSG_SOURCE_REPO", FORGE_SRC.parent.parent))
REVIEW_OUT_ROOT = Path(os.environ.get(
    "MSG_REVIEW_OUT_ROOT", FORGE_SRC / "_workspace" / "meta-skill-reviews"))
LAUNCHER = SKILLS / "outside-agents" / "scripts" / "review-launcher.sh"
SCRIPT = Path(__file__).resolve()

# Meta skills. Add a name here to bring a skill under the gate.
META = [
    "forge", "forge-plan", "forge-build", "forge-review", "forge-triage", "forge-eval",
    "forge-evolve", "forge-benchmark", "forge-publish", "forge-track", "forge-convert",
    "forge-intake", "forge-upstream-eval",
    "work-order", "planning", "outside-agents", "asking-and-deciding", "handoff",
]
# A setup can name more of its own, one "meta_skill=<name>" per line. The file is local and never ships.
LOCAL_SETUP = SCRIPT.parents[1] / "assets" / "local-setup.txt"
if LOCAL_SETUP.is_file():
    META += [l.split("=", 1)[1].strip() for l in LOCAL_SETUP.read_text().splitlines() if l.startswith("meta_skill=")]

CHECK_SUFFIX = {".md", ".py", ".sh", ".js", ".mjs", ".json", ".yaml", ".yml", ".html", ".txt", ".plist"}
SKIP_PATH = re.compile(
    r"(/tests?/|/test_[^/]*$|_test\.py$|\.test\.|/fixtures/|/archive/|/_archive/|/staging/|/evals?/|"
    r"__pycache__|/node_modules/|/\.pytest_cache/|/\.git/|/_workspace/)")
RECORD_NAME = re.compile(
    r"^(changelog|readme|friction-log.*|__init__)\.(md|py)$|"
    r"^(DESIGN|RED_TEAM|ROUTING_VERIFICATION|REPORT|REVIEW|HANDOFF|PLAN|AUDIT)_.*\d{4}-\d{2}-\d{2}", re.I)
INDEX_HEADING = re.compile(
    r"^#{1,6}\s*(reference files|references|see also|related|changelog|version history|"
    r"file map|files|layout|directory|structure)\b", re.I)
VERB = re.compile(
    r"(\b(read|reads|load|loads|run|runs|open|opens|invoke|follow|apply|call|calls|execute|"
    r"consult|spawn|spawns|dispatch|dispatches|render|renders|start|starts)\b|"
    r"^\s*(from|import)\s|\bpython3?\s|\bbash\s|\bnode\s|subprocess|\bsource\s)", re.I)
SPAWN = re.compile(r"(subagent_type|\bspawn|\bdispatch|Agent tool|Task tool|\bstarts?\b|sub-agent|subagent)", re.I)
PATH_TOKEN = re.compile(r"[\w./<>{}*$~@-]*[\w>}*]\.(?:md|py|sh|js|mjs|json|ya?ml|html|txt|plist)\b")
IMPORT_STEM = re.compile(r"^\s*(?:from|import)\s+([A-Za-z_]\w{3,})")
TEMPLATE_CHARS = re.compile(r"<[^>]+>|\{[^}]+\}|\*|\$[A-Za-z_]+")
LIT_DIR = re.compile(r"(^|/)[\w.-]+/[^/]*(?:<|\{|\*|\$)")
ON_DEMAND = re.compile(r"reach:\s*on-demand\s*[—:-]+\s*(\S.{9,})", re.I)
CODE_SUFFIX = {".py", ".sh", ".js", ".mjs", ".json", ".yaml", ".yml", ".plist"}


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append(log: Path, row: dict) -> None:
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_rows(log: Path) -> list[dict]:
    if not log.exists():
        return []
    out = []
    for line in log.read_text(errors="replace").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


# ───────────────────────── graph ─────────────────────────

class Graph:
    """Who-loads-what over the meta skills plus their outside entry points."""

    def __init__(self) -> None:
        self.owner: dict[Path, str] = {}       # meta file -> skill name
        self.root_of: dict[str, list[Path]] = {}
        self._scan_meta()
        self.agents = {p.stem: p.resolve() for p in (CLAUDE / "agents").glob("*.md")}
        self._agent_paths = set(self.agents.values())
        self.by_name: dict[str, set[Path]] = defaultdict(set)
        self.by_stem: dict[str, set[Path]] = defaultdict(set)
        self.tails: list[tuple[Path, str]] = []
        for f, s in self.owner.items():
            self.by_name[f.name].add(f)
            if f.suffix == ".py":
                self.by_stem[f.stem].add(f)
            self.tails.append((f, self._tail(f, s)))
        self.strong: dict[Path, set[Path]] = defaultdict(set)   # target -> sources
        self.weak: dict[Path, set[Path]] = defaultdict(set)
        self.entries: set[Path] = set()
        self._build()
        self.reached = self._walk()

    @staticmethod
    def fam(skill: str) -> str:
        return "forge" if skill.startswith("forge") else skill

    def _scan_meta(self) -> None:
        for s in META:
            d = SKILLS / s
            if not d.exists():
                continue
            roots: list[Path] = []
            base = d.resolve()
            roots.append(base)
            for child in d.iterdir():           # symlinked children resolve elsewhere
                if child.is_symlink():
                    roots.append(child.resolve())
            self.root_of[s] = roots
            for r in roots:
                files = [r] if r.is_file() else r.rglob("*")
                for p in files:
                    if p.is_file() and p.suffix in CHECK_SUFFIX and not SKIP_PATH.search(str(p)):
                        self.owner.setdefault(p.resolve(), s)

    def _tail(self, f: Path, s: str) -> str:
        for r in self.root_of.get(s, []):
            if r.is_dir():
                try:
                    rel = f.relative_to(r)
                except ValueError:
                    continue
                prefix = s if r == (SKILLS / s).resolve() else f"{s}/{r.name}"
                return f"{prefix}/{rel}"
        return f"{s}/{f.name}"

    def _allowed(self, src: Path, tgt: Path, token: str) -> bool:
        so, to = self.owner.get(src), self.owner[tgt]
        if so is not None and self.fam(so) == self.fam(to):
            return True
        if f"{self.fam(to)}/" in token or f"{to}/" in token:
            return True
        # A bare basename counts only from an OUTSIDE entry (rule, hook, launchd plist, AGENTS.md)
        # and only when no other meta file shares the name. A file of another meta skill must
        # name the skill's folder: another skill's same-named file is not this one.
        if so is None and src not in self._agent_paths:
            return len(self.by_name.get(tgt.name, ())) == 1 and len(tgt.name) > 10
        return False

    def _targets(self, token: str) -> list[Path]:
        last = token.rsplit("/", 1)[-1]
        if TEMPLATE_CHARS.search(token) and not TEMPLATE_CHARS.search(last):
            return list(self.by_name.get(last, ()))    # "$DIR/x.py": only the folder is templated
        if TEMPLATE_CHARS.search(token):
            if not LIT_DIR.search(token):
                return []
            rx = re.escape(token.lstrip("~/."))
            rx = re.sub(r"(?:<[^>]+>|\\\{[^}]+\\\}|\\\*|\\\$[A-Za-z_]+)", "[^/]+", rx)
            pat = re.compile(r"(^|/)" + rx + r"$")
            return [f for f, t in self.tails if pat.search(t)]
        return list(self.by_name.get(token.rsplit("/", 1)[-1], ()))

    def _sources(self) -> list[Path]:
        srcs = list(self.owner) + list(self.agents.values())
        for pat in ("rules-conditional/*.md", "rules/*.md", "hooks/*.js", "hooks/lib/*.js", "AGENTS.md"):
            srcs += [p.resolve() for p in CLAUDE.glob(pat)]
        srcs += [p.resolve() for p in LAUNCH_DIR.glob("*.plist")]
        return srcs

    def _build(self) -> None:
        outside_entries = set()
        for src in self._sources():
            name = src.name
            if RECORD_NAME.match(name):
                continue
            if src in self.owner and name == "SKILL.md":
                self.entries.add(src)
            elif src not in self.owner and src not in set(self.agents.values()):
                outside_entries.add(src)
            try:
                lines = src.read_text(errors="replace").splitlines()
            except OSError:
                continue
            is_code = src.suffix in CODE_SUFFIX
            is_data = src.suffix in (".json", ".yaml", ".yml")
            index_section = False
            for line in lines:
                if not is_code and line.startswith("#"):
                    index_section = bool(INDEX_HEADING.match(line))
                strong_line = is_code or (not index_section and bool(VERB.search(line)))
                bucket = self.strong if strong_line else self.weak
                for m in PATH_TOKEN.finditer(line):
                    tok = m.group(0)
                    for tgt in self._targets(tok):
                        if tgt != src and self._allowed(src, tgt, tok):
                            same = self.owner.get(src) and self.fam(self.owner[src]) == self.fam(self.owner[tgt])
                            # data files (schemas, configs) load nothing outside their own skill
                            (self.weak if is_data and not same else bucket)[tgt].add(src)
                if is_code:
                    im = IMPORT_STEM.match(line)
                    if im:
                        for tgt in self.by_stem.get(im.group(1), ()):
                            if tgt != src and self.owner.get(src) and self.fam(self.owner[src]) == self.fam(self.owner[tgt]):
                                self.strong[tgt].add(src)
                if strong_line and SPAWN.search(line):
                    for aname, ap in self.agents.items():
                        if re.search(rf"(?<![\w-]){re.escape(aname)}(?![\w-])", line):
                            self.strong[ap].add(src)
        self.entries |= outside_entries

    def _walk(self) -> set[Path]:
        fwd: dict[Path, set[Path]] = defaultdict(set)
        for tgt, srcs in self.strong.items():
            for s in srcs:
                fwd[s].add(tgt)
        seen = set(self.entries)
        q = deque(self.entries)
        while q:
            cur = q.popleft()
            for nxt in fwd[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        return seen

    def verdict(self, f: Path) -> dict:
        f = f.resolve()
        row = {"file": str(f), "skill": self.owner.get(f)}
        if f.name == "SKILL.md":
            return {**row, "verdict": "entry"}
        if f not in self.owner:
            return {**row, "verdict": "out_of_scope"}
        if RECORD_NAME.match(f.name):
            return {**row, "verdict": "exempt_record"}
        try:
            head = "\n".join(f.read_text(errors="replace").splitlines()[:40])
        except OSError:
            head = ""
        od = ON_DEMAND.search(head)
        if od:
            return {**row, "verdict": "on_demand", "reason": od.group(1).strip()[:200]}
        if f in self.reached:
            src = sorted(s for s in self.strong.get(f, ()) if s in self.reached)
            return {**row, "verdict": "reached", "via": [str(s) for s in src[:3]]}
        return {**row, "verdict": "unreached",
                "weak_mentions": [str(s) for s in sorted(self.weak.get(f, ()))[:3]]}


def in_meta(path: Path) -> bool:
    rp = path.resolve()
    for s in META:
        d = SKILLS / s
        if not d.exists():
            continue
        roots = [d.resolve()] + [c.resolve() for c in d.iterdir() if c.is_symlink()]
        for r in roots:
            if rp == r or (r.is_dir() and r in rp.parents):
                return True
    return False


def checkable(path: Path) -> bool:
    return path.suffix in CHECK_SUFFIX and not SKIP_PATH.search(str(path.resolve())) and in_meta(path)


# ───────────────────────── git helpers ─────────────────────────

def git(repo: Path, *args: str, check: bool = False) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    return r.stdout


_OPT_WITH_VALUE = {"-m", "--message", "-F", "--file", "-C", "--reuse-message", "-c", "--reedit-message",
                   "--author", "--date", "--fixup", "--squash", "-t", "--template", "--cleanup",
                   "--trailer", "--pathspec-from-file"}


def parse_commit(command: str, cwd: Path) -> tuple[Path, list[str], bool] | None:
    """Return (repo, pathspecs, all_flag) for the first `git ... commit` in command."""
    m = re.search(r"(?:^|[;&|(]\s*|\s)git\s+((?:-C\s+(?:\"[^\"]+\"|'[^']+'|\S+)\s+)?)commit\b(.*)", command, re.S)
    if not m:
        return None
    repo = cwd
    cd = re.match(r"\s*cd\s+(\"[^\"]+\"|'[^']+'|\S+)\s*(?:&&|;)", command)
    if cd:
        repo = Path(os.path.expanduser(cd.group(1).strip("\"'")))
        if not repo.is_absolute():
            repo = cwd / repo
    if m.group(1):
        c = re.match(r"-C\s+(\"[^\"]+\"|'[^']+'|\S+)", m.group(1).strip())
        if c:
            p = Path(os.path.expanduser(c.group(1).strip("\"'")))
            repo = p if p.is_absolute() else repo / p
    rest = re.split(r"\s(?:&&|\|\||;)\s|\n", m.group(2), maxsplit=1)[0]
    specs: list[str] = []
    all_flag = False
    try:
        toks = shlex.split(rest)
    except ValueError:
        toks = []
    skip = False
    after_dd = False
    for t in toks:
        if skip:
            skip = False
            continue
        if after_dd:
            specs.append(t)
            continue
        if t == "--":
            after_dd = True
        elif t in _OPT_WITH_VALUE:
            skip = True
        elif t == "--all":
            all_flag = True
        elif re.match(r"^-[a-zA-Z]+$", t):          # short cluster such as -a, -am, -qm
            all_flag = all_flag or "a" in t[1:]
            skip = t[-1] in "mFCct"                 # last letter takes the next token as value
        elif t.startswith("-"):
            continue
        elif t.startswith("$(") or t.startswith("`"):
            continue
        else:
            specs.append(t)
    return repo, specs, all_flag


def staged_changes(repo: Path, specs: list[str], all_flag: bool) -> list[tuple[str, Path]]:
    top = Path(git(repo, "rev-parse", "--show-toplevel").strip() or repo)
    out: list[tuple[str, Path]] = []
    if specs:
        txt = git(repo, "diff", "HEAD", "--name-status", "--diff-filter=AMR", "--", *specs)
    else:
        txt = git(repo, "diff", "--cached", "--name-status", "--diff-filter=AMR")
        if all_flag:
            txt += git(repo, "diff", "--name-status", "--diff-filter=AMR")
    seen = set()
    for line in txt.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status, name = parts[0][0], parts[-1]
        if name in seen:
            continue
        seen.add(name)
        out.append(("A" if status in "AR" else "M", top / name))
    return out


def skill_md_adds_step(repo: Path, specs: list[str], files: list[Path]) -> bool:
    for f in files:
        if f.name != "SKILL.md":
            continue
        args = ["diff", "-U0", "HEAD", "--", str(f)] if specs else ["diff", "--cached", "-U0", "--", str(f)]
        diff = git(repo, *args)
        if re.search(r"^\+(#{2,4}\s|\*\*Step\s|\d+\.\s+\*\*)", diff, re.M):
            return True
    return False


# ───────────────────────── subcommands ─────────────────────────

def cmd_reach(files: list[str], as_json: bool) -> int:
    g = Graph()
    rows = [g.verdict(Path(f)) for f in files]
    if as_json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            extra = r.get("via") or r.get("weak_mentions") or r.get("reason") or ""
            print(f"{r['verdict']:12} {r['file']}  {extra}")
    return 1 if any(r["verdict"] == "unreached" for r in rows) else 0


def blocking_now() -> bool:
    if os.environ.get("CCD_REACH_CHECK", "").lower() == "warn":
        return False
    return dt.date.today().isoformat() >= BLOCK_FROM


def cmd_pre(command: str, cwd: str) -> int:
    if os.environ.get("CCD_REACH_CHECK", "").lower() == "off":
        return 0
    try:
        parsed = parse_commit(command, Path(cwd))
        if not parsed:
            return 0
        repo, specs, all_flag = parsed
        if not (repo / ".git").exists() and not git(repo, "rev-parse", "--git-dir").strip():
            return 0
        changes = [(st, p) for st, p in staged_changes(repo, specs, all_flag) if checkable(p)]
        if not changes:
            return 0
        g = Graph()
        verdicts = [{**g.verdict(p), "status": st} for st, p in changes]
        failed = [v for v in verdicts if v["verdict"] == "unreached"]
        added = [p for st, p in changes if st == "A" and not RECORD_NAME.match(p.name)]
        capability = bool(added) or skill_md_adds_step(repo, specs, [p for _, p in changes])
        block = bool(failed) and blocking_now()
        head = git(repo, "rev-parse", "HEAD").strip()
        append(REACH_LOG, {
            "ts": now_iso(), "repo": str(repo), "head_before": head, "mode": "block" if blocking_now() else "shadow",
            "files": [{"file": v["file"], "status": v["status"], "verdict": v["verdict"]} for v in verdicts],
            "failed": len(failed), "blocked": block, "capability": capability,
            "use_probe": "Use-probe:" in command,
        })
        if capability and os.environ.get("CCD_META_REVIEW", "").lower() != "off" and not block:
            subprocess.Popen(
                [sys.executable, str(SCRIPT), "watch", "--repo", str(repo), "--old-head", head,
                 "--files", *[str(p) for _, p in changes]],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True, close_fds=True)
        if failed:
            lines = [f"  - {v['file']}" + (f"  (only weak mentions: {', '.join(Path(w).name for w in v['weak_mentions'])})" if v.get("weak_mentions") else "") for v in failed]
            msg = (
                ("[REACH-CHECK BLOCKED]" if block else f"[REACH-CHECK shadow until {BLOCK_FROM}]")
                + " Nothing on the normal path loads or runs:\n" + "\n".join(lines) + "\n"
                "Fix one of two ways, then commit again:\n"
                "  1. Wire it: add a line to the step that needs it (\"read `<path>` when ...\" / \"run `<path>` ...\").\n"
                "     A 'Reference Files' list, a see-also or a README bullet does not count.\n"
                "  2. If it is run by hand on purpose, say so in its first 40 lines:\n"
                "     `reach: on-demand — <who runs it and when>` (frontmatter for .md, a comment for scripts).\n"
                "Rule: ~/.claude/rules-conditional/wire-or-it-did-not-ship.md. Check: "
                f"python3 {SCRIPT} reach <file>. Bypass for one commit: CCD_REACH_CHECK=warn.")
            print(msg, file=sys.stderr)
            return 2 if block else 0
        if capability and "Use-probe:" not in command:
            print("[REACH-CHECK] New capability in a meta skill: add a `Use-probe: grep ...` trailer to the "
                  "commit message so the Friday slot can check in 14 days whether it got used.", file=sys.stderr)
        return 0
    except Exception as exc:  # never break a commit on a gate bug
        append(REACH_LOG, {"ts": now_iso(), "error": f"{type(exc).__name__}: {exc}", "command": command[:300]})
        return 0


def cmd_watch(repo: str, old_head: str, files: list[str], timeout: int = 240) -> int:
    r = Path(repo)
    deadline = time.time() + timeout
    while time.time() < deadline:
        head = git(r, "rev-parse", "HEAD").strip()
        if head and head != old_head:
            time.sleep(2)
            shas = git(r, "log", "--format=%H", f"{old_head}..HEAD", "--", *files).split()
            for sha in reversed(shas):
                cmd_review(repo, sha)
            return 0
        time.sleep(3)
    return 0


def _skill_of(paths: list[Path]) -> str:
    g_owner = None
    for p in paths:
        rp = p.resolve()
        for s in META:
            d = SKILLS / s
            if not d.exists():
                continue
            roots = [d.resolve()] + [c.resolve() for c in d.iterdir() if c.is_symlink()]
            if any(rp == x or (x.is_dir() and x in rp.parents) for x in roots):
                g_owner = g_owner or s
    return g_owner or "meta"


def build_packet(repo: Path, sha: str, out_dir: Path) -> tuple[Path, str, list[str]]:
    top = Path(git(repo, "rev-parse", "--show-toplevel").strip())
    names = git(repo, "show", "--format=", "--name-status", sha).splitlines()
    changed = [(ln.split("\t")[0][0], top / ln.split("\t")[-1]) for ln in names if "\t" in ln]
    meta_changed = [(st, p) for st, p in changed if p.exists() and checkable(p) or p.name == "SKILL.md" and in_meta(p)]
    skill = _skill_of([p for _, p in meta_changed])
    g = Graph()
    verdicts = [g.verdict(p) for _, p in meta_changed]
    parts = [f"# PACKET_{skill}-{sha[:8]}.md", "",
             f"Commit {sha} in {top}", "", "## Commit message", "", git(repo, "log", "-1", "--format=%B", sha).strip(), "",
             "## Reach check (deterministic: does anything on the normal path load each file?)", ""]
    for v in verdicts:
        parts.append(f"- {v['verdict']}: {v['file']}" + (f" via {', '.join(Path(x).name for x in v.get('via', []))}" if v.get("via") else ""))
    parts += ["", "## Where each changed file is named (the candidate loaders)", ""]
    for _, p in meta_changed:
        if p.name == "SKILL.md":
            continue
        # strong loaders first (all of them, up to 15), then weak mentions; a cut list once hid the
        # one real loader from the reviewer (forge-plan Step 4a, live run on e4e63050, 2026-12-08)
        strong_src = sorted(g.strong.get(p.resolve(), set()), key=lambda x: (x.name != "SKILL.md", str(x)))
        weak_src = sorted(g.weak.get(p.resolve(), set()) - set(strong_src))
        srcs = (strong_src + weak_src)[:15]
        parts.append(f"### {p.name}")
        for s in srcs:
            try:
                for i, line in enumerate(s.read_text(errors="replace").splitlines(), 1):
                    if p.name in line:
                        parts.append(f"- {s}:{i}: {line.strip()[:300]}")
                        break
            except OSError:
                pass
        if not srcs:
            parts.append("- (no file names it)")
    diff = git(repo, "show", "--stat", "--patch", sha)
    parts += ["", "## Diff", "", "```diff", diff[:120_000] + ("\n[... diff truncated at 120 KB]" if len(diff) > 120_000 else ""), "```"]
    skill_md = (SKILLS / skill / "SKILL.md")
    if skill_md.exists():
        body = skill_md.read_text(errors="replace")
        parts += ["", f"## The owning skill's SKILL.md ({skill}), for 'which step loads it'", "",
                  "```markdown", body[:60_000], "```"]
    out_dir.mkdir(parents=True, exist_ok=True)
    packet = out_dir / f"PACKET_{skill}-{sha[:8]}.md"
    packet.write_text("\n".join(parts) + "\n")
    return packet, skill, [str(p) for _, p in meta_changed]


BRIEF = """ROLE: You are reviewing as an independent peer from a different model lineage, not a rubber
stamp and not a nitpick sweep. Read the material yourself and reason independently.

STANCE: corrective

TARGET: one commit to a META SKILL ({skill}): a skill whose output is instructions or components
that other AI agents run. The whole packet is inlined: {packet_name} (commit message, a
deterministic reach-check result, where each changed file is named, the diff, and the skill's
SKILL.md).

THE QUESTION (two parts, both required):
1. WIRING. For each new or changed piece, name the exact step (file:line) that loads or runs it on
   the skill's normal path, and say whether that is the step where the piece is NEEDED. The reach
   check only proves that some reader exists; it cannot tell a planner step from a validator
   step. Past miss this gate exists for: a new section on agent-team shapes was "read" only by an
   agent no step ever started, so the planner never saw it. A list under "Reference Files", a
   see-also, a README bullet or a changelog line is NOT a loader.
2. CONTENT. Is the change right, and consistent with the rest of this skill (contradicted steps,
   stale examples that now teach the old behaviour, a rule in the body that a reference still
   contradicts)?

EXCLUSIONS: style, wording polish, formatting, anything outside this commit's effect.

LEVERAGE BAR: find the 2-5 things that would matter. If the wiring and the content are both fine,
say so in one line and stop; an empty finding list is a valid answer.

RETURN EXACTLY THIS SHAPE (first line must name {packet_name}):
1. Verdict: one line, starting with {packet_name}, then WIRED / MISWIRED / UNWIRED and OK / ISSUES.
2. Findings: 0 to 5, each with file:line and the fix.
3. Biggest cut / biggest add.
"""


def _run_launcher(engine: str, brief: Path, packet: Path, slug: str) -> tuple[int, str]:
    cmd = [str(LAUNCHER), "--brief-file", str(brief), "--out-root", str(REVIEW_OUT_ROOT), "--slug", slug,
           "--engine", engine, "--intent", "diff-review", "--target-kind", "diff",
           "--subject", str(packet), "--timeout", "900", "--heartbeat", "0", "--no-fallback"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1200)
    return r.returncode, (r.stdout + r.stderr)[-2000:]


def _newest_review(slug: str, since: float) -> str | None:
    cands = [p for p in (REVIEW_OUT_ROOT / slug).rglob("*.md")
             if not p.name.startswith(("PACKET_", "_brief")) and p.stat().st_mtime >= since - 5]
    return str(max(cands, key=lambda p: p.stat().st_mtime)) if cands else None


def cmd_review(repo: str, sha: str, retry: bool = False) -> int:
    if os.environ.get("CCD_META_REVIEW", "").lower() == "off":
        return 0
    rows = read_rows(REVIEW_LOG)
    states = [r for r in rows if r.get("sha") == sha]
    if states and not retry and states[-1].get("status") in ("running", "done", "acked"):
        return 0
    r = Path(repo)
    slug_dir_tmp = REVIEW_OUT_ROOT / f"meta-{sha[:8]}"
    packet, skill, files = build_packet(r, sha, slug_dir_tmp)
    slug = f"{skill}-{sha[:8]}"
    final_dir = REVIEW_OUT_ROOT / slug
    if final_dir != slug_dir_tmp:
        final_dir.mkdir(parents=True, exist_ok=True)
        packet = packet.rename(final_dir / packet.name)
        try:
            slug_dir_tmp.rmdir()
        except OSError:
            pass
    brief = final_dir / "_brief.md"
    brief.write_text(BRIEF.format(skill=skill, packet_name=packet.name))
    base = {"sha": sha, "repo": str(r), "skill": skill, "files": files, "packet": str(packet)}
    append(REVIEW_LOG, {**base, "ts": now_iso(), "status": "running"})
    started = time.time()
    tried = []
    for engine in ("gemini", "grok"):
        rc, tail = _run_launcher(engine, brief, packet, slug)
        tried.append({"engine": engine, "rc": rc})
        if rc == 0:
            append(REVIEW_LOG, {**base, "ts": now_iso(), "status": "done", "engine": engine,
                                "review": _newest_review(slug, started), "tried": tried})
            return 0
    append(REVIEW_LOG, {**base, "ts": now_iso(), "status": "queued", "tried": tried,
                        "note": "every outside lane failed; the Friday slot runs retry-queued"})
    return 0


def _latest_by_sha() -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for row in read_rows(REVIEW_LOG):
        if row.get("sha"):
            latest[row["sha"]] = row
    return latest


def cmd_status(line: bool) -> int:
    latest = _latest_by_sha()
    to_read = [r for r in latest.values() if r.get("status") == "done"]
    queued = [r for r in latest.values() if r.get("status") == "queued"]
    week_ago = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    reach = [r for r in read_rows(REACH_LOG) if r.get("ts", "") >= week_ago and r.get("failed")]
    would = [r for r in reach if not r.get("blocked")]
    blocked = [r for r in reach if r.get("blocked")]
    if line:
        if not (to_read or queued or reach):
            return 0
        bits = []
        if to_read:
            bits.append(f"{len(to_read)} cross-lineage review(s) to read and ack ("
                        + ", ".join(f"{r['skill']} {r['sha'][:8]}" for r in to_read[:3]) + ")")
        if queued:
            bits.append(f"{len(queued)} queued (lanes were down)")
        if would:
            bits.append(f"reach check: {len(would)} would-block commit(s) in 7 days"
                        + (f", blocking from {BLOCK_FROM}" if not blocking_now() else ""))
        if blocked:
            bits.append(f"{len(blocked)} blocked commit(s) in 7 days")
        print(f"[META-SKILL-GATE] {'; '.join(bits)}. Read: python3 {SCRIPT} status")
        return 0
    print(f"Meta-skill gate status ({now_iso()}), blocking from {BLOCK_FROM}, now {'BLOCKING' if blocking_now() else 'shadow'}")
    print(f"\nReviews to read, then ack ({len(to_read)}):")
    for r in to_read:
        print(f"  {r['skill']:16} {r['sha'][:8]}  {r.get('engine','?'):6}  {r.get('review')}")
        print(f"      ack: python3 {SCRIPT} ack {r['sha'][:8]} --note \"<fixed in <sha> | no change: <why>>\"")
    print(f"\nQueued, every lane down ({len(queued)}):  rerun with: python3 {SCRIPT} retry-queued")
    for r in queued:
        print(f"  {r['skill']:16} {r['sha'][:8]}")
    print(f"\nReach check, last 7 days: {len(would)} would-block (shadow), {len(blocked)} blocked")
    for r in reach[-10:]:
        bad = [Path(f["file"]).name for f in r.get("files", []) if f.get("verdict") == "unreached"]
        print(f"  {r['ts']}  {Path(r['repo']).name:24} {'BLOCKED' if r.get('blocked') else 'shadow '}  {', '.join(bad)}")
    return 0


def cmd_ack(sha: str, note: str) -> int:
    latest = _latest_by_sha()
    match = [k for k in latest if k.startswith(sha)]
    if len(match) != 1:
        print(f"no single review matches {sha!r}: {match}", file=sys.stderr)
        return 1
    row = latest[match[0]]
    append(REVIEW_LOG, {**{k: row[k] for k in ("sha", "repo", "skill", "files", "packet") if k in row},
                        "ts": now_iso(), "status": "acked", "note": note, "review": row.get("review")})
    slug_dir = Path(row["packet"]).parent
    rel = os.path.relpath(slug_dir, AIOPS_REPO)
    git(AIOPS_REPO, "add", "--", rel)
    git(AIOPS_REPO, "commit", "-q", "-o", "-m",
        f"meta-skill review {row['skill']} {row['sha'][:8]}: acked ({note[:80]})\n\n"
        "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>", "--", rel)
    print(f"acked {row['sha'][:8]}; review files committed under {rel}")
    return 0


def cmd_retry_queued() -> int:
    for sha, row in _latest_by_sha().items():
        if row.get("status") == "queued":
            cmd_review(row["repo"], sha, retry=True)
    return 0


PROBE_OK = {"grep", "rg", "git"}


def cmd_probes(due_only: bool, run: bool) -> int:
    done = {r.get("sha") for r in read_rows(PROBE_LOG)}
    today = dt.date.today()
    found = 0
    for repo in (AIOPS_REPO, CLAUDE):
        log = git(repo, "log", "--since=90.days", "--grep=Use-probe:", "--format=%H%x1f%as%x1f%B%x1e")
        for rec in log.split("\x1e"):
            if "\x1f" not in rec:
                continue
            sha, date, body = rec.strip().split("\x1f", 2)
            for m in re.finditer(r"^Use-probe:\s*(.+)$", body, re.M):
                age = (today - dt.date.fromisoformat(date)).days
                if due_only and (age < 14 or sha in done):
                    continue
                found += 1
                probe = m.group(1).strip()
                print(f"{sha[:8]} {date} age {age}d  {probe}")
                if run and sha not in done:
                    try:
                        argv = shlex.split(probe)
                    except ValueError:
                        argv = []
                    if not argv or argv[0] not in PROBE_OK or any(c in probe for c in ";&|`$><"):
                        result = {"verdict": "invalid_probe", "why": "only grep/rg/git, no shell operators"}
                    else:
                        r = subprocess.run(argv, cwd=repo, capture_output=True, text=True, timeout=120)
                        hits = len([ln for ln in r.stdout.splitlines() if ln.strip()])
                        result = {"verdict": "used" if hits else "unused", "hits": hits}
                    append(PROBE_LOG, {"ts": now_iso(), "sha": sha, "repo": str(repo), "probe": probe, **result})
                    print(f"    -> {result['verdict']}")
    if not found:
        print("no Use-probe trailers" + (" due" if due_only else ""))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("reach"); p.add_argument("files", nargs="+"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("pre"); p.add_argument("--command", required=True); p.add_argument("--cwd", required=True)
    p = sub.add_parser("watch"); p.add_argument("--repo", required=True); p.add_argument("--old-head", required=True)
    p.add_argument("--files", nargs="+", required=True)
    p = sub.add_parser("review"); p.add_argument("--repo", required=True); p.add_argument("--sha", required=True)
    p.add_argument("--retry", action="store_true")
    p = sub.add_parser("status"); p.add_argument("--line", action="store_true")
    p = sub.add_parser("ack"); p.add_argument("sha"); p.add_argument("--note", required=True)
    sub.add_parser("retry-queued")
    p = sub.add_parser("probes"); p.add_argument("--due", action="store_true"); p.add_argument("--run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "reach":
        return cmd_reach(a.files, a.json)
    if a.cmd == "pre":
        return cmd_pre(a.command, a.cwd)
    if a.cmd == "watch":
        return cmd_watch(a.repo, a.old_head, a.files)
    if a.cmd == "review":
        return cmd_review(a.repo, a.sha, a.retry)
    if a.cmd == "status":
        return cmd_status(a.line)
    if a.cmd == "ack":
        return cmd_ack(a.sha, a.note)
    if a.cmd == "retry-queued":
        return cmd_retry_queued()
    if a.cmd == "probes":
        return cmd_probes(a.due, a.run)
    return 1


if __name__ == "__main__":
    sys.exit(main())
