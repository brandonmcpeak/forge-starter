---
release: core
---
# Forge: Claude Code harness builder + cold-start kit

## What this repo is

Forge is two things in one repo:

1. A **guided cold start** (`cold-start/`) that sets up a Claude Code harness on top of an existing
   `~/.claude`: eight house rules, starter templates, working notes, a handoff skill, a visual
   decision-surface, and a problem log with its fix step, all applied on consent by `forge-intake`.
   This is the adopter path. It also comes as a starter folder for people who never open a terminal
   (STRUCTURE.md section 6).
2. A **6-layer harness builder** (`forge/` + `skills/` + `agents/`) that scaffolds, reviews, and
   evolves any harness component: hooks, rules, skills, agents, MCP wrappers, and memory.

It follows the Agent Skills open standard, the 3-layer architecture (directive / orchestration /
execution), and the Defense-in-Depth frame (Hooks > Skills > Rules).

## Getting started

- **Want to build something** (a skill, hook, rule, agent, MCP wrapper, or memory config)? Start with
  `/forge triage "<what you want>"`; it routes you to the right layer. This is the builder path and it
  does not require the cold start first.
- **Want to set up a whole harness?** Run `/forge-intake` for the guided, consent-based setup, or read
  `cold-start/templates/which-pieces-to-adopt.md` for the manual path. This is the adopter path.

## Structure

```
forge/          Main orchestrator skill (the /forge entry point): SKILL.md, references/, scripts/, assets/templates/
skills/         The 11 verb sub-skills: forge-triage, forge-plan, forge-build, forge-review, forge-evolve, forge-eval, forge-benchmark, forge-publish, forge-convert, forge-upstream-eval, forge-track
agents/         19 specialists (18 with the uniform forge-* prefix + ai-fde-redteam, the AI-FDE seed): the 6 layer writers, the analysis and synthesis-panel agents, and the AI-FDE red-team
cold-start/     The adopter kit: skills/{forge-intake, forge-aiops, fix-this, handoff, visual-decision-surface}/, always-on/, home-base/, starter-folder/, rules-conditional/, templates/, memory/, WORKSHOP_AGENDA.md
examples/       markdown-link-checker (the acceptance-test fixture demoed in the workshop)
install.sh      Symlink installer (creates the /forge* symlinks; target-guarded)
```

The two halves: the builder (`forge/` + `skills/` + `agents/`) is what you use to create
components; the adopter kit (`cold-start/`) is what the wizard sets up on your machine. The source
tree also carries build-only directories (a staging area, the publish output, and the upstream-tracking
tooling) that are not in the public cut. See STRUCTURE.md section 3 for the full ship/no-ship map.

## The 6 layers

| Layer | Where it lives | When to use |
|---|---|---|
| **hook** | `~/.claude/hooks/<event>.js` | Deterministic enforcement: block destructive ops, inject context, gate completion |
| **rule** | `~/.claude/rules/my-claude/<topic>.md` (or `~/.claude/rules-conditional/<topic>.md` where a rule router exists) | Declarative constraints the model reads and applies |
| **skill** | `~/.claude/skills/<name>/SKILL.md` | Procedural workflows triggered by intent or `/<command>` |
| **agent** | `~/.claude/agents/<name>.md` | Specialist sub-agents with scoped tools and context isolation |
| **mcp** | MCP-wrapper skill | Verdict-not-data wrapper over an MCP server's raw output |
| **memory** | `AGENTS.md` (Claude loads it through the sibling `CLAUDE.md` shim) / `WORKING-CONTEXT.md` + memory files | Working memory and long-term memory |

For routing decisions (which layer a new piece of logic belongs in), run `/forge triage <intent>`: the
Harness-Advisor implements the 6-bucket decision tree.

## Commands

`/forge` is the command namespace; every sub-command below is `/forge <verb>`.

| Command | Purpose |
|---------|---------|
| `/forge-intake` | Setup, undo, and "what can you do?"; also merges Forge onto a setup you already run |
| `/forge` | Interactive component wizard (runs triage first) |
| `/forge triage <intent>` | Phase-0 6-bucket Harness-Advisor: classify new logic to a layer + recommend an action |
| `/forge plan <domain>` | Design architecture for a new component |
| `/forge build --layer <hook\|rule\|skill\|agent\|mcp\|memory> --name <name>` | Scaffold any layer (defaults to skill) |
| `/forge review <path>` | Audit any component (0-100 score + security + optional panel) |
| `/forge evolve <path>` | Improve a component from feedback |
| `/forge eval <path>` | Run the eval pipeline |
| `/forge benchmark <path>` | Variance analysis (skill/agent) |
| `/forge publish <path>` | Package for distribution |
| `/forge convert <path>` | Convert to Codex / Gemini / Antigravity / Cursor / Claude.ai |
| `/forge upstream-eval` | Check donor repos for new patterns to adopt |

## Key principles

1. **Defense-in-Depth.** Hooks (deterministic) > Skills (procedural) > Rules (declarative). Pick the
   right layer; the Harness-Advisor codifies the choice.
2. **Progressive disclosure.** Metadata always loaded; instructions on activation; resources on demand.
3. **Description is king.** The YAML description field determines when a skill activates.
4. **3-layer architecture.** Directives (SKILL.md) + orchestration (Claude) + execution (scripts).
5. **Self-annealing.** Learn from failures; fold discoveries back into the component.
6. **Simplicity first.** Start at Tier 1; climb tiers only when the work demands it.
7. **Subagent isolation is real.** Writer sub-agents bypass parent hooks, so embed output-discipline
   reminders inline in every writer prompt and run the validator pass after.

## Maintaining / contributing

- Validate a component after changes: `python3 forge/scripts/validate_component.py <path>`.
- Keep SKILL.md files under ~500 lines; reference files focused (under ~200 lines); scripts carry a
  docstring, a CLI, and JSON output; kebab-case directory names; never put a README.md inside a skill
  folder.
- Publishing the public subset (source-tree maintainers): every taggable file carries `release: core`
  or a private tag that keeps it behind; the source repo's publish tooling (a script that is not in
  the distribution) extracts the `core` subset and runs the portability check. `forge/scripts/coherence_check.sh`
  (which ships) is the cold-clone acceptance gate run against the cut.
