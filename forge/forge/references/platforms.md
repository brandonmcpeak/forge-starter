---
release: core
---
# Multi-Platform Skill Conversion Reference

Platform-specific paths, formats, and compatibility rules for converting Claude Code
skills to OpenAI Codex, Google Antigravity, and Cursor. (Gemini CLI is still documented
below but **deprecated** — see the banner.)

> ⚠️ **Gemini CLI → Antigravity (individual-tier sunset 2026-06-18).** Google is retiring
> the standalone Gemini CLI individual tier on **2026-06-18** and folding it into **Google
> Antigravity** — the `agy` CLI plus the Antigravity desktop app, sharing one agent harness.
> **For any NEW conversion, target Antigravity, not Gemini CLI.** Gemini CLI rows are retained
> because (a) Gemini Code Assist Standard/Enterprise licenses and paid API keys keep CLI access,
> and (b) already-converted skills still reference these paths. Antigravity keeps Agent Skills,
> hooks, subagents, and extensions (now "plugins"); workspace skills move under `.agents/skills/`
> and MCP config moves to a dedicated `mcp_config.json`. Verify exact paths/flags against Google's
> migration guide (`antigravity.google/docs/gcli-migration`) before relying on them — Antigravity
> is a closed-source rewrite and not all details are public yet.

## Skill Storage Paths

| Platform | Project-Level | User-Level (Global) |
|----------|--------------|---------------------|
| Claude Code | `.claude/skills/{name}/` | `~/.claude/skills/{name}/` |
| OpenAI Codex | `.agents/skills/{name}/` | `~/.agents/skills/{name}/` |
| Gemini CLI | `.gemini/skills/{name}/` | `~/.gemini/skills/{name}/` |
| Antigravity | `.agents/skills/{name}/` (current default; singular `.agent/skills/` kept for back-compat) | **Unconfirmed as of 2026-07-08** — genuinely conflicting across Google's own docs: `~/.gemini/config/skills/`, `~/.gemini/antigravity-cli/skills/` (framed as the separate `agy` CLI's own global path), and a self-contradicting Codelab that uses both. Verify empirically (drop a uniquely-named probe skill, confirm activation) before relying on any single path — do not pick one from docs alone. |
| Cursor | `.cursor/skills/{name}/` | `~/.cursor/skills/{name}/` |

All platforms use the same `SKILL.md` file as the entry point (Agent Skills standard).

## Project Instruction Files

Each platform has a project-level instruction file that acts like a system prompt:

| Platform | File | Max Size | Hierarchy |
|----------|------|----------|-----------|
| Claude Code | `AGENTS.md` instruction body + sibling `CLAUDE.md` containing only `@AGENTS.md` | ~32 KiB | Claude walks the shim files from root + parent dirs + CWD and imports each instruction body |
| OpenAI Codex | `AGENTS.md` | ~32 KiB | Root to CWD (hierarchical) |
| Gemini CLI | `GEMINI.md` | ~32 KiB | Project root |
| Antigravity | `GEMINI.md` | ~32 KiB | Workspace root |
| Cursor | `.cursor/rules/*.mdc` | ~32 KiB | Project root |

**Cursor notes**: Rules use `.mdc` extension with a 3-field YAML frontmatter
(`description`, `globs`, `alwaysApply`). Cursor v2.4+ also reads SKILL.md natively.

**Codex notes**: Supports `AGENTS.override.md` per-directory overrides. Configurable
fallback filenames via `project_doc_fallback_filenames` in config.toml.

**Gemini notes**: Configurable filename via `settings.json` -> `context.fileName` array.
Can natively read AGENTS.md from Codex projects.

## Frontmatter Field Compatibility

### Portable Fields (keep on all platforms)

| Field | Notes |
|-------|-------|
| `name` | Required everywhere (optional on Antigravity, defaults to dirname) |
| `description` | Required everywhere; determines activation |
| `license` | Standard field, universally supported |
| `compatibility` | Environment requirements, universally supported |
| `metadata` | Arbitrary key-value pairs, universally supported |

