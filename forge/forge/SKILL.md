---
release: core
name: forge
description: "The front desk for making something new for Claude: a rule, a skill, a helper or an automatic step. Use when they want one, or are not sure what would help. Picks the right forge-* command."
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash
  - Write
  - Edit
  - WebFetch
metadata:
  version: 1.3.1
  last_updated: 2026-12-08
  last_evolution: "2026-12-08: meta-skill change gate (scripts/meta_skill_gate.py: reach check per commit, background cross-lineage review on new capability); its first review's fixes: runtime rule gains a separate-sessions branch, triage loads bucket-decision-tree Q5. Prior: 2026-12-04 (1.3.0): agent-team shapes in patterns.md. Prior: 2026-12-03: rule layer load scopes (router | shape | subtree-lazy | subtree-eager | always) with checked native copies via scripts/rules_sync.py; changelog in references/changelog.md. Prior: 2026-10-02: loop-design capability — composite LOOP frame over the six layers (triage / plan / review), loop-design references, loop-spec + plist templates, loop_receipt.py. Prior: scope-expanded to all 6 harness layers."
---

# Forge — Ultimate Claude Code Harness-Component Builder

> **Forge folder:** `${CLAUDE_SKILL_DIR}/..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

Build production-grade Claude Code harness components across all 6 layers — hooks,
rules, skills, agents, MCP wrappers, and memory configs — following the Agent Skills
open standard, the 3-layer architecture (directive / orchestration / execution), and
the Defense-in-Depth operating frame (Hooks > Skills > Rules).

## 6-Layer Scope

Forge generalizes a single-purpose skill-builder surface to cover every
layer that shapes Claude Code agent behavior. Each sub-skill resolves the target
layer from user intent (or `--layer <name>` flag) and loads
`forge/references/per-layer/<verb>-<layer>.md` for layer-specific guidance.

| Layer | Where it lives | When to use |
|---|---|---|
| **hook** | `~/.claude/hooks/<event>.js`, or with no Node a `"type": "prompt"` hook in `~/.claude/settings.json` | Deterministic enforcement: block destructive ops, inject context, gate completion |
| **rule** | the rule home: "My rules" in the `AGENTS.md` of the person's My AI folder, or `~/.claude/rules/my-claude/<topic>.md` without one, or `~/.claude/rules-conditional/<topic>.md` where a rule router exists | Declarative constraints the model reads and applies; persistent norms |
| **skill** | `~/.claude/skills/<name>/SKILL.md` | Procedural workflows triggered by intent or `/<command>` |
| **agent** | `~/.claude/agents/<name>.md` | Specialist sub-agents with scoped tools and context isolation |
| **mcp** | MCP wrapper skill in `~/.claude/skills/` | Verdict-not-data wrapper around an MCP server's raw output |
| **memory** | `AGENTS.md` / `MEMORY.md` | Cross-session facts, prefs, and orientation; Claude loads each `AGENTS.md` through a sibling `CLAUDE.md` containing only `@AGENTS.md`. A setup that has only a `CLAUDE.md` keeps it: add the fact there |

**Loops — a composite frame over the six (2026-10-02).** Logic that runs, repeats or advances a stage without a prompt per step (a launchd job, a scheduled task, a file-drop trigger, a ritual-fired card, an explicit `/goal` / `/loop`) is a LOOP. Its parts live in several layers plus the repo that owns the work, so triage asks the loop question first and then routes each part to its layer. Forge triages, plans (a loop spec), builds the glue (plist, prompt file, registry row, receipt gate) and reviews loops; the owning repo or the shared loop runner owns the runner code. Entry: `forge/references/per-layer/triage-loop.md`; doctrine: `forge/references/loop-design/`; receipt: `forge/scripts/loop_receipt.py`.

Phase-0 routing is handled by `forge-triage` (the Harness-Advisor) — see
the routing table below or invoke `/forge triage <intent>` directly.

See `forge/references/6-layer-taxonomy.md` for the full taxonomy.

### Scope

Forge builds components for the six layers above, plus the loops that combine them. A request for a single prompt, a prompt chain or a chatbot is not built here yet: say so plainly, and where this setup has a prompt standard (`prompt_standard=` in `forge/assets/local-setup.txt`), use that as the home for it.

## Quick Reference

| Command | What it does |
|---------|-------------|
| `/forge` | Interactive skill creation wizard (runs triage first) |
| `/forge triage <intent>` | Phase-0 check: does this skill already exist? |
| `/forge plan <domain>` | Architecture and design planning |
| `/forge build <name>` | Scaffold and build a skill from plan |
| `/forge build --no-triage <name>` | Build, skipping triage gate |
| `/forge review <path>` | Audit an existing skill for quality |
| `/forge review --panel <path>` | Review with full synthesis panel |
| `/forge evolve <path>` | Improve skill based on feedback/issues |
| `/forge eval <path>` | Run eval pipeline to test skill quality |
| `/forge eval --decisions <manifest>` | Decision graduation: score which classes of an operator's logged decisions may auto-apply |
| `/forge benchmark <path>` | Benchmark skill with variance analysis |
| `/forge publish <path>` | Package and prepare for distribution |
| `/forge convert <path>` | Convert skill to Codex/Gemini/Antigravity/Cursor |
| `/forge convert --target claude-ai <path>` | Export flattened Claude.ai variant |
| `/forge upstream-eval` | Check donor repos for new patterns to adopt |
| `/forge track enroll <cap>` | Enroll a capability into the maturation loop (learning / active mode) |
| `/forge track check <cap>` | Surface a graduation decision when the gate is met (also: `status`, `graduate`) |

## Orchestration Logic

### Interactive Mode (`/forge`)

Walk the user through the full skill creation lifecycle. Never ask them to pick a layer or a tier: decide it, and say it in plain words.

1. **Discovery**: Ask about the domain, use cases, and target users
2. **Architecture**: Determine skill complexity tier and design structure
3. **Build**: Generate all files following chosen template
4. **Review**: Validate structure, frontmatter, triggers, and quality
5. **Eval**: Run eval pipeline with assertions and grading
6. **Benchmark**: Measure pass rate, time, tokens with variance analysis
7. **Iterate**: Refine based on eval results and feedback

### Command Routing

For specific commands, load the relevant sub-skill:
- `/forge triage` -> `skills/forge-triage/SKILL.md` (Phase-0 gate)
- `/forge plan` -> `skills/forge-plan/SKILL.md`
- `/forge build` -> `skills/forge-build/SKILL.md` (runs triage first unless --no-triage)
- `/forge review` -> `skills/forge-review/SKILL.md` (add --panel for synthesis panel)
- `/forge evolve` -> `skills/forge-evolve/SKILL.md`
- `/forge eval` -> `skills/forge-eval/SKILL.md`
- `/forge benchmark` -> `skills/forge-benchmark/SKILL.md`
- `/forge publish` -> `skills/forge-publish/SKILL.md`
- `/forge convert` -> `skills/forge-convert/SKILL.md`
- `/forge upstream-eval` -> `skills/forge-upstream-eval/SKILL.md`
- `/forge track` -> `skills/forge-track/SKILL.md` (enroll | status | check | graduate — the maturation loop)

## Skill Complexity Tiers

Detect the appropriate tier based on user's description:

### Tier 1: Single Skill (1 SKILL.md)
- Simple workflow or document generation
- No sub-skills or subagents needed
- Under 200 lines of instructions
- **Template**: `assets/templates/skill/minimal.md`

### Tier 2: Skill + Scripts (SKILL.md + scripts/)
- Needs deterministic execution (validation, data processing)
- Python/Bash scripts for fragile operations
- **Template**: `assets/templates/skill/workflow.md`

### Tier 3: Multi-Skill Orchestrator (main + sub-skills)
- Complex domain with multiple distinct workflows
- Main skill routes to specialized sub-skills
- Shared references across sub-skills
- **Template**: `assets/templates/skill/multi-skill.md`

### Tier 4: Full Ecosystem (orchestrator + sub-skills + agents + scripts)
- Enterprise-grade skill with parallel subagent delegation
- Multiple execution scripts for deterministic tasks
- Industry templates and reference knowledge
- **Template**: `assets/templates/skill/ecosystem.md`

## Core Principles (Enforce in ALL generated skills)

### 1. Progressive Disclosure (3 Levels)
- **Level 1 (frontmatter)**: Always in system prompt. Name + description only (~50-100 tokens)
- **Level 2 (SKILL.md body)**: Loaded on activation. Core instructions (<500 lines, <5000 tokens)
- **Level 3 (references/scripts/assets)**: Loaded on-demand. Detailed knowledge and execution

### 2. Description is King
The `description` field determines when the skill activates. It MUST contain:
- WHAT the skill does (capabilities)
- WHEN to use it (trigger phrases users would say)
- Key domain keywords for matching

Read `references/description-guide.md` for the complete framework.

### 3. The 3-Layer Architecture
- **Layer 1 (Directive)**: SKILL.md instructions, reference files = the "what"
- **Layer 2 (Orchestration)**: Claude's routing and decision-making = the "how"
- **Layer 3 (Execution)**: Scripts in scripts/ = the "do"

Push deterministic work into scripts. Keep probabilistic decisions in instructions.

### 4. Naming Conventions
- Skill folder: `kebab-case` (lowercase + hyphens only)
- Name field must match folder name exactly
- Sub-skills: `{parent}-{child}` (e.g., `seo-audit`, `ads-google`)
- Agents: `agents/{skill}-{role}.md` (e.g., `agents/seo-technical.md`)
- No "claude" or "anthropic" in skill names (reserved)

### 5. File Rules
- Required: `SKILL.md` (exact case)
- No `README.md` inside skill folders
- No XML angle brackets in frontmatter
- Reference files: focused, small, loaded on-demand
- Scripts: atomic, testable, well-documented

## Quality Gates

Before marking any generated skill as complete, all gates must pass:

**Structural gates** (`validate_component.py` — always run):
- [ ] SKILL.md exists with valid YAML frontmatter
- [ ] Name is valid kebab-case (1-64 chars)
- [ ] Description includes WHAT + WHEN + keywords (<1024 chars)
- [ ] 3–5 quoted trigger phrases in description (hard rule — Usability agent gate)
- [ ] `target` field present (claude-code | claude-ai | cowork | ...)
- [ ] No XML tags in frontmatter
- [ ] SKILL.md body under 500 lines
- [ ] Scripts have docstrings, argparse CLI, JSON output

**Security gate** (`security_scan.py` — blocks publish on HIGH):
- [ ] No hardcoded secrets, tokens, or credentials
- [ ] No `curl|bash`, `eval$(...)`, `rm -rf /` patterns
- [ ] Run: `python3 "${CLAUDE_SKILL_DIR}/scripts/security_scan.py" <path>`

**Synthesis panel** (`panel_review.py` — Tier 3–4 always, Tier 1–2 with --panel):
- [ ] Design agent: APPROVE
- [ ] Usability agent: APPROVE
- [ ] Evolution agent: APPROVE (timelessness ≥7)
- [ ] Script agent: APPROVE (if scripts/ present)
- [ ] Run: `python3 "${CLAUDE_SKILL_DIR}/scripts/panel_review.py" <path> [--panel]`

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/validate_component.py" <path>` to verify structural gates programmatically.

