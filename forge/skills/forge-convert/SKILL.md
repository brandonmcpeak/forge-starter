---
release: core
name: forge-convert
description: "Makes a version of a skill for another AI app, such as ChatGPT Codex, Gemini or Cursor."
---

# Harness Component Conversion — Multi-Platform

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

## Layer Awareness

This sub-skill operates on **portable layers only** (skill, agent). Hooks, rules, MCP wrappers, and memory configs are Claude-Code-specific surfaces with no direct equivalent on other platforms.

### How to dispatch

1. Resolve the layer from the source path or `--layer <name>`. Reject layers other than `skill | agent`.
2. Load `forge/references/per-layer/convert-skill.md` or `convert-agent.md`.
3. Apply the shared platform-emit logic below.

### Layer applicability for this sub-skill

- ✅ Full: **skill, agent** — both have direct or near-direct analogues on Codex / Gemini / Antigravity / Cursor.
- ❌ Not applicable: **hook, rule, mcp, memory** — these are Claude Code platform surfaces. There is no portable form.

When invoked against hook/rule/mcp/memory, refuse with: "This layer is Claude-Code-specific and has no portable form. If a target platform has an equivalent surface (e.g., Cursor `.cursorrules` for rules), consider hand-porting; Forge does not auto-convert."

Convert Claude Code skills and sub-agents to work on OpenAI Codex, Google Antigravity,
and Cursor while maintaining quality and following each platform's best practices.

> **Gemini CLI is deprecated** (individual tier sunsets 2026-06-18; folded into Google
> Antigravity). Target **Antigravity** for new Google-platform conversions. The `gemini`
> target still emits valid output for Standard/Enterprise-license + paid-API-key users.
> See the `forge/references/platforms.md` banner.

## Process

### Step 1: Read Source Skill

1. Read the source `SKILL.md` and parse frontmatter
2. Detect skill complexity tier (1-4)
3. Inventory all files: scripts/, references/, agents/, sub-skills
4. Identify MCP config (`.mcp.json`) if present

### Step 2: Analyze Platform Compatibility

Run dry-run analysis first:
```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/convert_skill.py" <path> --dry-run --target all
```

Review the compatibility report:
- **Portable fields**: Transfer directly (name, description, license)
- **Adaptable fields**: Need platform-specific handling
- **Claude-only fields**: Will be stripped with warnings

### Step 3: Convert to Target Platforms

Run the conversion:
```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/convert_skill.py" <path> --target codex,gemini,antigravity,cursor --output dist/
```

For MCP config conversion:
```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/convert_skill.py" <path> --target all --output dist/ --include-mcp
```

### Step 4: Handle Claude-Only Features

Features that need manual adaptation per platform:

| Claude Feature | Codex | Gemini/Antigravity | Cursor |
|---------------|-------|-------------------|--------|
| `allowed-tools` | Supported | Remove; all tools available | Remove; no equivalent |
| `context: fork` | No equivalent | No equivalent | No equivalent |
| `hooks` | 1 event (notify) | Partial (CLI) | 6 events (beta) |
| `model` selection | No equivalent | No equivalent | No equivalent |
| `Task` delegation | Break into separate skills | Break into separate skills | Background Agents (Ultra plan) |
| `/slash` commands | `$mention` syntax | Description-based activation | Description-based + `@rule` |
| Sub-skill routing | Separate skills with `$mention` | Separate skills, LLM-routed | Separate skills, LLM-routed |

### Step 5: Validate Converted Skills

Run validation on each generated output:
```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/validate_component.py" dist/codex/<skill-name>/
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/validate_component.py" dist/gemini/<skill-name>/
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/validate_component.py" dist/antigravity/<skill-name>/
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/validate_component.py" dist/cursor/<skill-name>/
```

Fix any critical or high-priority issues before proceeding.

### Step 6: Generate Deployment Report

Present the user with a summary:

```
## Conversion Report: {skill-name}

| Platform | Score | Files | Warnings | Manual Steps |
|----------|-------|-------|----------|-------------|
| Codex | 92% | 4 | 2 | 1 |
| Gemini | 88% | 3 | 3 | 1 |
| Antigravity | 88% | 3 | 3 | 1 |
| Cursor | 88% | 3 | 3 | 1 |

### Generated Files
[list per platform]

### Warnings
[list per platform]

### Manual Steps Required
[list per platform]
```

### Step 7: Generate Multi-Platform Install Script

When converting for all platforms (`--target all`), the script auto-generates
`install-multiplatform.sh` that:
- Auto-detects the current agent platform
- Installs to the correct skill path
- Supports `--platform` flag for explicit selection

## Platform Quick Reference

| Platform | Skill Path | Instruction File | Config Format |
|----------|-----------|-----------------|---------------|
| Claude Code | `.claude/skills/` | `CLAUDE.md` | JSON (`.mcp.json`) |
| OpenAI Codex | `.agents/skills/` | `AGENTS.md` | TOML (`config.toml`) |
| Gemini CLI | `.gemini/skills/` | `GEMINI.md` | JSON (`settings.json`) |
| Antigravity | `.agent/skills/` | `GEMINI.md` | JSON (`mcp_config.json`) |
| Cursor | `.cursor/skills/` | `.cursor/rules/*.mdc` | JSON (`mcp.json`) |

For full platform specs, load `forge/references/platforms.md`.

## Tier Conversion Guidelines

- **Tier 1** (single SKILL.md): Converts cleanly. Auto-convert recommended.
- **Tier 2** (skill + scripts): Converts well. Verify script paths.
- **Tier 3** (multi-skill): Partial. Each sub-skill converts independently. Routing needs manual work.
- **Tier 4** (ecosystem): Manual review required. Subagent delegation needs platform adaptation.
