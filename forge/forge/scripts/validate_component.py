#!/usr/bin/env python3
# release: core
"""
Purpose: Validate a Claude Code skill's structure, frontmatter, and quality.
Input: Path to a skill directory
Output: JSON validation report with pass/fail status and issues
Usage: python3 scripts/validate_component.py /path/to/skill [--strict]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def parse_frontmatter(content: str) -> tuple[dict[str, Any] | None, str, list[str]]:
    """Parse YAML frontmatter from SKILL.md content.

    Returns (frontmatter_dict, body, errors).
    Uses basic parsing to avoid PyYAML dependency.
    """
    errors: list[str] = []

    if not content.startswith('---'):
        return None, content, ["Missing opening '---' delimiter"]

    parts = content.split('---', 2)
    if len(parts) < 3:
        return None, content, ["Missing closing '---' delimiter"]

    yaml_text = parts[1].strip()
    body = parts[2].strip()

    if not yaml_text:
        return None, body, ["Empty frontmatter"]

    # Basic YAML parsing (handles simple key: value and multiline >)
    frontmatter: dict[str, Any] = {}
    current_key = ""
    current_value = ""
    in_multiline = False
    in_list = False
    current_list: list[str] = []

    for line in yaml_text.split('\n'):
        stripped = line.strip()

        if in_multiline:
            if stripped and not re.match(r'^[a-z_-]+:', stripped):
                current_value += " " + stripped
                continue
            else:
                frontmatter[current_key] = current_value.strip()
                in_multiline = False

        if in_list:
            if stripped.startswith('- '):
                current_list.append(stripped[2:].strip())
                continue
            else:
                frontmatter[current_key] = current_list
                in_list = False
                current_list = []

        match = re.match(r'^([a-z_-]+):\s*(.*)', stripped)
        if match:
            current_key = match.group(1)
            value = match.group(2).strip()

            if value == '>':
                in_multiline = True
                current_value = ""
            elif value == '|':
                in_multiline = True
                current_value = ""
            elif value == '':
                # Check if next line starts a list
                in_list = True
                current_list = []
            else:
                frontmatter[current_key] = value.strip('"').strip("'")

    # Handle final multiline/list value
    if in_multiline:
        frontmatter[current_key] = current_value.strip()
    if in_list and current_list:
        frontmatter[current_key] = current_list

    return frontmatter, body, errors


def validate_name(name: str, folder_name: str) -> list[str]:
    """Validate the 'name' field."""
    issues: list[str] = []

    if not name:
        issues.append("CRITICAL: 'name' field is missing")
        return issues

    if len(name) > 64:
        issues.append(f"CRITICAL: Name too long ({len(name)} chars, max 64)")

    if not re.match(r'^[a-z][a-z0-9]*(-[a-z0-9]+)*$', name):
        issues.append(f"CRITICAL: Name '{name}' is not valid kebab-case")

    if name.startswith('-') or name.endswith('-'):
        issues.append("CRITICAL: Name cannot start or end with hyphen")

    if '--' in name:
        issues.append("CRITICAL: Name cannot contain consecutive hyphens")

    if 'claude' in name.lower() or 'anthropic' in name.lower():
        issues.append("CRITICAL: Name cannot contain 'claude' or 'anthropic'")

    if name != folder_name:
        issues.append(f"HIGH: Name '{name}' does not match folder name '{folder_name}'")

    return issues


def _count_trigger_phrases(description: str) -> int:
    """Count quoted trigger phrases in the description field."""
    return len(re.findall(r'"[^"]{3,}"', description))


def validate_description(description: str) -> list[str]:
    """Validate the 'description' field."""
    issues: list[str] = []

    if not description:
        issues.append("CRITICAL: 'description' field is missing")
        return issues

    if len(description) > 1024:
        issues.append(f"CRITICAL: Description too long ({len(description)} chars, max 1024)")

    if '<' in description or '>' in description:
        issues.append("CRITICAL: Description contains XML angle brackets (< >)")

    # Check for WHAT component
    has_what = len(description) > 20
    if not has_what:
        issues.append("HIGH: Description too short to explain capabilities")

    # Check for WHEN component (trigger phrases)
    trigger_patterns = [
        r'[Uu]se when',
        r'[Tt]rigger',
        r'[Uu]ser says',
        r'[Uu]se for',
        r'[Ww]hen .* says',
    ]
    has_when = any(re.search(p, description) for p in trigger_patterns)
    if not has_when:
        issues.append("HIGH: Description missing trigger phrases (add 'Use when user says...')")

    # Trigger phrase count lint (3–5 rule from synthesis panel usability gate)
    trigger_count = _count_trigger_phrases(description)
    if trigger_count < 3:
        issues.append(
            f"HIGH: Only {trigger_count} quoted trigger phrase(s) found in description "
            "(minimum 3 required — add more 'Use when user says \"...\"' examples)"
        )
    elif trigger_count > 5:
        issues.append(
            f"LOW: {trigger_count} quoted trigger phrases in description (recommend 3–5; "
            "too many makes the description noisy and harder to match)"
        )

    return issues


def validate_structure(skill_path: Path) -> list[str]:
    """Validate directory structure."""
    issues: list[str] = []

    # Check SKILL.md exists
    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        # Check for case variations
        for f in skill_path.iterdir():
            if f.name.lower() == "skill.md" and f.name != "SKILL.md":
                issues.append(f"CRITICAL: Found '{f.name}' but must be exactly 'SKILL.md'")
                break
        else:
            issues.append("CRITICAL: SKILL.md not found")
        return issues

    # Check for README.md inside skill folder
    if (skill_path / "README.md").exists():
        issues.append("MEDIUM: README.md found inside skill folder (should be repo-level only)")

    # Check folder name
    folder_name = skill_path.name
    if not re.match(r'^[a-z][a-z0-9]*(-[a-z0-9]+)*$', folder_name):
        issues.append(f"HIGH: Folder name '{folder_name}' is not valid kebab-case")

    return issues


def validate_body(body: str) -> list[str]:
    """Validate SKILL.md body content."""
    issues: list[str] = []

    lines = body.split('\n')
    line_count = len(lines)

    if line_count > 500:
        issues.append(f"MEDIUM: SKILL.md body is {line_count} lines (recommend <500)")

    if line_count < 10:
        issues.append("MEDIUM: SKILL.md body seems too short (<10 lines)")

    # Estimate token count (rough: ~4 chars per token)
    char_count = len(body)
    est_tokens = char_count // 4
    if est_tokens > 5000:
        issues.append(f"MEDIUM: Estimated ~{est_tokens} tokens (recommend <5000)")

    # Check for headings
    headings = [l for l in lines if l.startswith('#')]
    if len(headings) < 2:
        issues.append("LOW: Few headings found (use ## sections for organization)")

    return issues


KNOWN_TARGETS = {
    "claude-ai", "claude-code", "cowork",
    "codex", "gemini", "antigravity", "cursor", "all",
}

CLAUDE_ONLY_FIELDS = {
    "allowed-tools", "hooks", "agent", "context", "model", "memory", "skills",
    "disable-model-invocation",
}


def validate_target_env(
    frontmatter: dict[str, Any],
    target_override: str | None = None,
) -> list[str]:
    """Validate target-environment fields (Forge v0.1 extension).

    target and target-envs are optional but warned if absent.
    target-specific rules apply when --target is passed.
    """
    issues: list[str] = []
    target = frontmatter.get("target", "")
    target_envs_raw = frontmatter.get("target-envs", [])

    # Normalize target-envs to list
    if isinstance(target_envs_raw, str):
        target_envs = [v.strip() for v in target_envs_raw.split(",")]
    else:
        target_envs = list(target_envs_raw) if target_envs_raw else []

    if not target:
        issues.append("LOW: 'target' field missing — add target: claude-code (or other)")
        return issues

    if target not in KNOWN_TARGETS:
        issues.append(f"HIGH: Unknown target '{target}' (valid: {', '.join(sorted(KNOWN_TARGETS))})")

    if target_envs and target not in target_envs and target != "all":
        issues.append(f"HIGH: 'target' value '{target}' not in 'target-envs' list")

    for env in target_envs:
        if env not in KNOWN_TARGETS:
            issues.append(f"MEDIUM: Unknown target-env '{env}'")

    # Environment-specific validation
    effective_target = target_override or target
    if effective_target == "claude-ai":
        # Check for fields that are invalid in Claude.ai
        for field in CLAUDE_ONLY_FIELDS:
            if field in frontmatter:
                issues.append(
                    f"HIGH: Field '{field}' not supported in claude-ai target — "
                    "run '/forge convert --target claude-ai' to strip it"
                )
        # Check body token estimate (rough)
        # Note: full check requires body, done in validate_component() caller

    return issues


def validate_scripts(skill_path: Path) -> list[str]:
    """Validate scripts if present."""
    issues: list[str] = []
    scripts_dir = skill_path / "scripts"

    if not scripts_dir.exists():
        return issues

    for script in scripts_dir.glob("*.py"):
        content = script.read_text()

        if '"""' not in content and "'''" not in content:
            issues.append(f"LOW: Script {script.name} missing docstring")

        if 'argparse' not in content and 'sys.argv' not in content:
            issues.append(f"LOW: Script {script.name} has no CLI interface")

    return issues


