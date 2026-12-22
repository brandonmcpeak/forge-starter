---
release: core
---
# Convert for skill components

## When this applies
Convert a Claude Code skill to OpenAI Codex / Google Antigravity / Cursor / Claude.ai. (Gemini CLI is deprecated — individual tier sunsets 2026-06-18, folded into Antigravity; still emits valid output for Standard/Enterprise + paid-API-key users. See `../platforms.md` banner.)

## Inputs needed
- Source SKILL.md
- Target platform: codex | gemini | antigravity | cursor | claude-ai
- Platform-specific spec docs

## Step-by-step
1. Read source SKILL.md + references + scripts.
2. For codex: emit `openai.yaml` + body adapted to OpenAI Skill format.
3. For gemini: emit `GEMINI.md` with Gemini-specific frontmatter.
4. For antigravity / cursor: emit `AGENTS.md` / `.cursorrules`.
5. For claude-ai: flatten the multi-file structure into a single SKILL.md with inlined references.
6. Run a compatibility report: features unsupported on target, suggested workarounds.

## Pitfalls
- Assuming MCP tools port directly — most platforms have different tool schemes.
- Skipping the compatibility report — silent omissions break the converted skill.
- Flattening references inline for claude-ai but exceeding the size limit.

## See also
- [[review-skill]]
- [[publish-skill]]
