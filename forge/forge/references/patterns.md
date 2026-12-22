---
release: core
---
# Proven Skill Workflow Patterns

## Pattern Selection Guide

| Pattern | Use When |
|---------|----------|
| Sequential Workflow | Steps must happen in order |
| Routing | Different inputs need different handling |
| Parallel Delegation | Independent tasks, need speed |
| Iterative Refinement | Quality improves with iteration |
| Context-Aware Selection | Same goal, different approaches by context |
| Scoring & Reporting | Need quantified analysis with priorities |
| Template Selection | Fill templates based on detected context |
| Hook-Enforced Gates | Must enforce hard rules automatically |
| Dynamic Context | Need real-time data at skill load time |
| Graceful Degradation | Tools/agents may be unavailable |
| Cross-Skill Delegation | One skill invokes another |
| **Agent-team shapes** (2+ agents) | Pick the shape and the runtime from the control flow, not the team size. See [§ Agent-team shapes](#agent-team-shapes-when-2-agents-work-on-one-job) |

## Pattern 1: Sequential Workflow

Steps flow in order. Output of step N feeds into step N+1.
Each step has validation criteria and error recovery.

**Real example**: claude-seo page analysis (fetch -> parse -> analyze -> score)

## Pattern 2: Command Routing (Orchestrator)

Main skill routes to sub-skills via routing table + orchestration logic.

```markdown
## Quick Reference
| Command | Routes to |
|---------|-----------|
| /skill cmd1 | skills/skill-cmd1/SKILL.md |

## Orchestration Logic
- If command matches sub-skill, route directly
- If no command, enter interactive mode
- If ambiguous, ask for clarification
```

**Real example**: claude-seo routing 12 sub-skills (`/seo audit`, `/seo page`, etc.)

## Pattern 3: Parallel Delegation (Fan-out/Fan-in)

Spawn multiple subagents for independent analysis, then aggregate.

```markdown
1. Detect context type
2. Spawn subagents in parallel:
   - agent-1: [responsibility]
   - agent-2: [responsibility]
3. Collect results from all agents
4. Generate unified report with aggregate score
5. Create prioritized action plan
```

**Real example**: claude-seo full audit with 6 parallel agents -> Health Score (0-100)

## Pattern 4: Iterative Refinement

Generate, evaluate, improve in a loop until threshold met or max iterations.

**Real example**: Anthropic's doc-coauthoring skill
- Stage 1: Context gathering
- Stage 2: Section-by-section refinement
- Stage 3: Reader testing with sub-agent verification

## Pattern 5: Industry/Context Detection

Detect context type from signals, apply type-specific templates, thresholds,
scoring weights, and recommendations.

**Real example**: claude-seo industry detection
- SaaS: pricing page, /features, "free trial"
- E-commerce: /products, /cart, product schema
- Local: phone number, address, service area

## Pattern 6: Scoring & Reporting

Quantify analysis with weighted category scores and priority levels.

```markdown
## Scoring (0-100)
| Category | Weight |
|----------|--------|
| Category A | 30% |
| Category B | 25% |

## Priority Levels
- Critical: fix immediately
- High: fix within 1 week
- Medium: fix within 1 month
- Low: backlog
```

## Pattern 7: Template Selection

Select and fill templates based on detected context. Load from `assets/templates/`,
fill with analysis data, validate completeness.

**Real example**: claude-seo plan with 6 industry templates

## Pattern 8: Hook-Enforced Quality Gates

Use hooks to automatically enforce rules that instructions alone can't guarantee.

```yaml
hooks:
  Stop:
    - matcher: "*"
      hooks:
        - type: command
          command: "bash scripts/check-quality.sh"
  PostToolUse:
    - matcher: "Write|Edit"
      hooks:
        - type: command
          command: "bash scripts/lint.sh"
```

**Real example**: Anthropic's brand-guidelines (style enforcement),
webapp-testing (visual QA checks before completion)

## Pattern 9: Dynamic Context Injection

Inject real-time data into skill content at load time using `!` backtick syntax.

```markdown
Current branch: !`git branch --show-current`
Package version: !`cat package.json | jq -r '.version'`
```

Executed before skill content is sent to Claude. Useful for git-aware skills.

## Pattern 10: Graceful Degradation

Design for when tools or agents are unavailable. Always provide a sequential
fallback path for parallel delegation.

```markdown
Spawn subagents in parallel:
- agent-1: [task]
- agent-2: [task]
(If subagents unavailable, run analysis inline sequentially)
```

## Pattern 11: Cross-Skill Delegation

One skill invokes another via the Skill tool. Add `Skill(other-skill)`
to `allowed-tools`. Useful for shared toolkits.

**Real example**: Anthropic's ms-office-suite (docx, pptx, xlsx) share
an `office/` scripts directory for common operations.

## Agent-team shapes (when 2+ agents work on one job)

Patterns 1 to 11 are shapes for one skill. This section is for a job that splits across agents: sub-agents, named agents, sessions or launchd loops. Source: revfactory/harness v2.1.0 (Apache License 2.0, changed for Forge; see `UPSTREAM.md`), `skills/harness/references/team-patterns.md` and `execution-modes.md` (read 2026-12-04; the repo's last commit is 2026-09-28). The live-instance lines and the cost numbers come from one live setup. Skill and agent names outside Forge (`work-order`, `titan-research`, `cross-examine`, `opus-reviewer` and others) are examples from it, not things you need to have.

### The selection rule: the control flow decides, not the team size

Two choices, both read off the control flow. Team size decides neither.

**The shape** comes from how the work depends on itself: read the "Fits when" column below. Does each stage need the last one's output (pipeline)? Are the items independent (fan-out)? Does the input decide which specialist runs (expert pool)? Must the output pass a check and go back if it fails (producer-reviewer)? Does someone have to judge the split while the run goes on (supervisor)? Does the problem break into sub-problems with their own sub-teams (hierarchical)?

**The runtime** comes from these questions, in order:

1. **Can the rule that drives the flow be written as code before the run?** That means the items, or the rule that makes them (even when later items depend on what earlier ones found), plus the check and the stop condition. Yes, and it will run again or unattended → a deterministic runner: a script, a `Workflow` (`pipeline()` / `parallel()`; needs the user's explicit opt-in), or a launchd loop. The code decides the flow; agents only do the items. A one-off inside this chat with no Workflow opt-in falls through to question 3. `titan-research` takes its Workflow lane for exactly this case: "shape decided at runtime" by a codable rule (`titan-research/references/workflow-lane.md`).
2. **Does quality depend on back-and-forth with kept context** (a reviewer's subjective notes, a negotiation, a supervisor judging progress)? Yes → persistent named agents (see "Persistent vs fresh" below).
3. **Does a part need its own context budget, its own worktree, a human checkpoint, or to wait for an event** (another lane finishing, the user's answer)? Yes → a separate session: a card or chip (`work-order`). The user steers or reviews it apart from this chat; a work-order set with a fan-in receiver is the live instance.
4. Otherwise → one-shot sub-agents, in one message if they are independent.

A big team with a fixed list is still a script. Two agents that revise each other are still a persistent pair. A supervisor whose split rule can be coded has nothing left to judge: run it as a script. Mix runtimes per stage (revfactory calls this mixed mode). A related rule lives in work-order: a fan-in receiver is declared when two members could reach contradictory conclusions, **"not when the set is large"** (`work-order/references/fan-in.md` § 1c).

### The six shapes, with their live instances

| # | Shape | Fits when | Watch for | Forge pattern | Live instance |
|---|---|---|---|---|---|
| 1 | **Pipeline** | Each stage needs the previous stage's output | One slow stage holds up the whole line | 1 Sequential | Two chained loops: the first plans one issue and marks it ready in the tracker, the second picks it up and builds it; titan-research phases (brief → landscape → pillars → synthesis with its red team → claim audit by `claim-auditor` (3b) → a fresh `opus-reviewer` intent check (3c) → output) |
| 2 | **Fan-out / fan-in** | Independent items or viewpoints on one input; the split is known up front | The merge decides the quality | 3 Parallel Delegation | `titan-research` pillars: one pillar agent per pillar in parallel, each checkpointed to disk, then one synthesis (`titan-research/SKILL.md` § Platform Dispatch); across sessions, a morning dispatch (independent chats started in paced waves of 10) and work-order sets, with a `set_role: receiver` order only when members could contradict each other (`work-order/references/fan-in.md`) |
| 3 | **Expert pool** | Different inputs need different specialists; call only the one that fits | A wrong classification picks the wrong expert | 2 Routing | `forge-triage` picks the layer, then `forge-build` (§ "How to dispatch", item 4) spawns one per-layer writer agent (`forge-skill-writer`, `forge-hook-writer`, …; `per-layer/build-<layer>.md`); `outside-agents` casts one reviewer by artifact kind |
| 4 | **Producer-reviewer** | Output must be checked and the pass criteria can be stated | Endless revise loops: cap retries at 2 to 3 | 4 Iterative Refinement, split across two agents | `cross-examine` GATE path: a fresh reviewer per pass, a separate fixer between passes, 2 passes by default (`--passes N` raises it), then `converged` / `acceptable-stop` / `real-stop` (`cross-examine/SKILL.md` GATE steps 3 to 6); `site-conversion` S15: gate fails → one bounded `site-conversion-fix-worker` attempt → gate again, bounded by `remediation-budget.py` (up to 5 passes, above the 2 to 3 guide); forge synthesis panel: a REJECT goes back to `forge-evolve` (Step 1 reads `panel-verdict.json`), then the panel votes again, max 3 rounds (`synthesis-panel.md`; `forge-review` Step 10 routes the fail, and the cap is procedure, not code) |
| 5 | **Supervisor** | Workload shifts; the split is decided at runtime from progress | Tasks cut too small make the supervisor the bottleneck. If the split rule can be coded, switch the runtime to a script: the supervisor has nothing to judge | none (new) | **Not live.** Two chained loops can share a list (an issue tracker) and still be shape 1: nothing reallocates mid-run |
| 6 | **Hierarchical delegation** | The problem splits into natural sub-problems, each with its own sub-team | Past 2 levels: slow, and context gets lost on the way down. **Keep it to 2 levels**, or flatten into phases | none (new) | **Partial.** work-order orchestrator orders give two levels: one chip runs 2 to 8 sub-agent members (`work-order/references/orchestrator.md`), but the members are fixed items, not sub-leads with their own teams. No live component gives a sub-lead its own sub-team |

**Composites seen here:** pipeline + fan-out (titan-research: pillars in parallel inside a sequential run); fan-out + a verify gate (a work-order set, then `cross-examine` on each member).

**Other catalogs.** `agent-designer` (upstream skill) picks a shape by team size; it carries an override note pointing here. Forge's loop stage shapes (`per-layer/plan-loop.md`) describe one stage, not the team; a loop plan writes both.

**The cap in Forge:** revfactory caps producer-reviewer retries at 2 to 3. The synthesis panel stops at 3 (`synthesis-panel.md`, `panel_review.py`), `forge-review` routes any PANEL_FAIL to `forge-evolve`, and `forge-evolve` Step 1 reads the verdict. The cap is enforced by those procedures; `panel_review.py` records it but does not stop a 4th round.

### Persistent vs fresh agents

| Use | When | Cost and limits |
|---|---|---|
| **Fresh, one-shot** (`Agent` with no name; a new session) | Only the result matters: a read, a search, one independent check | A new start pays its whole prefix before any work. A pinned reader sub-agent starts near 62K tokens (`haiku-reader`). A new session also loads all of its instruction text first; measure it before you quote a number. Fresh is not free |
| **Persistent** (named agent continued with `SendMessage`; a live session) | The next turn needs what the agent already learned: a producer fixing exactly the parts a reviewer flagged, a supervisor's workers, a negotiation over conflicting data | Costs more tokens than one-shot. Keep it to 3 to 5 named agents: the leader does all the routing and becomes the bottleneck |
| **Must be fresh** | The value is independence: any reviewer of work it might have touched | `cross-examine`, `opus-reviewer`, outside-agent review. The drop-in rule: never adopt a chip whose value depends on independence from this chat's own work |
| **Must be a main session** | It waits on events (a fan-in receiver) | A sub-agent cannot subscribe to idle notices (`fan-in.md` § 6) |

**Freeze at the hand-off.** A named agent still takes messages after it reports done, so it can edit a file the next stage is already reading. When a persistent stage hands work to the next stage, treat its output as frozen (copy it, or tell the agent to stop writing).

### Typed handback (from aden-hive/hive, Apache License 2.0)

The orchestrator defines the fields; the worker can write only those fields. Free prose comes back only as one named field. This stops a worker from changing the merge format.

- **Live:** `Workflow` `agent(prompt, {schema})` (schema-checked, retried on mismatch); `image-ops-vision-looker` (strict JSON in the shape the rendered prompt names, plus an error shape per item); synthesis-panel agents (JSON verdicts that `panel_review.py` counts).
- **Partial:** work-order requires a **write-set** (where a member may write) for non-Claude producers, and the receiver reads positive markers on disk. It does not fix the **fields** a member hands back; closeouts are prose.
- **Hive's other rule:** do one item by hand before you fan out, so the field list comes from a real item.

### Verification add-ons (revfactory § 2)

| Add-on | What it does | Live instance |
|---|---|---|
| Adversarial verify | N independent skeptics per finding; keep a finding only when most confirm it | `outside-agents` adversarial review (one skeptic, not N); `claim-auditor` (one auditor, each claim against its cited span); `cross-examine` (one fresh reviewer per pass over a punch list; finds and ranks, never fixes) |
| Perspective split | Give each skeptic a different lens (correctness, security, reproducibility) | forge synthesis panel (Design / Usability / Evolution / Script, separate agents). `deliberation-modes` `/council` imitates it in one context, so its lenses are not independent |
| Judge panel | Make N different drafts, judge them side by side, build on the best | Partial: `forge-comparator` judges two versions blind, with no build-on-the-best step |
| Loop until dry | Search again until K rounds in a row find nothing new; log rejected items as seen | none |
| Multi-axis search | Searchers in parallel, each on a different axis (container, content, entity, time) | none named |
| Gap check | One agent asks only: which search axis went unused, which claim went unchecked, which source went unread? | none for search coverage (`cross-examine` covers a punch list, not search axes) |
| Show what was cut | When top-N or sampling limits the check, log how many were left out | a "show the overflow count" display rule |

Scale to the ask: "is there a bug?" gets a few searchers and one skeptic. "Audit this" gets more searchers and 3 to 5 skeptics per finding.

## Anti-Patterns to Avoid

| Anti-Pattern | Problem | Fix |
|-------------|---------|-----|
| The Monolith | Everything inlined in one SKILL.md | Split into sub-skills + references |
| Vague Directive | "Analyze and provide insights" | Specific steps, criteria, output format |
| Over-Engineered Tier 1 | Unnecessary sub-skills for simple tasks | Start simple, evolve when needed |
| Copy-Paste Skill | Duplicated content across sub-skills | Shared references in parent's references/ |
| Silent Failure | No error handling or fallbacks | "If X fails, then Y" for each step |
| AI Slop | Generic fonts, purple gradients, cliches | Explicit style bans in instructions |
| Tool Assumption | Assumes all tools always available | Check availability, provide fallbacks |