### Adaptable Fields (platform-specific handling)

| Field | Codex | Gemini | Antigravity | Cursor |
|-------|-------|--------|-------------|--------|
| `allowed-tools` | Keep (supported) | Strip + warn | Strip + warn | Strip + warn |
| `disable-model-invocation` | Move to `openai.yaml` | Strip + warn | Strip + warn | Strip + warn |
| `argument-hint` | Keep | Keep | Keep | Keep |

### Claude-Only Fields (strip with warning)

These fields are Claude Code specific and must be removed for other platforms:

- `context` (fork/isolated subagent mode)
- `agent` (delegate to agent type)
- `hooks` (PreToolUse, PostToolUse, Stop lifecycle)
- `model` (sonnet, opus, haiku, inherit)
- `user-invocable` (slash command visibility)
- `skills` (sub-skill references)
- `memory` (persistent memory paths)

**Warning template**: `"Field '{field}' is Claude Code specific and was removed. {workaround}"`

**Codex note**: Codex parses ONLY `name` and `description`; all other fields are silently
ignored. This means adaptable fields like `allowed-tools` are supported in spec but
effectively ignored by the parser.

## Cursor Rule File Format

Cursor rules (`.cursor/rules/*.mdc`) use a minimal 3-field frontmatter:

```yaml
---
description: "When to activate this rule"
globs: "*.ts,src/**/*.tsx"
alwaysApply: false
---

Rule content in markdown...
```

| Field | Type | Notes |
|-------|------|-------|
| `description` | string | Optional; used by agent for relevance matching |
| `globs` | string | File patterns; triggers when matching files are in chat |
| `alwaysApply` | boolean | If true, always loaded; globs are IGNORED when true |

**Quirk**: If both `alwaysApply: true` AND `globs` are set, globs are ignored.

## Codex Platform Extension: openai.yaml

Codex supports an optional `agents/openai.yaml` file for platform-specific config:

```yaml
interface:
  display_name: "Skill Display Name"

policy:
  # Maps from disable-model-invocation
  allow_implicit_invocation: true
```

### Field Mapping to openai.yaml

| Claude Field | openai.yaml Location | Transform |
|-------------|---------------------|-----------|
| `name` | `interface.display_name` | Title case the kebab-case name |
| `disable-model-invocation` | `policy.allow_implicit_invocation` | Invert boolean |

## MCP Configuration Formats

### Claude Code (.mcp.json)
```json
{
  "mcpServers": {
    "server-name": {
      "command": "npx",
      "args": ["-y", "mcp-server"],
      "env": { "API_KEY": "..." }
    }
  }
}
```

### Codex (config.toml)
```toml
[mcp_servers.server-name]
type = "stdio"
command = "npx"
args = ["-y", "mcp-server"]

[mcp_servers.server-name.env]
API_KEY = "..."
```

### Gemini CLI (settings.json)
```json
{
  "mcpServers": {
    "server-name": {
      "command": "npx",
      "args": ["-y", "mcp-server"],
      "env": { "API_KEY": "..." }
    }
  }
}
```

### Antigravity (mcp_config.json)
```json
{
  "mcpServers": {
    "server-name": {
      "command": "npx",
      "args": ["-y", "mcp-server"]
    }
  }
}
```

### Cursor (mcp.json)
```json
{
  "mcpServers": {
    "server-name": {
      "command": "npx",
      "args": ["-y", "mcp-server"],
      "env": { "API_KEY": "..." }
    }
  }
}
```

**Key differences**: Codex uses TOML with `[mcp_servers]` section. All others use JSON
with `mcpServers` key. Cursor's format is identical to Claude's.

## Antigravity Template Variables

Antigravity supports template variables in skill instructions:
- `{{SKILL_PATH}}` -- resolves to the skill's directory path
- `{{WORKSPACE_PATH}}` -- resolves to the workspace root

When converting, replace hardcoded relative paths (e.g., `./scripts/`) with
`{{SKILL_PATH}}/scripts/` for portability.

