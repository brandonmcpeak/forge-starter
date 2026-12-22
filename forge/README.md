---
release: core
---
# Forge

> **Forge is the system that builds and maintains AI systems.** It is the fabrication
> layer: it designs, scaffolds, tests, and evolves every kind of AI artifact, from single prompts
> and multi-shot prompt sequences to workflows, pipelines, and the full local agent harness (hooks,
> rules, skills, agents, MCP wrappers, memory). It is model-agnostic and deployment-agnostic by
> design, holding the orchestration logic for routing work across local models (Ollama: Qwen Coder,
> Gemma) and commercial models, and for shipping systems that run locally, remotely, or hosted.

Forge encodes one thesis: **AI
enablement is systems, not tools.** A strong starting harness plus a guided cold-start, so adopting a
high-powered AI setup is a process, not a copy-paste.

**What ships today (v1).** Two things in one repo: a **guided cold start** that sets up your Claude
Code harness on top of whatever you already run, and a **complete, dogfooded builder** for the
6-layer harness. The wider fabrication-layer scope (prompt sequences, pipelines, multi-model
orchestration, multi-surface deployment) is the roadmap the name claims; the harness adoption and the
6-layer builder are the proven core you can use right now.

## Two ways to use it

> **New to all this, or never use a terminal? You want the starter.** Someone gives you a folder called Forge Starter. Open
> `START HERE.html` in it. It takes about 30 minutes. One sentence removes it again, and keeps your words.
>
> **Here to build something (a skill, hook, rule, or agent)? Start at path 2 with `/forge triage`.**
> **Here to merge Forge into a setup you already run? Start at path 1 with `/forge-intake`.**
>
> They are independent. You do not have to do path 1 before path 2.

### 1. Adopt a harness (the guided cold start)

This is the whole-harness adoption path, not the way to build a single component. The `forge-intake`
wizard sets up your Claude Code harness on top of whatever you already run. It makes sure every change can be
undone first, audits what you have, recommends the pieces you lack, and applies only what you
approve. It never overwrites your setup.

```bash
git clone <the repository you got Forge from> forge
cd forge
bash install.sh
# then, inside Claude Code:
/forge-intake
```

What the cold start can set up for you (all consent-gated, all additive):

- a starter global `CLAUDE.md` and a routing map, wired so they actually load
- working notes for each project, to go with Claude's own long-term memory
- local-governance templates: an `AGENTS.md` and the `CLAUDE.md` pairing that makes it load
- eight house rules (git-commit policy, defense-in-depth, asking-and-deciding, and more)
- a cross-chat handoff skill and a visual decision-surface
- five everyday skills: plan with me, look it up, sound like me, plan my week, after a call
- a problem log ("log that") and the step that turns a logged problem into a standing rule ("fix it")

This is the "set up my whole harness, end to end" path. These pieces live in `cold-start/`.

### 2. Build harness components (the 6-layer builder)

**Most people who want to build something start here.** You do not need the cold start first; the
builder works on a plain clone:

```bash
git clone <the repository you got Forge from> forge
cd forge
bash install.sh
```

Then, inside Claude Code, start with triage and it routes you to the right layer:

```
/forge triage "block commits that skip pre-commit hooks"
```

Triage classifies what you asked for against the six layers, searches what you already have for
overlap, and tells you whether to create something new or reuse what exists. From there,
`/forge plan` designs it and `/forge build` writes it.

