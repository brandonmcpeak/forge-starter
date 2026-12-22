#!/usr/bin/env python3
# release: core
"""
Purpose: Build and manage the Forge ecosystem index.
         The index is a JSON array of component metadata used by triage_intent.py
         to check for existing coverage before creating a new component.
Input:   Skill directories plus installed ~/.claude hooks, rules, agents, and memory
Output:  JSON index at ~/.cache/forge/ecosystem.json
Usage:
  python3 scripts/ecosystem_index.py --refresh         # full rebuild
  python3 scripts/ecosystem_index.py --list            # print current index
  python3 scripts/ecosystem_index.py --add <path>      # add single skill
  python3 scripts/ecosystem_index.py --stats           # summary stats

Scope (per triage-gates.md):
  - Custom skills in this repo's skills/
  - Skills in a sibling skills library, if one is present alongside this repo
  - Installed skills in ~/.claude/skills/ (excluding plugin skills)
  - Hooks in ~/.claude/hooks/*.js (registered or not)
  - Rules in ~/.claude/rules-conditional/*.md and ~/.claude/rules/*.md
  - Agents in ~/.claude/agents/*.md
  - Memory: pointer bullets in ~/.claude/AGENTS.md and MEMORY.md files
    under ~/.claude/projects/*/memory/
  Plugin skills are excluded — they have their own routing.

Exit codes:
  0 — success
  1 — error (path not found, parse failure)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# --- Cache location ---
CACHE_PATH = Path.home() / ".cache" / "forge" / "ecosystem.json"
CACHE_MAX_AGE_HOURS = 24

CLAUDE_HOME = Path.home() / ".claude"

COMPONENT_TYPES = ("skill", "hook", "rule", "agent", "memory")

# --- Plugin directories to exclude (inside ~/.claude/skills/) ---
PLUGIN_PREFIXES = (
    "anthropic-",
    "vercel-",
    "superpowers-",
    "superpowers:",
)

_POINTER_RE = re.compile(
    r"(?:~/[^\s)\]`'\"`,]+|`[^`]+`|\b\S+\.(?:md|js|py|json|sh)\b)",
    re.IGNORECASE,
)


def _is_plugin_skill(path: Path) -> bool:
    """Return True if this path looks like a plugin skill directory."""
    name = path.name.lower()
    return any(name.startswith(p) for p in PLUGIN_PREFIXES)


def _in_archive(path: Path) -> bool:
    return "archive" in path.parts


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _rglob(root: Path, pattern: str) -> list[Path]:
    """
    Find files under root, following directory symlinks.

    recurse_symlinks=True is REQUIRED, not optional: a skills library may deploy
    components into ~/.claude/ as SYMLINKs. Path.rglob does not descend symlinked dirs by default,
    so the default walk misses most deployed skills and reports them as absent,
    which makes triage emit false CREATE verdicts. The same
    trap applies to hooks/rules/agents/memory. Needs Python >= 3.13.
    """
    if not root.exists():
        return []
    found: list[Path] = []
    seen: set[str] = set()
    for path in root.rglob(pattern, recurse_symlinks=True):
        if _in_archive(path):
            continue
        try:
            key = str(path.resolve())
        except OSError:
            key = str(path)
        if key in seen:
            continue
        seen.add(key)
        found.append(path)
    return sorted(found)


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _entry(
    *,
    name: str,
    description: str,
    path: str,
    component_type: str,
    tags: list[str] | None = None,
    target: str = "claude-code",
    version: str = "",
    triggers: list[str] | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "name": name,
        "description": description,
        "tags": tags or [],
        "target": target,
        "version": version,
        "triggers": triggers or [],
        "path": path,
        "indexed_at": _now_iso(),
        "component_type": component_type,
    }
    if extra:
        row.update(extra)
    return row


def _parse_frontmatter(skill_md: Path) -> dict[str, Any]:
    """
    Extract YAML frontmatter from SKILL.md.
    Returns {} on failure. Does NOT require PyYAML — pure stdlib regex.
    Handles: name, description, tags, target, target-envs, version.
    """
    text = _read_text(skill_md)
    if not text:
        return {}

    # Match frontmatter block: --- ... ---
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not m:
        return {}

    fm_text = m.group(1)
    result: dict[str, Any] = {}

    # name
    nm = re.search(r"^name\s*:\s*(.+)$", fm_text, re.MULTILINE)
    if nm:
        result["name"] = nm.group(1).strip().strip("\"'")

    # description — may be multi-line (folded scalar or plain)
    dm = re.search(
        r"^description\s*:\s*[>|]?\s*\n?(.*?)(?=\n[a-z]|\Z)",
        fm_text,
        re.MULTILINE | re.DOTALL,
    )
    if dm:
        desc = dm.group(1)
        desc = re.sub(r"\n\s+", " ", desc).strip().strip("\"'")
        result["description"] = desc

    # tags (list: - item or inline [a,b,c])
    tm = re.search(r"^tags\s*:\s*(.+)$", fm_text, re.MULTILINE)
    if tm:
        raw = tm.group(1).strip()
        if raw.startswith("["):
            result["tags"] = [t.strip().strip("\"'") for t in raw.strip("[]").split(",")]
        else:
            # following lines with "  - item"
            tag_matches = re.findall(r"^\s+-\s+(.+)$", fm_text, re.MULTILINE)
            result["tags"] = [t.strip().strip("\"'") for t in tag_matches]

    # target
    target_m = re.search(r"^target\s*:\s*(.+)$", fm_text, re.MULTILINE)
    if target_m:
        result["target"] = target_m.group(1).strip()

    # version
    ver_m = re.search(r"^version\s*:\s*(.+)$", fm_text, re.MULTILINE)
    if not ver_m:
        ver_m = re.search(r"version\s*:\s*(.+)$", fm_text, re.MULTILINE)
    if ver_m:
        result["version"] = ver_m.group(1).strip().strip("\"'")

    # trigger / trigger_summary — used by rules-conditional files
    trig_m = re.search(
        r"^trigger(?:_summary)?\s*:\s*[>|]?\s*\n?(.*?)(?=\n[a-z_]|\Z)",
        fm_text,
        re.MULTILINE | re.DOTALL,
    )
    if trig_m:
        trig = re.sub(r"\n\s+", " ", trig_m.group(1)).strip().strip("\"'")
        if trig:
            result["trigger"] = trig

    return result


def _extract_triggers(skill_md: Path) -> list[str]:
    """
    Extract trigger phrases from the description's 'Use when user says...' pattern
    and any explicit ## Triggers section.
    """
    text = _read_text(skill_md)
    if not text:
        return []

    triggers: list[str] = []

    # Pattern: Use when user says "...", "...", "..."
    use_when = re.findall(
        r'[Uu]se\s+when\s+(?:user\s+)?(?:says?|asks?|wants?|types?)\s+"([^"]+)"',
        text,
    )
    triggers.extend(use_when)

    # Explicit triggers section: ## Triggers / ## Trigger Phrases
    triggers_section = re.search(
        r"##\s+[Tt]rigger[s ].*?\n(.*?)(?=\n##|\Z)", text, re.DOTALL
    )
    if triggers_section:
        section_text = triggers_section.group(1)
        # Quoted phrases
        quoted = re.findall(r'"([^"]{4,})"', section_text)
        triggers.extend(quoted)
        # Bullet phrases (- trigger phrase here)
        bullets = re.findall(r"^\s*-\s+(.{4,80})$", section_text, re.MULTILINE)
        triggers.extend([b.strip().strip("\"'") for b in bullets])

    return list(dict.fromkeys(triggers))  # deduplicate, preserve order


def _first_paragraph(text: str) -> str:
    """Return the first non-heading prose paragraph after optional frontmatter."""
    body = text
    fm = re.match(r"^---\s*\n.*?\n---\s*\n", body, re.DOTALL)
    if fm:
        body = body[fm.end() :]
    chunks: list[str] = []
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            if chunks:
                break
            continue
        if line.startswith("#") or line.startswith("```"):
            continue
        chunks.append(line)
        if len(" ".join(chunks)) >= 80:
            break
    return re.sub(r"\s+", " ", " ".join(chunks)).strip()


def _section_paragraph(text: str, heading: str) -> str:
    m = re.search(
        rf"^##\s+{re.escape(heading)}\s*\n+(.*?)(?=\n## |\Z)",
        text,
        re.IGNORECASE | re.DOTALL | re.MULTILINE,
    )
    if not m:
        return ""
    return _first_paragraph(m.group(1))


def index_skill(skill_dir: Path) -> dict[str, Any] | None:
    """
    Build an index entry for a single skill directory.
    Returns None if SKILL.md is absent or name/description are missing.
    """
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return None

    fm = _parse_frontmatter(skill_md)
    if not fm.get("name") or not fm.get("description"):
        return None

    triggers = _extract_triggers(skill_md)

    return {
        "name": fm["name"],
        "description": fm.get("description", ""),
        "tags": fm.get("tags", []),
        "target": fm.get("target", "claude-code"),
        "version": fm.get("version", ""),
        "triggers": triggers,
        "path": str(skill_dir),
        "indexed_at": _now_iso(),
        "component_type": "skill",
    }


def discover_skill_dirs(roots: list[Path]) -> list[Path]:
    """
    Find all skill directories (containing SKILL.md) under the given roots.
    Excludes plugin skills and archive/ directories.
    """
    found: list[Path] = []
    for root in roots:
        if not root.exists():
            continue
        # recurse_symlinks=True is REQUIRED, not optional: a skills library may
        # deploy every skill to ~/.claude/skills/ as a SYMLINK. Path.rglob does not descend symlinked dirs by default, so the
        # default walk misses most deployed skills and reports them as absent,
        # which makes triage emit false CREATE verdicts. Needs Python >= 3.13.
        for skill_md in _rglob(root, "SKILL.md"):
            skill_dir = skill_md.parent
            # Skip plugin skills
            if _is_plugin_skill(skill_dir):
                continue
            found.append(skill_dir)
    return found


def get_search_roots() -> list[Path]:
    """
    Return the curated list of roots to scan (per triage-gates.md scope).
    Attempts to locate known project roots relative to this script.
    """
    # This script lives at forge/forge/scripts/ecosystem_index.py
    # Project root = forge/
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent.parent  # forge/

    roots = []

    # 1. Forge sub-skills
    forge_skills = project_root / "skills"
    roots.append(forge_skills)

    # 2. Optional sibling skills library, if present alongside this repo
    skills_library = project_root.parent / "skills-library" / "skills"
    roots.append(skills_library)

    # 3. Installed skills in ~/.claude/skills/ (non-plugin)
    installed = Path.home() / ".claude" / "skills"
    roots.append(installed)

    return roots


def _is_hook_test_file(path: Path) -> bool:
    name = path.name.lower()
    if name.endswith(".test.js") or name.endswith(".spec.js"):
        return True
    return any(part in {"tests", "__tests__"} for part in path.parts)


def _load_json(path: Path) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _iter_settings_hook_rows(settings: Any) -> list[tuple[str, str, str]]:
    """
    Yield (event, matcher, command) rows from a Claude settings hooks block.
    """
    rows: list[tuple[str, str, str]] = []
    if not isinstance(settings, dict):
        return rows
    hooks_root = settings.get("hooks")
    if not isinstance(hooks_root, dict):
        return rows
    for event, entries in hooks_root.items():
        if not isinstance(event, str) or not isinstance(entries, list):
            continue
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            matcher = str(entry.get("matcher") or "*")
            inner = entry.get("hooks")
            if not isinstance(inner, list):
                continue
            for hook in inner:
                if not isinstance(hook, dict):
                    continue
                command = str(hook.get("command") or "")
                if command:
                    rows.append((event, matcher, command))
    return rows


def _command_refers_to_hook(command: str, hook_path: Path) -> bool:
    expanded = os.path.expandvars(os.path.expanduser(command))
    name = hook_path.name
    try:
        resolved = str(hook_path.resolve())
    except OSError:
        resolved = str(hook_path)
    if resolved and resolved in expanded:
        return True
    posix = hook_path.as_posix()
    if posix in expanded or posix in command:
        return True
    home_rel = f"~/.claude/hooks/{name}"
    if home_rel in command or home_rel in expanded:
        return True
    return bool(re.search(rf"(?:^|[\s/'\"]){re.escape(name)}(?:\s|$|['\"])", expanded))


def _load_hook_registry(claude_home: Path) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for filename in ("settings.json", "settings.local.json"):
        payload = _load_json(claude_home / filename)
        rows.extend(_iter_settings_hook_rows(payload))
    return rows


def _js_header_description(text: str) -> str:
    m = re.match(r"(?:#!.*\n)?\s*/\*\*(.*?)\*/", text, re.DOTALL)
    if m:
        lines: list[str] = []
        for raw in m.group(1).splitlines():
            line = re.sub(r"^\s*\*\s?", "", raw).strip()
            if line:
                lines.append(line)
        return re.sub(r"\s+", " ", " ".join(lines)).strip()
    comments: list[str] = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("#!"):
            continue
        if stripped.startswith("//"):
            comments.append(stripped[2:].strip())
            continue
        break
    return re.sub(r"\s+", " ", " ".join(comments)).strip()


def index_hooks(claude_home: Path | None = None) -> list[dict[str, Any]]:
    """Index ~/.claude/hooks/*.js, including unregistered files."""
    claude_home = claude_home or CLAUDE_HOME
    hooks_dir = claude_home / "hooks"
    registry = _load_hook_registry(claude_home)
    entries: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    for path in _rglob(hooks_dir, "*.js"):
        if _is_hook_test_file(path):
            continue
        name = path.stem
        if name in seen_names:
            continue
        seen_names.add(name)

        events: list[str] = []
        matchers: list[str] = []
        for event, matcher, command in registry:
            if not _command_refers_to_hook(command, path):
                continue
            if event not in events:
                events.append(event)
            if matcher and matcher not in matchers:
                matchers.append(matcher)

        text = _read_text(path)
        description = _js_header_description(text) or f"Hook {name}"
        triggers = list(dict.fromkeys([*events, *matchers, name]))
        entries.append(
            _entry(
                name=name,
                description=description,
                path=str(path),
                component_type="hook",
                tags=["hook", *events],
                triggers=triggers,
                extra={
                    "events": events,
                    "matchers": matchers,
                    "registered": bool(events),
                },
            )
        )
    return entries


def _rule_triggers(text: str, fm: dict[str, Any]) -> list[str]:
    triggers: list[str] = []
    if fm.get("trigger"):
        triggers.append(str(fm["trigger"]))

    for raw in text.splitlines():
        line = raw.strip()
        m = re.match(
            r"^(?:#{1,6}\s+)?(?:\*\*)?triggers?(?:\*\*)?\s*[:\-]\s*(.+)$",
            line,
            re.IGNORECASE,
        )
        if m:
            value = m.group(1).strip().strip("*").strip()
            if value:
                triggers.append(value)

    applies = re.search(
        r"^##\s+When this rule applies\s*\n(.*?)(?=\n## |\Z)",
        text,
        re.IGNORECASE | re.DOTALL | re.MULTILINE,
    )
    if applies:
        bullets = re.findall(r"^\s*-\s+(.{4,160})$", applies.group(1), re.MULTILINE)
        triggers.extend(b.strip().strip("\"'") for b in bullets[:6])

    return list(dict.fromkeys(t for t in triggers if t))


def index_rules(claude_home: Path | None = None) -> list[dict[str, Any]]:
    """Index ~/.claude/rules-conditional/*.md and ~/.claude/rules/*.md.

    rules-conditional is read first and names are de-duplicated, so the generated copies that
    rules_sync.py writes into ~/.claude/rules/ (same file name) never index twice. Each entry
    carries the rule's load_scope (router by default).
    """
    claude_home = claude_home or CLAUDE_HOME
    entries: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    roots = (claude_home / "rules-conditional", claude_home / "rules")
    for root in roots:
        source_tag = root.name
        for path in _rglob(root, "*.md"):
            name = path.stem
            if name in seen_names:
                continue
            seen_names.add(name)
            text = _read_text(path)
            fm = _parse_frontmatter(path)
            bluf = _section_paragraph(text, "BLUF")
            description = (
                bluf
                or fm.get("description")
                or _first_paragraph(text)
                or f"Rule {name}"
            )
            triggers = _rule_triggers(text, fm)
            extra: dict[str, Any] = {"trigger": triggers[0] if triggers else "",
                                     "load_scope": str(fm.get("load_scope") or "router")}
            if fm.get("name") and fm["name"] != name:
                extra["frontmatter_name"] = fm["name"]
            entries.append(
                _entry(
                    name=name,
                    description=description,
                    path=str(path),
                    component_type="rule",
                    tags=list(fm.get("tags") or [source_tag]),
                    version=str(fm.get("version") or ""),
                    triggers=triggers,
                    extra=extra,
                )
            )
    return entries


def index_agents(claude_home: Path | None = None) -> list[dict[str, Any]]:
    """Index ~/.claude/agents/*.md by frontmatter name + description."""
    claude_home = claude_home or CLAUDE_HOME
    entries: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for path in _rglob(claude_home / "agents", "*.md"):
        fm = _parse_frontmatter(path)
        name = str(fm.get("name") or path.stem)
        if name in seen_names:
            continue
        seen_names.add(name)
        description = str(fm.get("description") or _first_paragraph(_read_text(path)) or name)
        entries.append(
            _entry(
                name=name,
                description=description,
                path=str(path),
                component_type="agent",
                tags=list(fm.get("tags") or ["agent"]),
                version=str(fm.get("version") or ""),
                triggers=[name],
            )
        )
    return entries


def _bullet_pointer_path(bullet: str) -> str:
    for match in _POINTER_RE.findall(bullet):
        token = match.strip("`'\"")
        if "/" in token or token.endswith((".md", ".js", ".py", ".json", ".sh")):
            return token
    return ""


def _bullet_name(bullet: str, fallback: str) -> str:
    bold = re.search(r"\*\*(.+?)\*\*", bullet)
    if bold:
        return re.sub(r"\s+", " ", bold.group(1)).strip().rstrip(":")
    pointed = _bullet_pointer_path(bullet)
    if pointed:
        return Path(pointed.rstrip("/")).name or fallback
    return fallback


def index_memory(claude_home: Path | None = None) -> list[dict[str, Any]]:
    """
    Coarse memory coverage: one entry per AGENTS.md pointer bullet, plus one
    entry per MEMORY.md under ~/.claude/projects/*/memory/.
    """
    claude_home = claude_home or CLAUDE_HOME
    entries: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    agents_md = claude_home / "AGENTS.md"
    if agents_md.exists():
        text = _read_text(agents_md)
        for idx, raw in enumerate(re.findall(r"^\s*-\s+(.+)$", text, re.MULTILINE), start=1):
            bullet = raw.strip()
            if not _POINTER_RE.search(bullet):
                continue
            pointed = _bullet_pointer_path(bullet)
            name = _bullet_name(bullet, f"agents-md-{idx}")
            if name in seen_names:
                name = f"{name}-{idx}"
            seen_names.add(name)
            entries.append(
                _entry(
                    name=name,
                    description=re.sub(r"\s+", " ", bullet),
                    path=pointed or str(agents_md),
                    component_type="memory",
                    tags=["memory", "agents.md"],
                    triggers=[name, pointed] if pointed else [name],
                    extra={"memory_kind": "agents-md-pointer"},
                )
            )

    for path in _rglob(claude_home / "projects", "MEMORY.md"):
        # Keep the documented glob shape: .../projects/<slug>/memory/MEMORY.md
        if path.name != "MEMORY.md":
            continue
        if path.parent.name != "memory":
            continue
        project = path.parent.parent.name
        name = f"memory:{project}"
        if name in seen_names:
            continue
        seen_names.add(name)
        text = _read_text(path)
        description = _first_paragraph(text) or f"Project memory for {project}"
        entries.append(
            _entry(
                name=name,
                description=description,
                path=str(path),
                component_type="memory",
                tags=["memory", "MEMORY.md"],
                triggers=[project, name],
                extra={"memory_kind": "memory-md"},
            )
        )
    return entries


def _append_unique(
    entries: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
    seen: set[tuple[str, str]],
) -> None:
    for entry in incoming:
        key = (str(entry.get("component_type") or "skill"), str(entry.get("name") or ""))
        if not key[1] or key in seen:
            continue
        seen.add(key)
        entries.append(entry)


def build_index(
    extra_roots: list[Path] | None = None,
    claude_home: Path | None = None,
    skill_roots: list[Path] | None = None,
) -> list[dict[str, Any]]:
    """Build a fresh ecosystem index from all curated roots and harness buckets."""
    claude_home = claude_home or CLAUDE_HOME
    roots = list(skill_roots) if skill_roots is not None else get_search_roots()
    if extra_roots:
        roots.extend(extra_roots)

    entries: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    skill_dirs = discover_skill_dirs(roots)
    skill_entries: list[dict[str, Any]] = []
    for skill_dir in skill_dirs:
        entry = index_skill(skill_dir)
        if entry is None:
            continue
        skill_entries.append(entry)
    _append_unique(entries, skill_entries, seen)

    _append_unique(entries, index_hooks(claude_home), seen)
    _append_unique(entries, index_rules(claude_home), seen)
    _append_unique(entries, index_agents(claude_home), seen)
    _append_unique(entries, index_memory(claude_home), seen)
    return entries


def load_cache() -> list[dict[str, Any]] | None:
    """Load cached index if it exists and is not stale."""
    if not CACHE_PATH.exists():
        return None
    try:
        data = json.loads(CACHE_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(data, list):
        return None

    # Check age from first entry's indexed_at
    if data:
        try:
            first_ts = datetime.fromisoformat(data[0].get("indexed_at", ""))
            age_hours = (datetime.now(timezone.utc) - first_ts).total_seconds() / 3600
            if age_hours > CACHE_MAX_AGE_HOURS:
                return None
        except (ValueError, TypeError):
            return None

    return data


def save_cache(entries: list[dict[str, Any]]) -> None:
    """Write index to cache file."""
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(entries, indent=2))


def add_skill(skill_dir: Path, existing: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add or update a single skill entry in the index."""
    entry = index_skill(skill_dir)
    if entry is None:
        print(f"[ERROR] No valid SKILL.md found at {skill_dir}", file=sys.stderr)
        sys.exit(1)
    # Replace only the skill with this name; leave other buckets alone.
    updated = [
        e
        for e in existing
        if not (
            e.get("name") == entry["name"]
            and e.get("component_type", "skill") == "skill"
        )
    ]
    updated.append(entry)
    return updated