## Hook System Comparison

| Aspect | Claude Code | Codex | Gemini/Antigravity | Cursor |
|--------|------------|-------|-------------------|--------|
| **Event count** | 13 | 1 (notify) | Partial (CLI) | 6 (beta) |
| **Blocking** | Yes (exit 2) | No | No | Yes (allow/deny/ask) |
| **Async support** | Yes (v2.1) | No | No | No |
| **Skill-scoped** | Yes (v2.1) | No | No | No |
| **Config file** | settings.json | config.toml | settings.json | hooks.json |

Hook-dependent skills are the **least portable** feature across platforms.

## Activation Modes

| Platform | How Skills Activate |
|----------|-------------------|
| Claude Code | LLM-routed (description matching) or `/skill-name` slash command |
| OpenAI Codex | LLM-routed (description matching) or `$skill-name` mention |
| Gemini CLI | LLM-routed or `/skills` command to list and select |
| Antigravity | LLM-routed based on description matching |
| Cursor | LLM-routed, rule auto-attachment via globs, or `@rule-name` mention |

**Conversion impact**: Trigger phrases in the description work across all platforms.
The `/slash-command` syntax is Claude-specific but the underlying routing mechanism
(description-based matching) is universal.

**Codex routing nuance (single data point, 2026-07-08):** a live test prompting a fresh Codex
session with a phrase that happened to contain a skill's name verbatim got
this self-reported reasoning back: "this session's skill rules auto-activate named skills and
this request names it." That's consistent with name/keyword-triggered activation, not
necessarily the deeper semantic description-matching Claude Code's Skill tool does. Not yet
tested: whether Codex activates a skill from a prompt that matches its description's *intent*
without using the skill's name. Until that's verified, don't assume parity with Claude's
routing depth when porting a skill whose trigger phrases don't include its own name.

## Subagent Comparison

| Platform | Subagent Support | Max Concurrent | Nesting |
|----------|-----------------|---------------|---------|
| Claude Code | Task tool, built-in + custom types | 10 | No |
| OpenAI Codex | **Real, confirmed 2026-07-08** (was wrongly listed as "None" — corrected). Custom agents as TOML files at `~/.codex/agents/*.toml` (`name`/`description`/`developer_instructions`), gated by `[features] multi_agent` in `config.toml`, invoked via the model-facing `multi_agent_v1.spawn_agent` tool. Live-tested: spawn/wait/close all worked against a real custom agent. Invocation is **explicit-only** — Codex does not auto-route by description the way Claude Code does; the model must be told to spawn. | 6 (`agents.max_threads`, default) | **1 level** (`agents.max_depth`, hard default — confirmed both in official docs and by a live nested-spawn test that failed as expected) |
| Gemini CLI | Experimental sub-agents, A2A protocol | Unknown | Unknown |
| Antigravity | **Confirmed 2026-07-08.** `define_subagent` (main agent defines a custom reusable subagent: name/description/system_prompt + tool-permission flags) + `invoke_subagent` (spawns it with isolated context) + `manage_subagents` (list/kill). Async — subagents run concurrently, not blocking the parent. Inherits parent's tool/security permissions, no privilege escalation. | Parallel/async | **10 levels, hard-enforced** (explicit cap "to prevent runaway resource exhaustion") |
| Cursor | Background Agents (Ultra plan only) | Single-level | No |

## Tier Conversion Notes

### Tier 1: Single Skill (SKILL.md only)
- **Converts cleanly** to all platforms
- Just copy SKILL.md with frontmatter adjustments
- Generate platform instruction file from description

### Tier 2: Skill + Scripts
- **Converts well** -- scripts are language-agnostic
- Copy SKILL.md + scripts/ directory
- Verify script paths in instructions match target structure

### Tier 3: Multi-Skill Orchestrator
- **Partial conversion** -- routing table is Claude-specific
- Each sub-skill converts independently
- Main orchestrator needs manual adaptation per platform
- Codex: routing can use `$sub-skill` mention syntax
- Gemini: routing relies on description-based activation
- Cursor: relies on description-based matching