def validate_agent(agent_path: Path) -> list[str]:
    """Validate an agent definition file."""
    issues: list[str] = []

    if not agent_path.exists():
        issues.append(f"CRITICAL: Agent file not found: {agent_path}")
        return issues

    content = agent_path.read_text()

    # Check for YAML frontmatter
    if not content.startswith('---'):
        issues.append("CRITICAL: Agent missing YAML frontmatter (must start with ---)")
        return issues

    parts = content.split('---', 2)
    if len(parts) < 3:
        issues.append("CRITICAL: Agent missing closing '---' delimiter")
        return issues

    yaml_text = parts[1].strip()
    body = parts[2].strip()

    # Check required fields
    has_name = False
    has_description = False
    agent_name = ""

    for line in yaml_text.split('\n'):
        stripped = line.strip()
        if stripped.startswith('name:'):
            has_name = True
            agent_name = stripped.split(':', 1)[1].strip().strip('"').strip("'")
        elif stripped.startswith('description:'):
            has_description = True

    if not has_name:
        issues.append("CRITICAL: Agent missing 'name' field")
    elif agent_name:
        if len(agent_name) < 3 or len(agent_name) > 50:
            issues.append(f"HIGH: Agent name '{agent_name}' should be 3-50 chars (got {len(agent_name)})")
        expected_name = agent_path.stem  # filename without .md
        if agent_name != expected_name:
            issues.append(f"HIGH: Agent name '{agent_name}' doesn't match filename '{expected_name}'")

    if not has_description:
        issues.append("CRITICAL: Agent missing 'description' field")

    # Check body (system prompt)
    if len(body) < 20:
        issues.append("HIGH: Agent body (system prompt) too short")

    return issues