## Reference Files

Load on-demand as needed -- do NOT load all at startup:
- `references/anatomy.md` -- Skill file structure, naming rules, agent format
- `references/patterns.md` -- Proven workflow patterns, plus agent-team shapes and the runtime rule (loaded by `forge-plan` Step 4a)
- `references/frontmatter-spec.md` -- YAML frontmatter specification (skills)
- `references/description-guide.md` -- Writing trigger-optimized descriptions
- `references/testing-guide.md` -- Testing methodology and checklist
- `references/pro-agent.md` -- 3-layer architecture deep dive
- `references/tools-reference.md` -- All tool names, permission patterns, MCP
- `references/hooks-reference.md` -- Hook events, types, quality gate patterns
- `references/skills-activation.md` -- Skill discovery, activation, advanced features
- `references/platforms.md` -- Platform specs and conversion rules

## Sub-Skills

This skill orchestrates 11 specialized sub-skills:

1. **forge-triage** -- Phase-0 duplication gate (runs before plan/build)
2. **forge-plan** -- Architecture design and use case planning
3. **forge-build** -- Scaffold and generate skill files
4. **forge-review** -- Audit and validate existing skills
5. **forge-evolve** -- Improve skills based on feedback
6. **forge-eval** -- Run eval pipeline with assertions and grading
7. **forge-benchmark** -- Benchmark performance with variance analysis
8. **forge-publish** -- Package and prepare for distribution
9. **forge-convert** -- Convert skills for Codex, Antigravity, Cursor, Claude.ai (Gemini CLI deprecated → Antigravity, sunset 2026-06-18)
10. **forge-upstream-eval** -- Gap-analysis against donor/spec-authority repos
11. **forge-track** -- The capability maturation loop: enroll → capture → attest → gate → graduate (working name, provisional)

## Extended Reference Files

Additional references (Forge v0.1 additions — load on-demand):
- `references/target-environments.md` -- Capability matrix: 7 targets × 8 capabilities
- `references/frontmatter-spec.md` -- Extended spec with target, target-envs, variants fields
- `references/triage-gates.md` -- Phase-0 triage decision tree and confidence thresholds
- `references/synthesis-panel.md` -- Multi-agent panel: agents, timelessness gate, iteration limit
- `references/thinking-lenses.md` -- 11 analytical perspectives for design and review
- `references/security-scan.md` -- Security gate patterns, severity levels, resolution guide
- `references/staleness-policy.md` -- Staleness signals, last_verified convention, exemptions
- `references/activation-fallback.md` -- UserPromptSubmit hook activation scoring pattern
