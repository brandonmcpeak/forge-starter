---
release: core
name: forge-plan
description: "Plans a new skill, rule, helper or automatic step before anything is made. Use for \"plan it first\"."
---

# Harness Component — Architecture & Design Planning

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

## Layer Awareness

This sub-skill operates across the 6 harness layers (hook, rule, skill, agent, mcp, memory).

### How to dispatch

1. Resolve the layer from the user's intent (or `--layer <name>` flag). If ambiguous, route to `forge-triage` first.
2. Load `forge/references/per-layer/plan-<layer>.md` for layer-specific planning guidance.
3. Apply the shared orchestration logic below plus the per-layer guidance.

### Layer applicability for this sub-skill

Full coverage on all 6 layers (✅ hook / ✅ rule / ✅ skill / ✅ agent / ✅ mcp / ✅ memory).

**Loops (composite, 2026-10-02):** ✅ `--layer loop` loads `forge/references/per-layer/plan-loop.md` and writes a loop spec in the owning repo from `forge/assets/templates/loop/loop-spec-template.md`.

## Process

### Step 1: Domain Discovery

Ask the user these questions (adapt based on context):

1. **What domain is this skill for?** (e.g., SEO, advertising, DevOps, data analysis)
2. **What are the top 2-3 use cases?** What should users be able to accomplish?
3. **What trigger phrases would users say?** List 5-10 natural language triggers.
4. **Does it need external tools?** MCP servers, APIs, CLI tools?
5. **Who is the target user?** Developer, marketer, analyst, general user?

For a plain-language user, ask only what it should do and when, in everyday words, and work out the rest yourself. Never ask them to pick a layer or a tier.

If the operator states a budget or token ceiling for the build, capture it as an optional SOFT planning input (a constraint annotation surfaced in the plan output and the Step 9 handoff), not a gate — it informs the model/effort recommendation and any UltraCode pairing, never blocks planning.

### Step 2: Use Case Decomposition

For each use case, define:

```
Use Case: [Name]
Trigger: User says "[phrases]"
Steps:
1. [First action]
2. [Decision point or validation]
3. [Next action]
Result: [What success looks like]
Tools Needed: [built-in, MCP, scripts]
```

### Step 3: Complexity Tier Assessment

Evaluate based on answers:

| Signal | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|--------|--------|--------|--------|--------|
| Use cases | 1-2 | 2-3 | 4-8 | 8+ |
| Needs scripts? | No | Yes | Maybe | Yes |
| Sub-skills needed? | No | No | Yes | Yes |
| Parallel execution? | No | No | No | Yes |
| Reference docs? | No | Maybe | Yes | Yes |
| Industry templates? | No | No | Maybe | Yes |

**Decision matrix:**
- Single workflow, no scripts -> **Tier 1** (minimal)
- Needs deterministic validation -> **Tier 2** (workflow)
- Multiple distinct workflows -> **Tier 3** (multi-skill)
- Complex domain with parallel delegation -> **Tier 4** (ecosystem)

#### Model/Effort guidance (for the plan-close handoff line)

