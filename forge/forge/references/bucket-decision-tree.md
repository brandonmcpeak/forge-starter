---
release: core
---
# Bucket Decision Tree — The Harness-Advisor Logic

Deep-reference for `forge-triage`. The short version lives in the SKILL.md body; this file holds the long-form rationale, edge-case handling, and disambiguation patterns.

## Step 0: the loop frame (added 2026-10-02)

Asked BEFORE the tree below: **does it run, repeat, or advance a stage without a prompt per step** (a clock, a file landing, an upstream stage finishing, an explicit `/goal` or `/loop`)? If yes, it is a **LOOP (composite)**: write the loop spec (`per-layer/triage-loop.md` → `plan-loop.md`), then send each PART through the tree below. A loop is a composition of parts from the six buckets plus project code, so it frames the tree instead of being a seventh branch of it.

Why a frame and not a branch: the six buckets answer "where does this logic live", and each has one home and one template. A loop's parts live in four or more places (a plist, a runner in the owning repo, a prompt file, a skill, a heartbeat and its reader). Making LOOP a sibling branch would force a choice between "loop" and "skill" for a loop that invokes a skill, which is a false choice. Disambiguation lines live in the forge-triage SKILL.md Step 0 and in `per-layer/triage-loop.md`.

## The Tree

```
"I want to add new behavior to my Claude Code setup"
│
├─ Is it safety-critical or destructive-action-blocking?         → HOOK (PreToolUse)
├─ Does it need to fire on a specific tool/event?                → HOOK (PostToolUse | SessionStart | Stop | UserPromptSubmit | PreCompact | PostToolUseFailure)
├─ Is it a persistent declarative constraint the agent reads?    → RULE
├─ Is it a workflow with multiple steps + intent activation?     → SKILL
├─ Should it run in its own context with restricted tools?       → AGENT (sub-agent)
├─ Does it wrap an external service/API?                          → MCP WRAPPER
└─ Is it persistent state to inject into future sessions?         → MEMORY CONFIG
```

## Walk-through: how to use the tree

The questions are evaluated **top-to-bottom; first match wins**. This ordering encodes the precedence rule: HOOK > RULE > SKILL > AGENT > MCP > MEMORY (with the layered enforcement caveat below).

### Question 1: Safety-critical?

Safety-critical means: if this is wrong, something bad happens that's hard to undo. Examples:
- Blocking `git push --force` to main
- Preventing accidental rm of in-progress branches
- Catching `--no-verify` flags on git commits
- Blocking writes to production credentials files

If yes → **HOOK (PreToolUse)**. Rule-based enforcement is probabilistic; safety wants determinism.

### Question 2: Fires on specific tool/event?

The 7 hook events cover most "fire on X" cases:

| Event | Use case examples |
|---|---|
| `PreToolUse` | Block destructive ops, validate tool inputs |
| `PostToolUse` | Annotate context after edits/reads (link-hint, wikilink-hint) |
| `SessionStart` | Inject working context, cwd anchor, cheat sheets |
| `UserPromptSubmit` | Keyword-trigger skills, inject just-in-time context |
| `Stop` | Evidence-gate completion, validate output before turn-end |
| `PreCompact` | Flush working memory artifacts before compaction (new in v1) |
| `PostToolUseFailure` | Repair loop, annotate tool errors with recovery hints (new in v1) |

If the desired behavior is "always do X after Y" or "before Z, check W" — that's HOOK.

### Question 3: Persistent declarative constraint?

A rule is a written contract the agent reads and (mostly) adheres to. Good rule candidates:
- Naming conventions
- Voice / tone preferences
- Documentation style standards
- "When to ask vs. when to act" preferences
- Friction-log-trackable behavior patterns

A rule is the right bucket when:
- The constraint is declarative ("always X" / "never Y"), not procedural ("first do X, then Y")
- Adherence (not enforcement) is acceptable
- The constraint has cross-session value (not just for this conversation)

If yes → **RULE**.

### Question 4: Multi-step workflow with intent activation?

A skill is a procedural workflow. Good skill candidates:
- "Audit my landing page"
- "Plan a campaign"
- "Convert this skill to OpenAI Codex format"
- "Review my Sanity content for SEO opportunities"

A skill is the right bucket when:
- The work has 3+ distinct steps
- The trigger is natural-language intent, not a tool-call event
- The output is structured (a report, a file, a verdict)

If yes → **SKILL**.

### Question 5: Restricted-tool sub-agent?

A sub-agent is a context-isolated specialist. Good agent candidates:
- "Reviewer that only reads (no writing)"
- "Panel of 3 critics for the same artifact"
- "Specialist that runs in parallel for N inputs"

A sub-agent is the right bucket when:
- The work benefits from context isolation (heavy reading, lots of intermediate state)
- The tool list is genuinely restricted (Read + Grep + Glob, no Bash)
- The parent agent benefits from the result, not the journey