def _probe_hook(hook_path: Path, file_path: str, timeout: int = 20) -> str:
    """Run a hook against a synthetic PostToolUse payload; return the additionalContext it emits.

    Returns '' when the hook stays silent (the correct behaviour for a guard) or when the
    probe cannot run. Never raises -- a probe failure must not fail the validation.
    """
    payload = json.dumps({
        "session_id": "forge-validate-probe",
        "transcript_path": str(Path.home() / ".claude" / "projects" / "probe" / "probe.jsonl"),
        "cwd": str(Path(file_path).parent),
        "hook_event_name": "PostToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": file_path, "content": "# probe\n"},
        "tool_response": {"filePath": file_path, "success": True},
    })
    try:
        proc = subprocess.run(
            ["node", str(hook_path)],
            input=payload.encode(),
            capture_output=True,
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    try:
        out = json.loads(proc.stdout.decode(errors="replace"))
        ctx = out.get("hookSpecificOutput", {}).get("additionalContext") or out.get(
            "additionalContext", ""
        )
        if ctx:
            return str(ctx).strip()
    except (ValueError, AttributeError):
        pass
    return (proc.stderr or b"").decode(errors="replace").strip()


def _probe_doc() -> Path:
    """A document path a path-scoped hook would care about.

    FORGE_PROBE_DOC wins. Else a README.md in the notes vault this Forge copy (or the installed
    forge skill) sits in, else one in Documents. The file does not have to exist.
    """
    env = os.environ.get("FORGE_PROBE_DOC")
    if env:
        return Path(env).expanduser()
    for start in (Path.home() / ".claude" / "skills" / "forge", Path(__file__)):
        chain = list(start.resolve().parents)
        for i, folder in enumerate(chain):
            if (folder / ".obsidian").is_dir():
                return (chain[i - 1] if i else folder) / "README.md"
    return Path.home() / "Documents" / "README.md"


def validate_hook(hook_path: Path, probe: bool = True) -> list[str]:
    """Validate a hook .js script on the CONTEXT-BUDGET axis.

    A set of 30 hooks can inject ~30,000 tokens of additionalContext per session, while
    costing only ~90ms per Write. Hook COUNT and hook RUNTIME are both nearly free;
    injection payload x fire frequency is the cost. These checks target that axis.

    A hook that never emits additionalContext is a GUARD and is ~free -- it scores clean
    here by design. Only advisory/injecting hooks are assessed.
    """
    issues: list[str] = []
    try:
        src = hook_path.read_text(errors="replace")
    except OSError as exc:
        return [f"CRITICAL: Cannot read hook file: {exc}"]

    name = hook_path.name
    injects = "additionalContext" in src

    # --- kill-switch (applies to every hook, guard or advisor) ---------------
    if not re.search(r"CCD_[A-Z0-9_]+", src):
        issues.append(
            "HIGH: No CCD_<NAME>=off kill-switch found -- a broken hook with no "
            "off-switch degrades every call on its matcher"
        )

    if not injects:
        # Silent guard. Cheap on both axes; nothing further to assess.
        return issues

    # --- Axis A: conditional emission + payload, by RUNTIME PROBE -----------
    # A static read cannot tell an unconditional emitter from a well-guarded one:
    # a regex heuristic on this false-positives on
    # correctly-guarded hooks. The only sound signal is to
    # RUN the hook and see whether it emits.
    #
    # Two probes:
    #   benign   -- a /tmp path no path-scoped hook should care about. Anything that
    #               emits here emits unconditionally.
    #   in-scope -- a real document path (_probe_doc), to size the real payload.
    est_chars = 0
    if probe:
        benign = _probe_hook(hook_path, "/tmp/forge-validate-probe.md")
        in_scope = _probe_hook(hook_path, str(_probe_doc()))
        est_chars = max(len(benign), len(in_scope))

        # A SessionStart / UserPromptSubmit hook fires once per session or once per
        # prompt by design, so unconditional emission is CORRECT there and the finding
        # does not apply -- only the payload ceiling does. Per-tool-call hooks are the
        # ones where "always emits" means "repeats itself N times a session".
        once_per_session = bool(
            re.search(r"\bSessionStart\b", src) and not re.search(r"\bPostToolUse\b", src)
        )
        if benign and not once_per_session:
            issues.append(
                f"HIGH: Emits ~{len(benign) // 4} tokens on a BENIGN /tmp path it has no stake in "
                f"-- this hook injects unconditionally on every matching tool call. Emit on a "
                f"FINDING, never as a standing reminder "
                f"(forge/references/per-layer/plan-hook.md step 2, axis A)"
            )
        elif benign and once_per_session:
            issues.append(
                f"LOW: Emits ~{len(benign) // 4} tokens unconditionally, but fires once per "
                f"session (SessionStart) -- that is the correct shape; only the payload "
                f"ceiling applies"
            )

        if est_chars:
            est_tokens = est_chars // 4
            if est_tokens > 150:
                issues.append(
                    f"HIGH: Measured injection payload ~{est_tokens} tokens (~{est_chars} chars) "
                    f"-- ceiling is ~50 tokens for anything recurring. Emit the finding "
                    f"(a path, a flag, one line), not the rule that explains it"
                )
            elif est_tokens > 50:
                issues.append(
                    f"MEDIUM: Measured injection payload ~{est_tokens} tokens -- target is "
                    f"~50 for a recurring hook"
                )
    else:
        issues.append(
            "LOW: Probe skipped (--no-probe) -- emission conditionality and payload size were "
            "NOT assessed. These cannot be determined statically; re-run without --no-probe"
        )

    # --- Axis A: session de-duplication -------------------------------------
    dedupes = bool(
        re.search(r"session_id|SESSION_ID|sessionId", src)
        and re.search(r"(state|tmp|cache)", src, re.I)
    )
    if not dedupes and est_chars > 200:
        issues.append(
            "MEDIUM: No session-scoped de-duplication detected -- the same text injected "
            "twice in a session is a defect; keep a marker keyed on session_id, or consider "
            "PostToolBatch (injects once before the next model call, not once per call)"
        )

    # --- Axis A: Read in a matcher is the classic compounding case ----------
    if re.search(r"^//.*\bRead\b", src, re.M) and "PostToolUse" in src:
        issues.append(
            "LOW: Header mentions Read on a PostToolUse hook -- confirm Read is not in the "
            "live settings.json matcher for an injecting hook (context compounds per-turn)"
        )

    # --- Axis B: runtime (cheap, but a slow hook IS the critical path) ------
    if re.search(r"execSync|spawnSync|child_process", src):
        issues.append(
            "MEDIUM: Shells out via child_process -- matching hooks run in PARALLEL, so cost "
            "is max() not sum(); one slow hook becomes the critical path for every call of "
            "that tool. Hot-path budget ~50ms"
        )

    return issues


def validate_registration(skill_path: Path) -> list[str]:
    """Check that a DEPLOYED skill has a row in SKILLS_REGISTRY.md.

    Scoped deliberately to this one component, not a whole-tree diff — that is
    the registry's own `registry_drift.py`, which also catches orphaned and duplicate rows.
    This is the per-component half, so a build or evolve pass fails on the skill in front of it.

    Only fires when the component is actually deployed to ~/.claude/skills; an in-progress build in
    a staging directory has nothing to register yet. Silently skips if the registry cannot be
    located, so the validator stays usable on a setup that keeps no registry.
    FORGE_SKILLS_REGISTRY names the file; without it, the skills library beside this Forge source
    tree is tried.
    """
    issues: list[str] = []
    name = skill_path.name

    deployed = Path("~/.claude/skills").expanduser() / name
    if not deployed.exists():
        return issues

    registry = None
    for cand in (
        Path(os.environ["FORGE_SKILLS_REGISTRY"]).expanduser() if os.environ.get("FORGE_SKILLS_REGISTRY") else None,
        Path(__file__).resolve().parents[3] / "skills-library" / "SKILLS_REGISTRY.md",
        skill_path.parents[3] / "skills-library" / "SKILLS_REGISTRY.md" if len(skill_path.parents) > 3 else None,
    ):
        if cand and cand.is_file():
            registry = cand
            break
    if registry is None:
        return issues

    text = registry.read_text(encoding="utf-8")
    # Match the row-name cell, allowing a backticked name and a parenthetical qualifier
    # (`| ads (claude-ads) |`) — that shape was invisible to an earlier regex and produced
    # duplicate rows.
    if not re.search(rf"^\|\s*`?{re.escape(name)}`?(?:\s*\([^)]*\))?\s*\|", text, re.M):
        issues.append(
            f"HIGH: '{name}' is deployed to ~/.claude/skills but has no SKILLS_REGISTRY.md row. "
            f"Add it, then verify with the registry's own drift check (registry_drift.py)."
        )
    return issues


def calculate_score(issues: list[str]) -> int:
    """Calculate health score based on issues found."""
    score = 100

    for issue in issues:
        if issue.startswith("CRITICAL:"):
            score -= 20
        elif issue.startswith("HIGH:"):
            score -= 10
        elif issue.startswith("MEDIUM:"):
            score -= 5
        elif issue.startswith("LOW:"):
            score -= 2

    return max(0, score)


def validate_component(
    skill_path: str,
    strict: bool = False,
    target: str | None = None,
) -> dict[str, Any]:
    """Run full validation on a skill directory."""
    path = Path(skill_path).resolve()
    all_issues: list[str] = []

    # Structure validation
    all_issues.extend(validate_structure(path))

    # If SKILL.md doesn't exist, we can't do more
    skill_md = path / "SKILL.md"
    if not skill_md.exists():
        return {
            "status": "fail",
            "path": str(path),
            "score": 0,
            "issues": all_issues,
        }

    content = skill_md.read_text()

    # Parse frontmatter
    frontmatter, body, parse_errors = parse_frontmatter(content)
    all_issues.extend(parse_errors)

    if frontmatter:
        # Name validation
        name = frontmatter.get("name", "")
        all_issues.extend(validate_name(name, path.name))

        # Description validation
        description = frontmatter.get("description", "")
        all_issues.extend(validate_description(description))

        # Target-environment validation (Forge extension)
        all_issues.extend(validate_target_env(frontmatter, target_override=target))

        # Check optional fields
        if "compatibility" in frontmatter:
            compat = frontmatter["compatibility"]
            if isinstance(compat, str) and len(compat) > 500:
                all_issues.append(
                    f"MEDIUM: Compatibility too long ({len(compat)} chars, max 500)"
                )

    # Body validation
    all_issues.extend(validate_body(body))

    # Version history in the body / changelog-shaped frontmatter (skill_hygiene.py owns the
    # detection; over-budget is already reported by validate_body above).
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from skill_hygiene import check as hygiene_check
        for f in hygiene_check(path)["findings"]:
            if f["kind"] != "body-over-budget":
                all_issues.append(
                    f"{f['severity']}: {f['detail']} (move to references/changelog.md; raise, do not auto-fix)"
                )
    except Exception as exc:  # hygiene is advisory; never break validation
        all_issues.append(f"LOW: skill_hygiene check skipped ({exc})")

    # Script validation
    all_issues.extend(validate_scripts(path))

    # Registry registration (deployed skills only)
    all_issues.extend(validate_registration(path))

    # Calculate score
    score = calculate_score(all_issues)
    status = "pass" if score >= 60 else "fail"
    if strict and score < 80:
        status = "fail"

    return {
        "status": status,
        "path": str(path),
        "name": frontmatter.get("name", "unknown") if frontmatter else "unknown",
        "score": score,
        "issues_count": len(all_issues),
        "critical": [i for i in all_issues if i.startswith("CRITICAL:")],
        "high": [i for i in all_issues if i.startswith("HIGH:")],
        "medium": [i for i in all_issues if i.startswith("MEDIUM:")],
        "low": [i for i in all_issues if i.startswith("LOW:")],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Validate a Claude Code skill or agent"
    )
    parser.add_argument("path", help="Path to skill directory or agent file")
    parser.add_argument(
        "--strict", action="store_true",
        help="Strict mode: require score >= 80"
    )
    parser.add_argument(
        "--agent", action="store_true",
        help="Validate an agent .md file instead of a skill directory"
    )
    parser.add_argument(
        "--no-probe", action="store_true",
        help="With --hook: skip the runtime probe (emission conditionality will NOT be assessed)"
    )
    parser.add_argument(
        "--hook", action="store_true",
        help="Validate a hook .js file on the context-budget axis (injection payload x frequency)"
    )
    parser.add_argument(
        "--target",
        choices=sorted(KNOWN_TARGETS),
        default=None,
        help="Apply environment-specific validation rules (e.g. claude-ai strips check)"
    )
    args = parser.parse_args()

    if args.hook:
        hook_path = Path(args.path).resolve()
        if not hook_path.exists():
            print(json.dumps({"error": f"File not found: {args.path}"}), file=sys.stderr)
            sys.exit(1)
        issues = validate_hook(hook_path, probe=not args.no_probe)
        score = calculate_score(issues)
        result = {
            "status": "pass" if score >= 60 else "fail",
            "path": str(hook_path),
            "type": "hook",
            "injects_context": "additionalContext" in hook_path.read_text(errors="replace"),
            "score": score,
            "issues_count": len(issues),
            "critical": [i for i in issues if i.startswith("CRITICAL:")],
            "high": [i for i in issues if i.startswith("HIGH:")],
            "medium": [i for i in issues if i.startswith("MEDIUM:")],
            "low": [i for i in issues if i.startswith("LOW:")],
        }
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["status"] == "pass" else 1)

    if args.agent:
        # Validate agent file
        agent_path = Path(args.path).resolve()
        if not agent_path.exists():
            print(json.dumps({"error": f"File not found: {args.path}"}), file=sys.stderr)
            sys.exit(1)
        issues = validate_agent(agent_path)
        score = calculate_score(issues)
        result = {
            "status": "pass" if score >= 60 else "fail",
            "path": str(agent_path),
            "type": "agent",
            "score": score,
            "issues_count": len(issues),
            "critical": [i for i in issues if i.startswith("CRITICAL:")],
            "high": [i for i in issues if i.startswith("HIGH:")],
            "medium": [i for i in issues if i.startswith("MEDIUM:")],
            "low": [i for i in issues if i.startswith("LOW:")],
        }
        print(json.dumps(result, indent=2))
        sys.exit(0 if result["status"] == "pass" else 1)

    if not os.path.isdir(args.path):
        print(json.dumps({"error": f"Not a directory: {args.path}"}), file=sys.stderr)
        sys.exit(1)

    result = validate_component(args.path, args.strict, target=args.target)
    print(json.dumps(result, indent=2))

    sys.exit(0 if result["status"] == "pass" else 1)