Once the tier is known, map it to a model/effort recommendation for the *build* chat that executes this plan. Rough mapping:
- **Tier 1-2** (single workflow / deterministic validation): Opus at medium when tests define done, else Opus at high (where `~/.claude/rules-conditional/model-effort-selection.md` exists, forge's own triage, plan and evolve keep its Opus|xhigh floor). Sonnet at max is never a default.
- **Tier 3-4** (multi-skill / ecosystem): Opus-high — genuine architecture judgment in the build.
- **Tier 4 + parallel delegation** (sub-agents / heavy correctness-critical scaffold): surface UltraCode as the one-shot effort option, paired with an explicit token budget.

This is a SOFT pointer, not a routing table. Working default for the `🤖 Model: ... | Effort: ... 🔧` line in Step 9: **a mid-tier model at high/max effort for execution work; the strongest available model for design and judgment work.** Escalate on repeated failure, not pre-emptively. If your harness carries its own model/effort doctrine, that wins over this default.

**This governs the build chat, not this one.** The tier mapping and "escalate on repeated failure, not
pre-emptively" above are about the model/effort for the *build* chat the Step 9 handoff hands off to.
The effort this planning chat itself runs at is a separate subject: when `forge-plan` runs for
forge-triage / forge-plan / forge-evolve work, it floors at `[Opus|xhigh]` where
`~/.claude/rules-conditional/model-effort-selection.md` exists (§ "How to derive it") — the harness
doctrine the paragraph above already defers to. Otherwise use the model this chat is already on.

### Step 3.5: Correctness Pre-mortem (before architecture)

Define correctness **before** designing the build, and define the penalty asymmetry (R6 Heuristic 2). For any component whose output can be wrong in a way that matters — anything that elicits, judges, decides, or acts — answer three questions and carry them into the plan doc:

1. **What does "correct" mean** for this component? (the falsifiable definition the eval set will encode)
2. **What evidence** must it produce for each claim it makes?
3. **Cost of being wrong vs. cost of staying silent** — the penalty asymmetry. A wrong autonomous action and an abstain/escalate are rarely symmetric.

Then declare the **escalation boundary as a machine-readable field**, not a runtime judgment call: when does the component act vs. abstain/escalate to a human? (Escalation-based designs measurably outperform — Stanford 51-deployment study, median 71% productivity gain.) This pre-mortem makes "reduce errors" actionable and is the upstream guard against premature-solutioning (`forge/references/guardrails.md`). Skip it only for pure deterministic transforms (lint/format/validate) whose correctness is self-evident.

### Step 3.6: Research basis (before architecture; added 2026-12-09)

Carry the triage verdict's `Research basis:` line forward, or set it now if triage did not: apply `~/.claude/rules-conditional/research-before-build.md` where it exists (registry lookup, the four sufficiency checks with a default of not sufficient, research sized by reversibility and reach); otherwise do a quick web look only when the build rests on outside know-how you are not sure of. The architecture in Step 4 names the exemplars and practices it takes from that research. The plan document carries `**Research:**` under its title. Skip only for a one-sentence change to an existing component, and say so in that line.

### Step 4: Architecture Design

**Step 4a: Team shape (required when 2+ agents do the work).** If the component spawns sub-agents, starts sessions or chips, runs reviewers, or is a loop, read `forge/references/patterns.md` § "Agent-team shapes" before you draw the tree. Write two lines into the plan: **Shape:** one of the six (pipeline, fan-out/fan-in, expert pool, producer-reviewer, supervisor, hierarchical), or a named composite, with the live instance you are copying. **Runtime:** script/Workflow, persistent named agents, separate sessions (cards or chips), or one-shot sub-agents, with the control-flow reason (not the team size). One agent doing the work: write `Shape: single agent` and move on. `forge-review` Step 6 checks these lines.

Based on tier, generate the architecture:

**Tier 1 Output:**
```
skill-name/
  SKILL.md
```

**Tier 2 Output:**
```
skill-name/
  SKILL.md
  scripts/
    validate.py
    process.py
  references/
    domain-knowledge.md
```

**Tier 3 Output:**
```
skill-name/              # Main orchestrator
  SKILL.md
  references/
    shared-reference.md
skills/
  skill-name-sub1/
    SKILL.md
  skill-name-sub2/
    SKILL.md
```

**Tier 4 Output:**
```
skill-name/              # Main orchestrator
  SKILL.md
  references/
    ref1.md
    ref2.md
  scripts/
    script1.py
    script2.py
  assets/
    template1.md
    template2.md
skills/
  skill-name-sub1/
    SKILL.md
  skill-name-sub2/
    SKILL.md
  ...
agents/
  skill-name-role1.md
  skill-name-role2.md
```

### Step 5: Sub-Skill Decomposition (Tier 3-4 only)

For each sub-skill, define:
- **Name**: `{parent}-{function}` (kebab-case)
- **Responsibility**: Single, clear purpose
- **Inputs**: What it needs from the orchestrator
- **Outputs**: What it returns
- **Cross-references**: Other sub-skills or references it needs
- **Self-contained?**: Can it run independently or needs orchestration?

### Step 6: Routing Table

Design the command routing:

```markdown
| Command | Routes to | Purpose |
|---------|-----------|---------|
| /skill-name | main SKILL.md | Interactive mode |
| /skill-name sub1 | skills/skill-name-sub1/ | Sub-workflow 1 |
| /skill-name sub2 | skills/skill-name-sub2/ | Sub-workflow 2 |
```

### Step 7: Reference File Planning

Identify knowledge that should be extracted to reference files:
- Domain-specific rules and thresholds
- Industry templates
- API documentation
- Quality gates and validation criteria

Rule of thumb: If information is >50 lines and only needed for specific sub-workflows,
extract it to `references/`.

#### Optional: spec-triplet + steering scaffold

For a component with non-trivial behavioral requirements, scaffold the industry-converged spec triplet from `forge/assets/spec-triplet/` — `requirements.md` (user stories + EARS acceptance criteria), `design.md` (architecture / data / error / testing), `tasks.md` (traceable, keyed to requirement numbers) — plus the `forge/assets/steering-files/` set (`product.md` / `structure.md` / `tech.md` / `constitution.md`) to persist domain context across build sessions (the Claude Code equivalent is the component's `AGENTS.md` / `CLAUDE.md`). Verify task→requirement coverage with `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/spec_trace.py" <spec-dir>`. The triplet feeds the eval set (the Step 3.5 correctness definition becomes the golden/edge/adversarial tiers); it does not replace it.

### Step 7.5: Multi-chat INDEX-spine dispatch (Tier 3-4 + 3+ streams)

Before generating a single plan-doc, check whether this build is actually a **multi-chat, multi-stream initiative** rather than one linear build. The signal: **Tier 3-4 AND 3+ genuinely independent build-streams** (sub-skills / agents / reference-dossier batches that can be scaffolded in forked chats) AND the build will cross chat boundaries (the orchestrator won't sit in one session start-to-finish).

When that holds and the `planning` skill is installed, this is COMPOSITION with it — do NOT hand-roll a multi-chat spine inside a forge plan-doc. (Not installed → write one plan-doc with a section per stream, and one Step 9 handoff per stream.)

1. **Dispatch to `planning index`.** Invoke the parent's INDEX-spine sub-command (`planning index`) to author `PLAN_<slug>_INDEX_<YYYY-MM-DD>.md` + per-stream stubs. Feed it the Step 2-7 outputs (use-cases, tier, sub-skill decomposition, routing, references) as the stream matrix source — the harness layers/sub-skills ARE the work-streams. The INDEX wraps `TPL-plan-index.md`, which carries the `COMPLETION_SIGNAL` spine-feedback loop; each forked build-stream emits its signal and the gates collect them.
2. **The INDEX self-boots; forge supplies the domain content.** `planning index` owns the spine structure (waves, gates, fan-out map, cold-boot proof); forge-plan owns what each stream BUILDS (the per-layer scaffold, the validator gate, the staging→deploy discipline). Keep the harness specifics in the per-stream stubs, not duplicated in the INDEX.
3. **Step 9 then emits per-stream handoffs, not one.** Each forked build-stream that moves to a fresh chat gets its own `planning handoff` (the DRY pointer surface), cross-referenced from the INDEX. A single plan-doc + single handoff is the WRONG shape for a 3+-stream ecosystem build.

If the build is single-stream or fits one chat (Tier 1-2, or Tier 3-4 that one orchestrator will carry end-to-end), **skip this step** — proceed to Step 8's single plan-doc + Step 9's single handoff. Do not force the spine machinery onto a linear build.

Pointer (do not restate): the `handoff` skill's `handoff-convention.md` (ships in `cold-start/skills/handoff/`, installed alongside the skill), specifically its "INDEX vs handoff" boundary.

### Step 8: Generate Plan Document

Create a structured plan document, saved as `PLAN_<component>_<YYYY-MM-DD>.md` (the name a research-basis hook checks, where one is installed):

```markdown
# Skill Plan: [name]

**Research:** [REQUIRED. One of: `[[RESEARCH_REPORT_<topic>]] (verdict: reuse | extend | new)` | `quick look: [[SEARCH_SURVEY_<topic>]]` | `none: <why no research is needed>` | `none: not a build` | `skipped by the operator <date>`]

## Overview
- Domain: [domain]
- Tier: [1-4]
- Sub-skills: [count]
- Scripts: [count]

## Use Cases
[list from Step 2]

## Architecture
[diagram from Step 4]

## Sub-Skills
[details from Step 5]

## Routing
[table from Step 6]

## Reference Files
[list from Step 7]

## Next Steps
Run `/forge build [name]` to scaffold the skill.
```

### Step 9: Plan close + handoff emission

When the plan-doc is written and the next step is execution-in-a-fresh-chat (the build runs in a new session, not this planning chat), close by emitting a handoff. This is COMPOSITION, not modification — load the convention and emit; do not re-implement handoff logic here.

1. **Load the convention.** Read the `handoff` skill's `handoff-convention.md` (ships in `cold-start/skills/handoff/`, installed alongside the skill), specifically its "Plan close → handoff emission" and "Two surfaces, one canonical kickoff" sections. `forge-plan` is a named composing example there. If the `handoff` skill is not installed, write the handoff by hand: cold-start context, the implementation contract, and a copy-pasteable kickoff prompt.
2. **Red-team the draft before finalizing**, so you ship a critiqued artifact rather than a first draft.

   **If a local `delegate` CLI is on PATH**, use it (a local model does the pass at zero token cost).
   The guard is required: `delegate` is an optional local tool and is not part of this repo, so an
   unguarded call fails on any machine that does not have it.
   ```bash
   if command -v delegate >/dev/null 2>&1; then
     delegate --mode redteam --input @HANDOFF_<slug>_<YYYY-MM-DD>.md \
       "find gaps and blind spots in this harness-component plan handoff"
   else
     echo "delegate not found - run the red-team pass inline (see below)"
   fi
   ```

   **If `delegate` is not installed, do not skip the step.** Run the same pass yourself against the
   draft, adversarially, and answer in writing:
   - what a fresh build chat would still have to guess
   - which stated constraint is unenforceable as written
   - what the plan assumes about the codebase that was never actually verified

   Either way the orchestrator stays the decision gate: triage the findings for signal and discard
   noise. If a real gap surfaces, fold it in before emitting.
3. **Write the `HANDOFF_<slug>_<YYYY-MM-DD>.md`** using the convention's template — cold-start context for the build chat. Carry the budget/token-ceiling constraint annotation from Step 1 if one was stated. Set the optional `spine_file` / `plan_phase` frontmatter fields when this plan is one stream of a larger multi-chat initiative (leave omitted otherwise).
4. **Emit the dual-surface chat output**: the fenced Resumption Prompt code block immediately followed by the `🤖 Model: ... | Effort: ... 🔧` line — selected per the Step 3 Model/Effort guidance. Add the 📦 / 🔗 lines for multi-project plans. The chat reply must contain everything the user needs to launch the build chat — do NOT make them open the file to copy the kickoff.

Note: the Mode-3 step here is the soft behavioral layer. The hard enforcement (a stop-evidence / provable-done gate, where the setup has one) is owned elsewhere — this step does not rebuild it.

## Examples

### Example: Planning a DevOps Skill

User: "I want to create a skill for managing Docker containers and Kubernetes deployments"

Discovery reveals:
- 6 use cases (container management, K8s deploy, monitoring, logs, scaling, troubleshooting)
- Needs scripts for kubectl and docker commands
- Multiple distinct workflows
- Cross-references between monitoring and troubleshooting

Assessment: **Tier 3** (multi-skill orchestrator)

Architecture:
```
devops/                     # Main orchestrator
  SKILL.md
  scripts/
    health_check.py         # Cluster health check
    log_parser.py           # Log analysis
  references/
    k8s-patterns.md         # Deployment patterns
    docker-best-practices.md
skills/
  devops-docker/SKILL.md  # Container management
  devops-k8s/SKILL.md     # Kubernetes deployments
  devops-monitor/SKILL.md # Monitoring and alerts
  devops-logs/SKILL.md    # Log analysis
  devops-scale/SKILL.md   # Scaling strategies
  devops-fix/SKILL.md     # Troubleshooting
```
