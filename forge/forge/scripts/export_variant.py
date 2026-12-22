#!/usr/bin/env python3
# release: core
"""
Purpose: Export a Forge skill as a target-environment-specific variant.
Input: Path to skill directory, target environment
Output: JSON report + variant files in dist/<skill>-<target>/
Usage: python3 scripts/export_variant.py /path/to/skill --target claude-ai [--output dist/] [--dry-run]

Supported targets:
  claude-ai   — Flattened single SKILL.md for Claude.ai upload (no filesystem/hooks/scripts).
                Inlines all referenced reference files. Strips Claude Code-only frontmatter.
                Produces dist/<skill>-claude-ai.zip ready to upload.
  (other targets handled by convert_skill.py)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

# Fields that only make sense in Claude Code / filesystem-capable environments
CLAUDE_ONLY_FIELDS = {
    "allowed-tools", "hooks", "agent", "context", "model",
    "memory", "skills", "disable-model-invocation",
}

DEFAULT_MAX_TOKENS = 8000
CHARS_PER_TOKEN = 4  # rough estimate

KNOWN_TARGETS = {"claude-ai", "codex", "gemini", "antigravity", "cursor"}


def parse_frontmatter(content: str) -> tuple[dict[str, Any], str, list[str]]:
    """Parse YAML frontmatter from SKILL.md. Returns (fm, body, warnings)."""
    warnings: list[str] = []
    if not content.startswith("---"):
        return {}, content, ["No frontmatter found — treating as body-only"]

    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content, ["Unclosed frontmatter delimiter"]

    yaml_text = parts[1].strip()
    body = parts[2].strip()
    fm: dict[str, Any] = {}
    current_key = ""
    current_value = ""
    in_multiline = False
    in_list = False
    current_list: list[str] = []

    for line in yaml_text.split("\n"):
        stripped = line.strip()
        if in_multiline:
            if stripped and not re.match(r"^[a-z_-]+:", stripped):
                current_value += " " + stripped
                continue
            fm[current_key] = current_value.strip()
            in_multiline = False
        if in_list:
            if stripped.startswith("- "):
                current_list.append(stripped[2:].strip())
                continue
            fm[current_key] = current_list
            in_list = False
            current_list = []
        match = re.match(r"^([a-z_-]+):\s*(.*)", stripped)
        if match:
            current_key = match.group(1)
            value = match.group(2).strip()
            if value in (">", "|"):
                in_multiline = True
                current_value = ""
            elif value == "":
                in_list = True
                current_list = []
            else:
                fm[current_key] = value.strip('"').strip("'")

    if in_multiline:
        fm[current_key] = current_value.strip()
    if in_list and current_list:
        fm[current_key] = current_list

    return fm, body, warnings


def serialize_frontmatter(fm: dict[str, Any]) -> str:
    """Serialize a dict back to YAML frontmatter string."""
    lines = ["---"]
    for key, value in fm.items():
        if isinstance(value, list):
            lines.append(f"{key}:")
            for item in value:
                lines.append(f"  - {item}")
        elif isinstance(value, str) and "\n" in value:
            lines.append(f"{key}: >")
            for segment in value.split("\n"):
                lines.append(f"  {segment}")
        elif isinstance(value, str) and any(c in value for c in ':#{}[]|>&*!,'):
            lines.append(f'{key}: "{value}"')
        elif isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}")
        else:
            lines.append(f"{key}: {value}")
    lines.append("---")
    return "\n".join(lines)


def find_referenced_refs(body: str, refs_dir: Path) -> list[tuple[str, Path]]:
    """Find reference files linked from SKILL.md body.

    Looks for patterns like:
      - [title](references/foo.md)
      - references/foo.md
      - See `references/foo.md`
    Returns list of (display_name, path) tuples, ordered by mention frequency.
    """
    pattern = re.compile(r"references/([a-z0-9_-]+\.md)", re.IGNORECASE)
    matches = pattern.findall(body)

    # Count mention frequency
    freq: dict[str, int] = {}
    for m in matches:
        freq[m] = freq.get(m, 0) + 1

    # Sort by frequency descending, then alphabetically
    sorted_names = sorted(freq.keys(), key=lambda n: (-freq[n], n))

    result: list[tuple[str, Path]] = []
    for name in sorted_names:
        ref_path = refs_dir / name
        if ref_path.exists():
            display = name.replace(".md", "").replace("-", " ").replace("_", " ").title()
            result.append((display, ref_path))

    return result


def count_tokens(text: str) -> int:
    """Rough token count estimate (~4 chars per token)."""
    return len(text) // CHARS_PER_TOKEN


def build_claude_ai_variant(
    skill_path: Path,
    max_tokens: int = DEFAULT_MAX_TOKENS,
) -> dict[str, Any]:
    """Produce a Claude.ai-compatible flattened variant of a skill.

    Steps:
    1. Parse SKILL.md frontmatter + body
    2. Strip Claude Code-only frontmatter fields
    3. Find referenced reference files, sort by mention frequency
    4. Inline refs into body as ## Appendix sections (until token budget)
    5. Neutralize filesystem/hook instructions in body
    6. Return result dict with SKILL.md content, warnings, and report JSON
    """
    skill_md = skill_path / "SKILL.md"
    if not skill_md.exists():
        return {"status": "error", "message": f"SKILL.md not found in {skill_path}"}

    content = skill_md.read_text()
    fm, body, parse_warnings = parse_frontmatter(content)

    warnings: list[str] = list(parse_warnings)
    stripped_fields: list[str] = []

    # Step 1: Strip Claude Code-only frontmatter fields
    for field in CLAUDE_ONLY_FIELDS:
        if field in fm:
            del fm[field]
            stripped_fields.append(field)

    # Step 2: Strip target/target-envs from output (claude-ai artifact doesn't need them)
    # Keep them as informational comments in the output report but not in the SKILL.md
    target_info = fm.pop("target", "")
    target_envs_info = fm.pop("target-envs", [])
    variants_info = fm.pop("variants", {})

    # Step 3: Add claude-ai-specific compatibility note
    if stripped_fields:
        existing_compat = fm.get("compatibility", "")
        note = "Claude.ai variant — filesystem, hooks, and scripts not available."
        fm["compatibility"] = (note + " " + existing_compat).strip() if existing_compat else note

    # Step 4: Find and inline reference files
    refs_dir = skill_path / "references"
    inlined_refs: list[str] = []
    dropped_refs: list[str] = []
    appendix_sections: list[str] = []

    if refs_dir.exists():
        referenced = find_referenced_refs(body, refs_dir)
        current_tokens = count_tokens(serialize_frontmatter(fm) + "\n\n" + body)

        for display_name, ref_path in referenced:
            ref_content = ref_path.read_text().strip()
            section = f"\n\n## Appendix: {display_name}\n\n{ref_content}"
            section_tokens = count_tokens(section)

            if current_tokens + section_tokens <= max_tokens:
                appendix_sections.append(section)
                inlined_refs.append(ref_path.name)
                current_tokens += section_tokens
            else:
                dropped_refs.append(ref_path.name)
                warnings.append(
                    f"Dropped '{ref_path.name}' — would exceed {max_tokens} token budget "
                    f"({current_tokens + section_tokens} estimated)"
                )

    # Step 5: Neutralize bash dynamic context injection lines
    bash_inject_pattern = re.compile(r"^(.*)`\!`(.+)`(.*)$", re.MULTILINE)
    neutralized_body = bash_inject_pattern.sub(
        r"\1[dynamic context not available in Claude.ai]\3", body
    )
    if neutralized_body != body:
        warnings.append("Dynamic bash context injection lines (!`...`) replaced with placeholders")
    body = neutralized_body

    # Step 6: Warn about scripts/ references
    if re.search(r"python3?\s+scripts/|bash\s+scripts/|scripts/\w+\.py|scripts/\w+\.sh", body):
        warnings.append(
            "Body references scripts/ — these will not work in Claude.ai. "
            "Instructions that call scripts should be converted to inline equivalents or removed."
        )

    # Step 7: Warn about sub-skill references
    if re.search(r"skills/forge-|/forge-\w+", body):
        warnings.append(
            "Body references sub-skills — these are not available in Claude.ai. "
            "The relevant sub-skill content should be inlined or summarized."
        )

    # Assemble final SKILL.md content
    final_body = body + "".join(appendix_sections)
    final_fm_text = serialize_frontmatter(fm)
    final_content = f"{final_fm_text}\n\n{final_body}"

    total_tokens = count_tokens(final_content)
    compatibility_score = _calculate_compat_score(stripped_fields, dropped_refs, warnings)

    return {
        "status": "success",
        "skill_name": fm.get("name", skill_path.name),
        "content": final_content,
        "total_tokens_estimate": total_tokens,
        "max_tokens": max_tokens,
        "compatibility_score": compatibility_score,
        "stripped_fields": stripped_fields,
        "inlined_refs": inlined_refs,
        "dropped_refs": dropped_refs,
        "warnings": warnings,
        "metadata": {
            "original_target": target_info,
            "original_target_envs": target_envs_info,
        },
    }


def _calculate_compat_score(
    stripped_fields: list[str],
    dropped_refs: list[str],
    warnings: list[str],
) -> int:
    """Score how well this skill degrades to Claude.ai (0-100)."""
    score = 100

    # Penalize for each stripped field (some are more impactful than others)
    high_impact = {"hooks", "agent", "context", "skills"}
    medium_impact = {"allowed-tools", "model", "memory"}

    for field in stripped_fields:
        if field in high_impact:
            score -= 10
        elif field in medium_impact:
            score -= 5
        else:
            score -= 2

    # Penalize for dropped refs
    score -= len(dropped_refs) * 8

    # Penalize for script/sub-skill warnings
    script_warnings = sum(1 for w in warnings if "scripts/" in w or "sub-skill" in w)
    score -= script_warnings * 5

    return max(0, min(100, score))


def export_claude_ai(
    skill_path: Path,
    output_dir: Path,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Export a Claude.ai variant and write output files."""
    result = build_claude_ai_variant(skill_path, max_tokens=max_tokens)
    if result["status"] == "error":
        return result

    skill_name = result["skill_name"]
    out_dir = output_dir / f"{skill_name}-claude-ai"

    if dry_run:
        result["output_dir"] = str(out_dir)
        result["dry_run"] = True
        return result

    # Write files
    out_dir.mkdir(parents=True, exist_ok=True)
    skill_md_out = out_dir / "SKILL.md"
    skill_md_out.write_text(result["content"])

    # Copy content-only assets (templates, prompts — not scripts or sub-skills)
    assets_src = skill_path / "assets"
    if assets_src.exists():
        assets_dst = out_dir / "assets"
        assets_dst.mkdir(exist_ok=True)
        for asset in assets_src.rglob("*"):
            if asset.is_file() and asset.suffix in (".md", ".txt", ".json"):
                rel = asset.relative_to(assets_src)
                dst = assets_dst / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(asset.read_text())

    # Write report JSON
    report = {k: v for k, v in result.items() if k != "content"}
    (out_dir / "export-report.json").write_text(json.dumps(report, indent=2))

    # Create zip
    zip_path = output_dir / f"{skill_name}-claude-ai.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in out_dir.rglob("*"):
            if f.is_file():
                zf.write(f, f.relative_to(out_dir))

    result["output_dir"] = str(out_dir)
    result["zip_path"] = str(zip_path)
    result["files_created"] = [
        str(p.relative_to(output_dir)) for p in out_dir.rglob("*") if p.is_file()
    ] + [f"{skill_name}-claude-ai.zip"]

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Export a Forge skill as a target-environment-specific variant"
    )
    parser.add_argument("path", help="Path to skill directory containing SKILL.md")
    parser.add_argument(
        "--target",
        required=True,
        choices=sorted(KNOWN_TARGETS),
        help="Target environment to export for",
    )
    parser.add_argument(
        "--output",
        default="dist",
        help="Output directory (default: dist/)",
    )
    parser.add_argument(
        "--max-tokens",
        type=int,
        default=DEFAULT_MAX_TOKENS,
        help=f"Token budget for Claude.ai SKILL.md body (default: {DEFAULT_MAX_TOKENS})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report what would be produced without writing files",
    )
    args = parser.parse_args()

    skill_path = Path(args.path).resolve()
    if not skill_path.is_dir():
        print(json.dumps({"status": "error", "message": f"Not a directory: {args.path}"}),
              file=sys.stderr)
        sys.exit(1)

    output_dir = Path(args.output).resolve()

    if args.target == "claude-ai":
        result = export_claude_ai(skill_path, output_dir, args.max_tokens, args.dry_run)
    else:
        print(json.dumps({
            "status": "not_implemented",
            "message": f"Target '{args.target}' is handled by convert_skill.py, not export_variant.py",
        }), file=sys.stderr)
        sys.exit(1)

    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] in ("success", "dry_run") else 1)
