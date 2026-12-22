---
release: core
---
# Target Environments Reference

Capability matrix for Forge's target-environment-aware build pipeline. Every skill
built by Forge declares a `target` and `target-envs` in its frontmatter. This file
governs what is allowed, stripped, or warned per environment.

## Capability Matrix

| Capability | Claude.ai | Claude Code | Cowork¹ | Codex | Gemini | Antigravity | Cursor |
|---|---|---|---|---|---|---|---|
| **Filesystem access** | No | Yes | Yes | Yes | Yes | Yes | Yes |
| **Hooks** | No | Yes (15 events) | Partial² | 1 event (notify) | Partial (CLI) | No | 6 events (beta) |
| **Scripts (bash/python)** | No | Yes | Yes | Yes | Yes | Yes | Yes |
| **Sub-skills (`skills/`)** | No | Yes | Yes | Limited | Limited | Limited | Limited |
| **MCP servers** | No | Yes | Yes | Yes | Yes | Yes | Yes |
| **Task tool / subagents** | No | Yes (10 parallel) | No³ | No | Experimental | Yes (Agent Manager) | Ultra plan only |
| **`allowed-tools` respected** | No | Yes | Partial | Spec only⁴ | No | No | No |
| **Multi-file references** | No (inline only) | Yes | Yes | Yes | Yes | Yes | Yes |
| **Dynamic context (`!` bash)** | No | Yes | Yes | No | No | No | No |
| **`$ARGUMENTS` substitution** | No | Yes | Yes | Limited | Unknown | Unknown | Unknown |
| **Slash command (`/name`)** | Yes (limited) | Yes | Yes | `$name` mention | `/skills` list | Description match | `@rule-name` mention |

¹ Cowork maps to Claude Code capabilities for Forge v0.1. Dedicated column added in v0.2 once capability differences are characterized.
² Cowork hooks: status TBD — assumed equivalent to Claude Code.
³ Cowork Task tool / subagents: not supported based on current understanding.
⁴ Codex `allowed-tools` is in spec but the parser ignores it in practice.

## Target Values

```yaml
target: claude-code        # single primary target
target-envs:               # all supported targets for this skill
  - claude-ai
  - claude-code
  - cowork
  - codex
  - gemini
  - antigravity
  - cursor
  - all                    # shorthand for all environments
```

**`target`** = primary intended execution environment. Determines the default build output
and what validation rules apply strictest.

**`target-envs`** = all environments the skill should be buildable for. Drives which
variant exports are valid (`/forge convert --target claude-ai`).

## Variant Transform Rules

When `export_variant.py` produces an environment-specific variant, these transforms apply:

### Claude.ai variant

Strip from frontmatter:
- `allowed-tools` — no tool-restriction concept
- `hooks` — no hook system
- `agent` — no agent delegation field
- `context` — no fork/isolated subagent
- `model` — model selection not respected
- `memory` — no persistent memory paths
- `skills` — no sub-skill references
- `disable-model-invocation` — Claude.ai always model-invoked

Transform body:
- Inline all `references/*.md` files linked from SKILL.md as `## Appendix: <name>` sections
  (sorted by mention frequency; drop least-mentioned if over `max-tokens` limit)
- Convert any `!`-prefixed bash injection lines to static placeholder comments
- Replace sub-skill delegation instructions with flattened inline equivalents
- Remove `scripts/` call instructions (append warning in export JSON)
- Strip any `~/.cache/`, `~/.claude/`, file path operations from instructions

Output: single `SKILL.md` + content-only assets (templates, prompts). Zipped.

### Codex variant
- Strip: `hooks`, `agent`, `context`, `memory`, `skills`
- Keep: `allowed-tools` (in spec), `disable-model-invocation` → move to `openai.yaml` as `allow_implicit_invocation` (inverted)
- Name: title-case in `openai.yaml` `interface.display_name`

### Gemini / Antigravity variants
- Strip: `allowed-tools`, `hooks`, `agent`, `context`, `model`, `memory`, `skills`
- Antigravity: replace hardcoded relative paths with `{{SKILL_PATH}}/scripts/`
- **`gemini` is deprecated** — Google retires the Gemini CLI individual tier on 2026-06-18 and folds it into Antigravity. Treat `antigravity` as the canonical Google target for new conversions; keep `gemini` only for Standard/Enterprise-license or paid-API-key consumers. See `platforms.md` banner.

### Cursor variant
- Strip: `allowed-tools`, `hooks`, `agent`, `context`, `model`, `memory`, `skills`
- Also produce: `.cursor/rules/<skill-name>.mdc` with 3-field frontmatter (`description`, `globs`, `alwaysApply`)

## Tier Compatibility Warnings

Certain tier/environment combinations are valid but degrade:

| Tier | Claude.ai | Warning |
|---|---|---|
| Tier 1 | ✅ Full support | None |
| Tier 2 (+ scripts) | ⚠️ Degrades | Scripts stripped — inline equivalent or remove |
| Tier 3 (multi-skill) | ⚠️ Degrades | Flattens to Tier 1 — review flattened output carefully |
| Tier 4 (full ecosystem) | ⚠️ Degrades | Significant information loss — flatten reviews required for each sub-skill |

Forge's `export_variant.py` reports a `compatibility_score` (0–100) in its JSON output.
Scores below 60 trigger a warning; scores below 40 block publishing unless `--force` is passed.

## Validation Rules by Target

`validate_component.py --target <env>` applies these additional checks:

**claude-ai:**
- SKILL.md body ≤ 8,000 tokens after reference inlining (error if exceeded)
- No `allowed-tools`, `hooks`, `scripts`, `skills` frontmatter keys (error)
- No `!`-prefixed bash injection lines in body (warning)
- Description must work with zero context about filesystem (guidance check)

**claude-code (default):**
- Standard validation: frontmatter schema, 3–5 triggers, target field present
- `allowed-tools` values checked against known tool names (warning on unknown)
- Hooks schema validated if present

**All targets:**
- `target` field must be present and match a known value
- `target-envs` list must include `target` value
- `name` matches directory name

## Frontmatter Reference

See `references/frontmatter-spec.md` for full field documentation including the
`target`, `target-envs`, and `variants` fields added in Forge v0.1.