**Forge is an original harness-building system.** The 6-layer model, the Harness-Advisor
triage, the integrative cold-start intake, and the governance and memory scaffolding are its own
design, synthesizing elite-practitioner techniques, tools, and processes with research-lab findings
into one builder. It conforms to the
[Agent Skills open standard](https://agentskills.io); its earliest scaffold was forked from
[AgriciDaniel/skill-forge](https://github.com/AgriciDaniel/skill-forge), and early patterns drew on a
few open-source projects ([tripleyak/SkillForge](https://github.com/tripleyak/SkillForge),
[FrancyJGLisboa/agent-skill-creator](https://github.com/FrancyJGLisboa/agent-skill-creator),
[ChrisWiles/claude-code-showcase](https://github.com/ChrisWiles/claude-code-showcase),
[revfactory/harness](https://github.com/revfactory/harness),
[anthropics/skills](https://github.com/anthropics/skills)). Who made what, and the licenses: `UPSTREAM.md`.

## The 6 harness layers

A "harness" is everything that wraps a coding agent to make it reliable. Forge builds
across all six layers, and its Harness-Advisor (`/forge triage`) tells you which layer a new piece of
logic belongs in.

| Layer | Where it lives | When to use |
|---|---|---|
| **hook** | `~/.claude/hooks/<event>.js` | Deterministic enforcement: block destructive ops, inject context, gate completion |
| **rule** | `~/.claude/rules/my-claude/<topic>.md` (or `~/.claude/rules-conditional/<topic>.md` where a rule router exists) | Declarative constraints the model reads and applies |
| **skill** | `~/.claude/skills/<name>/SKILL.md` | Procedural workflows triggered by intent or `/<command>` |
| **agent** | `~/.claude/agents/<name>.md` | Specialist sub-agents with scoped tools and context isolation |
| **mcp** | MCP-wrapper skill | Verdict-not-data wrapper over an MCP server's raw output |
| **memory** | `CLAUDE.md` (imports `AGENTS.md`) / `WORKING-CONTEXT.md` + memory files | Working memory (current state) and long-term memory (cross-session facts, preferences, orientation) |

## What it does

- **Triage:** Phase-0 gate that classifies new logic into one of the 6 layers and checks the
  ecosystem before building; routes to USE_EXISTING, IMPROVE, CREATE, COMPOSE, or CLARIFY
- **Plan:** analyze use cases, select complexity tier (1-4), design architecture with sub-component
  decomposition
- **Build:** scaffold complete component trees (any layer) with SKILL.md, sub-skills, scripts,
  references, hooks, rules, and agents; target-environment aware
- **Review:** audit any component with a 0-100 health score; runs security scan, staleness check, and
  an optional multi-agent synthesis panel
- **Evolve:** fix triggering issues, refine instructions, and reshape architecture from feedback
- **Publish:** package as `.skill` files, generate install scripts, and extract a portable subset for
  GitHub distribution
- **Convert:** port skills to OpenAI Codex, Google Gemini CLI, Google Antigravity, Cursor, and
  Claude.ai (flattened export)
- **Eval:** run evaluation pipelines with assertions, grading, and multi-agent execution
- **Benchmark:** measure performance with variance analysis, multiple trials, and threshold gating
- **Upstream Eval:** gap-analysis against pinned donor repos, structured prompt generation, and an
  adoption log so the field keeps feeding improvements in over time

## Installation

### Mac or Windows, no terminal

Use the starter: open its `START HERE.html`. It needs no Python, Node or Git.

### Unix / macOS / WSL, linked to a clone

```bash
git clone <the repository you got Forge from> forge
cd forge
bash install.sh
```

The installer symlinks the skills and agents into `~/.claude/`, so the canonical source stays in this
repo and edits are immediately live. It also creates the `/forge` command namespace.

### Uninstall

```bash
bash install.sh --uninstall
```

## Usage

`/forge` is the command namespace; every sub-command below is `/forge <verb>`. The orchestrator
installs as `forge`, the verbs as `forge-<verb>`, and the agents as `forge-*`.

The commands below show explicit flags for reference, but you do not have to type them that way.
Describe what you want in plain language ("figure out where this logic belongs," "scaffold a hook that
blocks risky commits") and the harness infers the command, the layer, and the target. The flags are the
precise form, not the required form. Loose, voice-to-text phrasing is expected; and if you point your
CLAUDE.md at a routing map (it ships in the cold-start kit), even loose references to your own projects
resolve to exact paths.

| Command | Description |
|---------|-------------|
| `/forge-intake` | Setup, undo, and "what can you do?"; also merges Forge onto a setup you already run |
| `/forge` | Interactive component wizard (runs triage first) |
| `/forge triage <intent>` | Phase-0 6-bucket Harness-Advisor: classify new logic to a layer + recommend an action |
| `/forge plan <domain>` | Architecture and design planning |
| `/forge build --layer <hook\|rule\|skill\|agent\|mcp\|memory> --name <name>` | Scaffold any layer (defaults to skill) |
| `/forge review <path>` | Audit any component (0-100 score + security + panel) |
| `/forge evolve <path>` | Improve a component from feedback |
| `/forge publish <path>` | Package for distribution |
| `/forge eval <path>` | Run eval pipeline to test quality |
| `/forge benchmark <path>` | Benchmark with variance analysis |
| `/forge convert <path>` | Convert to Codex, Gemini, Antigravity, Cursor, or Claude.ai |
| `/forge upstream-eval list` | Show pinned upstreams, flag overdue reviews |

### Examples

Classify where a new piece of logic belongs:

```
/forge triage "block commits that skip pre-commit hooks"
```

Scaffold a hook:

```
/forge build --layer hook --name block-no-verify
```

Design a complex skill ecosystem:

```
/forge plan "DevOps toolkit for Docker and Kubernetes management"
```

Quick scaffold with the CLI script (run from the repo root; the skill name is positional):

```bash
python3 forge/scripts/init_component.py devops-toolkit --tier 3 --sub docker,k8s,monitor
```

## Component complexity tiers

| Tier | Name | Structure | Best For |
|------|------|-----------|----------|
| 1 | Minimal | Single SKILL.md | Simple workflows, document generation |
| 2 | Workflow | SKILL.md + scripts | Tasks needing deterministic validation |
| 3 | Multi-Skill | Orchestrator + sub-skills | Complex domains with multiple workflows |
| 4 | Ecosystem | Full system with agents | Enterprise-grade parallel analysis |

## Architecture

```
forge/
  install.sh / uninstall.sh         # Symlink installer (creates the /forge* symlinks; target-guarded)
  README.md / CLAUDE.md / CHANGELOG.md / LICENSE / UPSTREAM.md / SECURITY.md / STRUCTURE.md ...
  .claude-plugin/plugin.json

  # The builder: what you use after setup
  forge/                       # Main orchestrator skill (the /forge entry point, Tier 4)
    SKILL.md                        # Routing table + core rules
    references/                     # On-demand dossiers (6-layer taxonomy, per-layer verb guides)
    scripts/                        # Deterministic execution (scaffold, validate, package, publish)
    assets/templates/               # Per-layer component templates (hook/rule/skill/agent/mcp/memory)
  skills/                           # The verb sub-skills: triage, plan, build, review, evolve,
                                    #   eval, benchmark, publish, convert, upstream-eval, track (+ link-checker)
  agents/                           # 19 specialists: the 6 layer writers + analysis, panel, and AI-FDE red-team agents

  # The adopter kit: what the cold start sets up (see "Two ways to use it")
  cold-start/
    skills/forge-intake/            # Setup, undo, and "what can you do?" (/forge-intake)
    skills/forge-aiops/             # The problem log
    skills/fix-this/                # Turns a logged problem into a standing rule
    skills/handoff/                 # Cross-chat handoff skill
    skills/plan-with-me/ look-it-up/ sound-like-me/ plan-my-week/ after-a-call/  # Five everyday jobs
    skills/visual-decision-surface/ # Visual decision-surface (with HTML fallback)
    rules-conditional/              # The eight house rules
    templates/                      # CLAUDE.md, AGENTS.md, routing-map, knowledge-map starters
    memory/                         # Working notes, and how they fit with Claude's own memory
    always-on/ home-base/ starter-folder/  # What the starter puts in front of a new person
    WORKSHOP_AGENDA.md              # The guided onboarding session outline
```

Naming: the orchestrator directory is `forge/`, the verb sub-skills are `skills/forge-<verb>/`, and
the specialist agents are `agents/forge-*.md`. The product name lives in the docs
and `plugin.json`, not in the on-disk slugs.

## Dependencies

- **Nothing to install.** Where Python 3.10+ is present, the scaffolding, validation, packaging, conversion, eval,
  and benchmarking checks run as scripts (stdlib only). Where it is not, Claude does the same checks by hand from
  `forge/references/without-python.md`
- **Claude Code** as the primary harness target

## Built With

- [Agent Skills Standard](https://agentskills.io): open standard for AI agent skills
- [3-Layer Architecture](forge/references/pro-agent.md): Directive + Orchestration + Execution
- Forked from [AgriciDaniel/skill-forge](https://github.com/AgriciDaniel/skill-forge) at `2d191ee`
- Synthesized from [tripleyak/SkillForge](https://github.com/tripleyak/SkillForge),
  [FrancyJGLisboa/agent-skill-creator](https://github.com/FrancyJGLisboa/agent-skill-creator),
  [ChrisWiles/claude-code-showcase](https://github.com/ChrisWiles/claude-code-showcase),
  [revfactory/harness](https://github.com/revfactory/harness)
- Spec conformance: [anthropics/skills](https://github.com/anthropics/skills)

## Support

- **Questions and bugs**: the repository you got Forge from, or the person who sent it to you

## License

[MIT](LICENSE)