def format_list_line(entry: dict[str, Any]) -> str:
    ctype = str(entry.get("component_type") or "skill")
    name = str(entry.get("name") or "")
    version = str(entry.get("version") or "")
    path = str(entry.get("path") or "")
    return f"{ctype:8s}  {name:40s}  {version:8s}  {path}"


def _type_counts(entries: list[dict[str, Any]]) -> Counter[str]:
    counts: Counter[str] = Counter()
    for entry in entries:
        counts[str(entry.get("component_type") or "unknown")] += 1
    return counts


def format_stats(entries: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    counts = _type_counts(entries)
    lines.append(f"Total entries indexed: {len(entries)}")
    lines.append("By component type:")
    for ctype in COMPONENT_TYPES:
        lines.append(f"  {ctype:25s} {counts.get(ctype, 0)}")
    extra = sorted(k for k in counts if k not in COMPONENT_TYPES)
    for ctype in extra:
        lines.append(f"  {ctype:25s} {counts[ctype]}")
    lines.append(f"Total skills indexed: {counts.get('skill', 0)}")
    targets: dict[str, int] = {}
    for entry in entries:
        target = str(entry.get("target") or "unknown")
        targets[target] = targets.get(target, 0) + 1
    lines.append("By target:")
    for target, count in sorted(targets.items()):
        lines.append(f"  {target:25s} {count}")
    if entries:
        ts_str = entries[0].get("indexed_at", "")
        if ts_str:
            try:
                ts = datetime.fromisoformat(str(ts_str))
                age_hours = (datetime.now(timezone.utc) - ts).total_seconds() / 3600
                lines.append(f"Cache age: {age_hours:.1f}h (max: {CACHE_MAX_AGE_HOURS}h)")
            except ValueError:
                pass
    return "\n".join(lines)


def _count_phrase(counts: Counter[str]) -> str:
    labels = {
        "skill": "skills",
        "hook": "hooks",
        "rule": "rules",
        "agent": "agents",
        "memory": "memory",
    }
    parts = [f"{labels.get(ctype, ctype)}={counts.get(ctype, 0)}" for ctype in COMPONENT_TYPES]
    return ", ".join(parts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Forge ecosystem index manager")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--refresh", action="store_true", help="Rebuild index from scratch")
    group.add_argument("--list", action="store_true", help="Print current index")
    group.add_argument("--add", metavar="PATH", help="Add/update a single skill directory")
    group.add_argument("--stats", action="store_true", help="Print index statistics")
    parser.add_argument("--cache", default=str(CACHE_PATH), help="Cache file path")
    args = parser.parse_args()

    cache_path = Path(args.cache)
    # Override module-level CACHE_PATH if --cache provided
    CACHE_PATH = cache_path  # type: ignore[assignment]

    if args.refresh:
        print("Building ecosystem index...", file=sys.stderr)
        entries = build_index()
        save_cache(entries)
        counts = _type_counts(entries)
        print(
            f"Indexed {len(entries)} components ({_count_phrase(counts)}) → {cache_path}",
            file=sys.stderr,
        )
        sys.exit(0)

    if args.list:
        cached = load_cache() or build_index()
        for e in cached:
            print(format_list_line(e))
        sys.exit(0)

    if args.add:
        cached = load_cache() or []
        updated = add_skill(Path(args.add).resolve(), cached)
        save_cache(updated)
        print(f"Added/updated. Index now has {len(updated)} entries.", file=sys.stderr)
        sys.exit(0)

    if args.stats:
        cached = load_cache()
        if cached is None:
            print("No cache found. Run --refresh to build index.", file=sys.stderr)
            sys.exit(1)
        print(format_stats(cached))
        sys.exit(0)

    # Default: load or build and print JSON (useful for piping to triage_intent.py)
    cached = load_cache()
    if cached is None:
        print("Cache stale or missing — rebuilding...", file=sys.stderr)
        cached = build_index()
        save_cache(cached)
    print(json.dumps(cached, indent=2))