If yes → **AGENT**.

More than one agent on the same job (a pipeline, a fan-out, a reviewer pair, a supervisor)? The bucket is still AGENT (or SKILL for the orchestrator, or LOOP when the steps run unattended or on a schedule: Step 0 of `forge-triage`), but the team shape and the runtime (a script, Workflow or launchd loop; separate sessions; one-shot sub-agents; named agents kept alive) come from [[patterns]] § "Agent-team shapes". The rule there: pick from the control flow, not the team size.

### Question 6: MCP wrapper?

An MCP wrapper is a skill-shaped component that loads MCP tools with verdict-not-data discipline. Good wrapper candidates:
- "Query Sanity for SEO opportunities"
- "Pull Stripe transaction summaries"
- "Look up Context7 docs for a library"

An MCP wrapper is the right bucket when:
- The behavior wraps an external service/API
- The user-facing output should be a structured verdict, not raw API output
- A minimal `allowed-tools` subset captures the wrapper's contract

If yes → **MCP WRAPPER**.

### Question 7: Cross-session memory?

A memory config is persistent state injected into future sessions. Good memory candidates:
- "Remember how I like my emails to sound"
- "Track the active sprint focus"
- "Remember which project tracks pipeline bugs"
- "Codify a behavior preference after 2-3 confirmations"

A memory config is the right bucket when:
- The information has cross-session value
- The right scope is global (`~/.claude/AGENTS.md`), per-subtree (`AGENTS.md`), or per-project (`MEMORY.md` index + sibling file)
- The type fits the auto-memory taxonomy (user / feedback / project / reference)

If yes → **MEMORY CONFIG**.

## Disambiguation patterns

When two buckets look applicable, apply the precedence rule and these disambiguators:

### HOOK vs. RULE

Both can document a desired behavior. Difference: hooks **enforce**, rules **document for adherence**.

| Symptom | Recommended bucket |
|---|---|
| User says "block X" or "prevent Y" | HOOK (enforcement) |
| User says "always remember to X" | HOOK if the trigger is mechanical; RULE if it's contextual |
| Violation has happened in the past despite documentation | HOOK |
| Behavior is taste / preference, not enforced | RULE |

Often the right answer is BOTH (defense-in-depth) — see [[defense-in-depth]].

### SKILL vs. AGENT

Both are workflows. Difference: skills run in the main agent's context; sub-agents have their own.

| Symptom | Recommended bucket |
|---|---|
| Workflow needs to compose with other skills in the same session | SKILL |
| Workflow does heavy reading / generation that would pollute parent context | AGENT |
| Need parallel execution across N inputs | AGENT |
| Workflow needs restricted tools as a focus discipline | AGENT |

### SKILL vs. MCP WRAPPER

Both are skill-shaped. Difference: MCP wrappers load MCP tools with verdict-not-data discipline.

| Symptom | Recommended bucket |
|---|---|
| Workflow wraps an external service via MCP | MCP WRAPPER |
| Workflow uses Claude Code's built-in tools only | SKILL |
| Both — wrap MCP but also do significant non-MCP work | SKILL that uses an MCP WRAPPER for the MCP-side |

### RULE vs. MEMORY

Both are read-as-context. Difference: rules are declarative behavioral contracts; memories are facts / preferences / state.

| Symptom | Recommended bucket |
|---|---|
| "Always do X under condition Y" | RULE |
| "The user prefers X over Y" | MEMORY (feedback type) |
| "The auth refactor is driven by compliance" | MEMORY (project type) |
| "Pipeline bugs are tracked in the INGEST project" | MEMORY (reference type) |
| Constraint with clear violation pattern | RULE (with a friction log, where the setup keeps them) |

## Anti-pattern catch list (8 entries)

See SKILL.md body of `forge-triage` for the full table. Quick reference:

1. 5-paragraph rule explaining X → HOOK (if safety) or SKILL (if multi-step)
2. "Inject context every prompt" via rule → HOOK (UserPromptSubmit)
3. "Block destructive action via instruction" → HOOK (PreToolUse)
4. Long skill body explaining the domain → SKILL with extracted references
5. 5+ skills firing on one prompt → description-specificity audit, not new skill
6. Subagent with broad tool access → AGENT with restricted allowed-tools
7. "Save fact across sessions" via skill → MEMORY CONFIG
8. "Wrap MCP server output as raw dump" → MCP WRAPPER with verdict layer

## See also

- [[6-layer-taxonomy]] — characteristics of each layer
- [[defense-in-depth]] — when to layer enforcement
- [[patterns]] § "Agent-team shapes" — the six team shapes, the control-flow selection rule, persistent vs fresh agents
- Harness-Advisor SKILL.md (`forge-triage/SKILL.md`) — the 36-cell action matrix + worked examples