### Tier 4: Full Ecosystem
- **Manual review required** for subagent delegation
- Agents (Task tool) are Claude Code specific
- Scripts and reference files convert cleanly
- Platform instruction files should aggregate key info
- MCP servers need config format conversion

## Platform-Specific Warnings

### Codex
- `allowed-tools` is in the spec but parser ignores it in practice
- **Agent/Task delegation DOES have a real equivalent (corrected 2026-07-08 — see Subagent Comparison above).** Custom sub-agents are TOML files at `~/.codex/agents/*.toml`, gated by `[features] multi_agent`, invoked explicitly (never auto-routed) via `spawn_agent`, capped at nesting depth 1. Porting a Claude Code `~/.claude/agents/*.md` custom subagent means translating its Markdown+YAML-frontmatter content into this TOML's `name`/`description`/`developer_instructions` fields — mechanically portable, but do NOT do this with a blind find-and-replace script: a real port attempt on this machine left mangled prose (a GitHub-repo cross-reference broken by a naive "claude-code" → "Codex" substitution). Review the ported prose for sense, don't just swap the schema.
- `openai.yaml` is optional but recommended for UI metadata
- AGENTS.md supports hierarchical loading (root to CWD) for project scope; global scope reads exactly one file at `~/.codex/AGENTS.md` (or `AGENTS.override.md`), no directory walk, no `@import`-style directive of any kind — Codex's AGENTS.md model is pure concatenation, not import. To share vendor-neutral content with Claude Code, use one `AGENTS.md` source and let Claude's sibling `CLAUDE.md` contain only `@AGENTS.md`. A whole-file symlink is safe only after platform-specific differences have been removed or generated as separate tails.
- AGENTS.override.md can override instructions per directory
- Skill activation may lean on name/keyword matching more than deep semantic description matching (see the Activation Modes section's Codex routing nuance above) — one live data point as of 2026-07-08, not yet stress-tested against a skill invoked by intent alone.

### Gemini CLI (DEPRECATED — individual tier sunsets 2026-06-18; migrate to Antigravity)
- **Deprecated:** prefer the Antigravity target for new conversions. Standard/Enterprise license + paid API keys retain CLI access; everyone else loses it 2026-06-18.
- No `allowed-tools` equivalent -- all tools available by default
- Experimental sub-agents available but not production-ready
- Skills discovered via `.gemini/skills/` path scanning (Antigravity moves these to `.agents/skills/`)
- GEMINI.md is the project instruction file
- Can natively read AGENTS.md via configurable filename setting

### Antigravity
- `name` field is optional in frontmatter (defaults to dirname)
- Workspace skills in `.agents/skills/` (current default — corrected 2026-07-08; singular `.agent/skills/` is back-compat only, not current). Global path is genuinely unconfirmed — see Skill Storage Paths table above; verify empirically rather than trusting any single doc page.
- Supports `{{SKILL_PATH}}` and `{{WORKSPACE_PATH}}` template variables
- Real subagent tools confirmed 2026-07-08: `define_subagent` / `invoke_subagent` / `manage_subagents`, async, 10-level nesting cap. "Agent Manager" / "Mission Control" is the tracking UI for these, not a separate mechanism.
- No `allowed-tools` or skill-scoped hooks
- GEMINI.md vs AGENTS.md reading is contested even in Google's own docs (some pages say both are read, one community test claims GEMINI.md only) — verify with a canary string in your own environment before assuming either.

### Cursor
- Native SKILL.md support since v2.4 (January 2026)
- Rules (`.cursor/rules/*.mdc`) have 3-field frontmatter only
- Background Agents require Ultra/Teams/Enterprise plan
- Single-level subagents only (no nesting)
- 6 hook events (beta) with blocking support
- `globs` + `alwaysApply: true` quirk: globs are ignored
- MCP config format identical to Claude's `.mcp.json`
