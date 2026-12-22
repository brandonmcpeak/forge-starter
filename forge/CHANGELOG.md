---
release: core
---
# Changelog

## v1.2.0 — 2026-12-22

- **One core file for every AI tool.** What a person says about themselves, and every rule they approve, goes in one plain file,
  `AGENTS.md` in their My AI folder (it was called My Claude). It names no tool. Each tool gets a few lines that point to it.
- **Claude Code, ChatGPT Codex and Google Antigravity** are pointed at that file by a second small script, `connect.sh` and
  `connect.ps1`. What stands in a tool's own instructions already is kept byte for byte, going in and coming out.
- **Any AI that lives in an account,** such as Microsoft Copilot Cowork or Claude in a chat, gets one page:
  `cold-start/any-ai/Forge-Starter.md`. It does the setup talk, the problem log, rules, notes and new skills with nothing installed.
- **Setup asks which other AI tools they use,** and connects each one. "I use another AI too" does it later.
- **Five everyday skills,** in every tool and in the one page: plan with me, look it up, sound like me, plan my week, after a call.
- **More rules to pick from,** ready-made and in plain words: "show me more rules".
- **An update from 1.1.0 keeps every word.** The older folder keeps its name, and what is written there stays the only copy.
- **Undo asks one thing more:** whether their AI tools keep following their words, or stop too.
- **Words written between Forge's own few lines are never lost.** If anyone writes there, all of it goes into My AI, in "Saved from the
  starter", before those lines are replaced or taken out, and the script says where. An empty instructions file of theirs stays too.
- **A ZIP for Claude's own skill upload,** `Forge-Starter-Claude-skill.zip`: the same one page, in the folder that upload asks for.
- **New setups start with three rules** the person can take out: say so when not sure, check before saying done, say so when they seem wrong.

## v1.1.0 — 2026-12-21

- **The Forge starter:** a folder a person opens in the Claude app, says "set me up", and can undo with one sentence. Mac and
  Windows. No terminal, Python, Node or Git.
- **The loop is joined up:** "log that" (`forge-aiops`) leads to "fix it" (`fix-this`), which writes a rule new chats follow.
- **New rules reach every chat.** They go in `~/.claude/rules/my-claude/`, which Claude Code loads by itself. The
  `rules-conditional/` folder is used only where a setup has its own router for it.
- **Every command works without Python,** by hand from `forge/references/without-python.md`, and from any folder.
- **Setup** starts from nothing by default, no longer needs Git, keeps one memory instead of two, adds nothing twice, says that
  new skills need a new chat, and ends with what was added, how to undo it, and what to try next.
- `install.sh --uninstall` also removes the folders it left empty.

## v1.0.0 — 2026-06-16

First Forge release: an any-harness-component builder covering all six harness layers —
hooks, rules, skills, agents, MCP wrappers, and memory configs. The Harness-Advisor meta-skill
(`forge-triage`) classifies new logic into one of the six buckets and recommends an action.

### The builder

- Orchestrator skill `forge` (the `/forge` entry point) plus 10 verb sub-skills: `forge-triage`,
  `forge-plan`, `forge-build`, `forge-review`, `forge-evolve`, `forge-eval`, `forge-benchmark`,
  `forge-publish`, `forge-convert`, `forge-upstream-eval`.
- 18 specialist agents (uniform `forge-*` prefix): the 6 per-layer writers plus the analysis and
  synthesis-panel agents.
- Scaffold templates for all six layers under `forge/assets/templates/`.
- ~45 per-layer reference dossiers under `forge/references/per-layer/`.
- A `release:` tag on every file: `core` ships, anything else stays behind (enforced by the source repo's
  release-tag check); `forge/scripts/coherence_check.sh` ships as the cold-clone acceptance gate.
- Multi-platform conversion (Codex / Gemini / Antigravity / Cursor) via `forge-convert`.

### The adopter kit (`cold-start/`)

- The `forge-intake` wizard (git-first → audit → recommend → consent → enhance), a visual decision
  surface, a two-store memory system, genericized conditional rules, a handoff skill, and an AIOps
  log — applied onto an existing `~/.claude` only on consent, never overwriting what you already run.

### Provenance

- Fork-and-rebrand of [AgriciDaniel/skill-forge](https://github.com/AgriciDaniel/skill-forge) (MIT).
  See `UPSTREAM.md`.
