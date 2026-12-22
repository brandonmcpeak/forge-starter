---
release: core
name: forge-triage
description: "Works out the simplest thing that would fix a repeated annoyance or need: a rule, a skill, a helper, or an automatic step, and whether they already have one."
target: claude-code
target-envs:
  - claude-code
metadata:
  author: forge
  version: 2.2.0
  last_verified: 2026-12-08
  last_evolution: "2026-12-08: Process step 5b placement test and a Placement: verdict line (host purpose quoted; nearest file and precedent are not fits; a plan's chosen home does not skip it; no home is a gap put to the operator). Prior: 2026-10-02: composite LOOP bucket added as step 0 of the decision tree. A loop frames the six buckets rather than competing with them; its parts re-triage into the six. New per-layer/triage-loop.md, plan-loop.md, review-loop.md and forge/references/loop-design/. Prior: 2026-05-15 rewrite as the Harness-Advisor (36-cell matrix, 7 worked examples)."
  source: tripleyak/SkillForge Phase-0 gate
---

# Harness-Advisor — Bucket Routing & Action Recommendation

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

Phase-0 gate that runs before any new harness component is built. The Harness-Advisor
combines two functions: **bucket classification** (which layer does this belong in?)
and **action recommendation** (should I CREATE, USE_EXISTING, IMPROVE, COMPOSE,
EXTEND, or CLARIFY?). The output is a structured verdict + scaffold path + template
suggestion that downstream sub-skills (`forge-plan`, `forge-build`) consume.

**A plain correction ("it keeps doing X", "stop doing Y") is a RULE, and this is the whole job:** check that no rule already says it, draft one short rule, show it, and on their yes write it to the rule home (see `forge/references/per-layer/build-rule.md`). No plan, panel or eval. Where a rule router exists, the full process below still runs.
**The one exception:** if a single slip could delete, send or spend something, it is a HOOK, not a rule.
**Never ask the user to pick a layer, tier or action.** Decide it, and say it in plain words ("I will save this as a standing instruction").

## When This Sub-Skill Runs

Invoked automatically by the main `/forge` orchestrator, by `forge-build`
before any scaffold work begins, and proactively before any edit to a deployed
component. Can also be invoked directly via `/forge triage`.

When forge work is spawned out of friction discovered in another session, this triage verdict plus
the plan path `forge-plan` produces are the first output. Do not edit a deployed component before
that plan path exists.

## Model & Effort

Only where `~/.claude/rules-conditional/model-effort-selection.md` exists (authority: its § "How to
derive it"): this triage session, and the `forge-plan` / `forge-evolve` work it routes to, floor at
**`[Opus|xhigh]`** — downgradeable to `high` for a single-file, single-component fix, stated not
silent. `forge-build` is excluded. Otherwise use the model this chat is already on.

## The 6-Bucket Decision Tree

### Step 0 — the loop frame (asked first, added 2026-10-02)

```
"Does it run, repeat, or advance a stage WITHOUT a prompt per step?"
   (a clock · a file landing · an upstream stage finishing · an explicit /goal or /loop)
│
├─ YES → LOOP (composite). Load forge/references/per-layer/triage-loop.md.
│        Name the parts, then send EACH part through the six-bucket tree below
│        (a skill the loop invokes → SKILL; a guard → HOOK; the runner, plist,
│        prompt and state files → project code in the repo that owns the work).
└─ NO  → the six-bucket tree below.
```

Disambiguation, so the frame does not over-fire:
- A skill, sub-agent or wrapper that retries inside one invocation is not a loop. "Iterating until a check passes" means an explicit `/goal` or `/loop`.
- If the operator would arrive to an artifact something prepared before they got there (a morning panel, a drafted reply), the preparing step IS a loop stage, even when the request is phrased around the artifact.
- A hook fires on the agent's own tool events in a session someone started: not a loop. "Remind me on a date" is a human-commitment tracker entry: not a loop.
- Auto-apply what I approve one by one: `forge-eval` decisions.

LOOP is not a seventh sibling layer. It frames the six, so the six-bucket precedence below still applies to each part.

### The six buckets

```
"I want to add new behavior to my Claude Code setup"
│
├─ Is it safety-critical or destructive-action-blocking?           → HOOK (PreToolUse)
├─ Does it need to fire on a specific tool/event?                  → HOOK (PostToolUse | SessionStart | Stop | UserPromptSubmit | PreCompact | PostToolUseFailure)
├─ Is it a persistent declarative constraint the agent reads?      → RULE
├─ Is it a workflow with multiple steps + intent activation?       → SKILL
├─ Should it run in its own context with restricted tools?         → AGENT (sub-agent)
├─ Does it wrap an external service/API?                            → MCP WRAPPER (skill that loads MCP tools)
└─ Is it persistent state to inject into future sessions?           → MEMORY CONFIG (AGENTS.md / MEMORY.md; Claude loads AGENTS.md through its CLAUDE.md shim)
```

When two buckets look applicable, prefer **HOOK > SKILL > RULE**. A safety-critical
behavior should always live in HOOK; declarative-prose-only behavior should live
in RULE; everything else with multi-step procedural intent lives in SKILL.

**More than one agent on the same job** (a pipeline, a fan-out, a reviewer pair, a supervisor, separate sessions)? Read `forge/references/bucket-decision-tree.md` Question 5 for the bucket, then `forge/references/patterns.md` § "Agent-team shapes" for the shape and runtime, and put both in the triage output so `forge-plan` Step 4a starts from them. (Added 2026-12-08: the Q5 pointer had no loader on the triage path; found by the meta-skill gate's first cross-lineage review.)

## The 6 Actions

The triage verdict spans all 6 buckets:

| Action | Meaning |
|---|---|
| `USE_EXISTING` | A component for this already exists; surface its path and end the flow. |
| `IMPROVE` | A component is close but doesn't fully cover the intent — invoke `forge-evolve`. |
| `CREATE` | New component, no existing match — invoke `forge-plan`. |
| `COMPOSE` | Multiple existing components compose to solve this — propose an orchestrator. |
| `EXTEND_EXISTING` | Add capability or reference to an existing component — typically a sub-skill spin-out or a new reference. |
| `CLARIFY` | Intent is ambiguous, ask the user to disambiguate before classifying. |

## Action × Bucket Matrix (36 cells)

The action recommendation depends on the bucket AND the search outcome. Use this
matrix as a guide:

| Bucket  | USE_EXISTING                                                | IMPROVE                                            | CREATE                                                       | COMPOSE                                                | EXTEND_EXISTING                                  | CLARIFY                                |
|---------|--------------------------------------------------------------|---------------------------------------------------|--------------------------------------------------------------|--------------------------------------------------------|--------------------------------------------------|----------------------------------------|
| HOOK    | Existing hook at `~/.claude/hooks/<name>.js` already fires for this matcher + event. | Hook exists but matcher too narrow / missing branch. Evolve it. | No hook covers this event+matcher → scaffold in `staging/hooks/`. | Rare — hooks rarely compose. Sometimes a PreCompact + Stop pair is a "compose". | Add new event to existing hook (e.g., add Edit matcher to a Write-only hook). | Hook event itself unclear — ask when it should happen, in everyday words, then pick the event yourself. |
| RULE    | Rule already at the rule home: `~/.claude/rules/my-claude/<topic>.md`, or `~/.claude/rules-conditional/<topic>.md` where a rule router exists. | Rule exists but doesn't cover the new violation pattern; refine. | No rule covers the constraint — scaffold in `staging/rules/`. | Compose multiple rules into a higher-level one (rare). | Add a hard rule, exemption clause, or section to existing rule. | Constraint vs. workflow ambiguity — clarify if it's declarative or procedural. |
| SKILL   | Skill at `~/.claude/skills/<name>/` or in a plugin.          | Skill exists but description / body needs evolution. | No skill covers the workflow — scaffold in `staging/skills/`. | Two skills compose into a meta-skill (Tier 3+). | Add sub-skill, reference, or script to existing skill. | Workflow scope ambiguous — clarify use cases. |
| AGENT   | Sub-agent at `~/.claude/agents/<name>.md` or plugin agent.   | Agent exists but tool restriction or system prompt needs tightening. | No agent covers the role — scaffold in `staging/agents/`. | Multiple agents compose in a panel (e.g., synthesis-panel). | Add example, tool, or examples block to existing agent. | Role scope ambiguous — clarify single responsibility. |
| MCP     | Wrapper skill already exists for this service.               | Wrapper exists but verdict-not-data discipline drifting. | No wrapper for this MCP server — scaffold in `staging/mcp-wrappers/`. | Wrap multiple MCP servers into a unified verdict skill (rare). | Add a new tool to wrapper's `allowed-tools` (after confirming need). | Service scope ambiguous — which MCP server, which tools? |
| MEMORY  | Memory entry already in AGENTS.md / MEMORY.md.   | Memory exists but is stale / wrong scope / missing **Why:**. | No memory entry for this fact — scaffold an entry. | Multiple memories collapse into one consolidated entry. | Add a clarifying clause to an existing memory entry. | Type ambiguous — user / feedback / project / reference? |
| LOOP *(composite)* | A live loop covers it (`list_scheduled_tasks`; `launchctl list` where launchd jobs exist; the loop registry if one exists). | A live loop is close — audit it with `forge/references/per-layer/review-loop.md`, then fix the findings. | No loop covers it → `forge/references/per-layer/plan-loop.md` writes a loop spec in the owning repo from `forge/assets/templates/loop/loop-spec-template.md`. | Existing loops chain into a pipeline — design the stage handoffs (`forge/references/loop-design/trigger-selection.md` §Pipelines). | Add a stage to an existing pipeline. | The trigger or the human touchpoint is unclear — ask which. |

## Routing Keywords per Layer

| Layer  | Routing keywords |
|--------|---|
| Hook   | "block X", "always do Y after", "intercept", "deterministic", "gate", "validate before commit", "inject context every time", "fire when", "prevent" |
| Rule   | "convention", "standard", "preference", "always do X", "discipline", "exemption clause", "friction log", "naming convention" |
| Skill  | "workflow for X", "when user says Y do Z", "multi-step procedure", "create skill", "extend skill", "audit X" |
| Agent  | "delegate to", "parallel", "restricted-tool worker", "specialist", "spawn for X", "review X by Y" |
| MCP    | "wrap MCP", "use Sanity / Stripe / Context7 as tool", "verdict-not-data", "API access through Claude" |
| Memory | "remember X across sessions", "AGENTS.md global or per-subtree", "MEMORY.md entry", "persist preference" |
| Loop *(composite, step 0)* | "runs itself", "every night / every morning", "unattended", "launchd", "when this file lands", "picks up whatever is waiting", "reaches me when it gets stuck", "next stage", "pipeline", "dead-man", "heartbeat" |

## Anti-Patterns (8 entries)

| Anti-pattern | Why it's wrong | Correct bucket |
|---|---|---|
| "Add a 5-paragraph rule explaining X" | Rules need adherence; verbose prose doesn't enforce. | HOOK if safety-critical; SKILL if multi-step. |
| "Inject context every prompt" via a rule | UserPromptSubmit hook is deterministic; rule-reading is probabilistic. | HOOK (UserPromptSubmit) |
| "Block destructive action via instruction" | Instruction-only enforcement fails. | HOOK (PreToolUse) |
| "Write a long skill body explaining the domain" | Body bloat violates progressive disclosure. | SKILL with extracted `references/` |
| "5+ skills firing on one prompt for routing" | Vague descriptions create ambient firing across the catalog. | Description-specificity audit — sharpen the existing skill, don't add another. |
| "Subagent with broad tool access for everything" | Defeats the focused-context advantage of sub-agents. | AGENT with restricted `allowed-tools` list |
| "Save this fact across all future sessions" via a skill | Skills don't persist between sessions. | MEMORY CONFIG (AGENTS.md or MEMORY.md) |
| "Wrap MCP server output as raw dump" | Violates verdict-not-data discipline; user faces unstructured API output. | MCP WRAPPER with verdict synthesis layer |

## Worked Examples (one per bucket + extras)

### Example 1 — HOOK (PreToolUse)

**User intent:** "Block `git --no-verify` so I can't accidentally skip pre-commit hooks."

**Triage verdict:**

```
Bucket: HOOK (PreToolUse)
Action: USE_EXISTING — if `~/.claude/hooks/block-no-verify.js` already exists; else CREATE.
Reason: Safety-critical, deterministic, fires on Bash tool with `--no-verify` arg. Rule-based enforcement would be probabilistic.
Suggested scaffold (if CREATE): staging/hooks/block-no-verify.js
Template: forge/assets/templates/hook/pretooluse-template.js
```

### Example 2 — HOOK (PostToolUse)

**User intent:** "Always remind me to use wikilinks when I write markdown files inside my notes folder."

**Triage verdict:**

```
Bucket: HOOK (PostToolUse)
Action: USE_EXISTING — if `~/.claude/hooks/wikilink-hint.js` already exists; else CREATE.
Reason: Fires on a specific tool event (PostToolUse on Write|Edit of *.md inside the notes folder). Annotates the agent context with a [WIKILINK-HINT] block.
Suggested scaffold (if CREATE): staging/hooks/wikilink-hint.js
```

### Example 3 — RULE

**User intent:** "I want a naming convention for meeting note files — `MEETING_NOTES_<topic>_YYYY-MM-DD.md`."

**Triage verdict:**

```
Bucket: RULE
Action: CREATE
Reason: Declarative constraint with no enforcement need (file names are reviewable post-hoc). Multi-step? No. Cross-session? Yes. → RULE.
Suggested scaffold: staging/rules/meeting-note-naming.md
Template: forge/assets/templates/rule/declarative-rule-template.md
Recommended sections: BLUF + 3-4 hard rules + exemption clause (+ friction log header only where a rule router exists).
```

### Example 4 — SKILL

**User intent:** "I want a workflow that audits the SEO of a single page — title, meta, headings, schema, internal links."

**Triage verdict:**

```
Bucket: SKILL
Action: USE_EXISTING — if a skill such as `seo-page` is installed; else CREATE.
Reason: An installed `seo-page` skill covers single-page SEO audit. If user intent differs, route IMPROVE or EXTEND_EXISTING.
Suggested scaffold (if CREATE): staging/skills/seo-page-custom/
Tier: 2 (workflow with references)
Template: forge/assets/templates/skill/workflow.md
```

### Example 5 — AGENT (sub-agent)

**User intent:** "A specialist that reviews ad copy in parallel for 3 platforms — Google, Meta, LinkedIn."

**Triage verdict:**

```
Bucket: AGENT (sub-agent)
Action: CREATE
Reason: Restricted-tool specialist (Read + Bash only); spawned in parallel for context isolation; single responsibility (ad copy review per platform).
Suggested scaffold: staging/agents/ad-copy-reviewer.md
Template: forge/assets/templates/agent/subagent-definition-template.md
Embedded discipline reminders required: file-references and frontmatter; wikilink and release-tag only where the setup uses them (subagents bypass parent hooks).
```

### Example 6 — MCP WRAPPER

**User intent:** "A skill that uses Sanity MCP to query my content for SEO opportunities."

**Triage verdict:**

```
Bucket: MCP WRAPPER (skill that loads MCP tools)
Action: CREATE
Reason: Wraps an external service via MCP; needs verdict-not-data synthesis (not raw GROQ query dumps).
Suggested scaffold: staging/mcp-wrappers/sanity-seo.md
Template: forge/assets/templates/mcp/mcp-wrapper-skill-template.md
allowed-tools (minimal): mcp__Sanity__query_documents, mcp__Sanity__get_schema
Verdict shape: structured SEO-opportunity list, NOT raw query results.
```

### Example 7 — MEMORY CONFIG

**User intent:** "Remember my voice rules for the newsletter skill across all future sessions."

**Triage verdict:**

```
Bucket: MEMORY CONFIG
Action: CREATE
Reason: Cross-session persistence of feedback-type preferences. Scope: per-project (the newsletter skill lives in a specific project subtree) → MEMORY.md.
Suggested scaffold: ~/.claude/projects/<project-slug>/memory/feedback-newsletter-voice-rules.md + MEMORY.md index entry.
Template: forge/assets/templates/memory/memory-md-entry-template.md
Type: feedback (per auto-memory taxonomy). Include **Why:** and **How to apply:** lines.
```

### Example 8 — LOOP (composite)

**User intent:** "When something is waiting in my review list, put a card in my morning that opens it for me."

**Triage verdict:**

```
Bucket: LOOP (composite) — something must check the queue every day without a prompt
Action: CREATE
Shape: state-armed card
Parts:
  - daily armer (reads the queue, queues ONE card only if input is waiting and no card is queued) → project code (owning repo)
  - calendar job (a Claude scheduled task, or launchd where the setup uses it), early enough that the card exists before the morning starts → project code (plist, if launchd)
  - canned card body rendered from a versioned template → project code (template); loop-checklist §E exemption
  - heartbeat file written every run + an independent probe that goes loud when it is stale → project code + the probe's own home
Scaffold: LOOP_SPEC_<name>_<YYYY-MM-DD>.md in the owning repo
Template: forge/assets/templates/loop/loop-spec-template.md
Next sub-skill: forge-plan (loop) → forge/references/per-layer/plan-loop.md
Notes: never re-arm from inside the card (a card is a card until clicked); no model anywhere — the logic is deterministic.
```

## Process

1. **Extract intent.** Strip generic words ("skill", "create", "build", "add") to isolate the functional intent.

2. **Ask the loop frame first (Step 0), then run the 6-bucket decision tree.** If the frame says LOOP, load `forge/references/per-layer/triage-loop.md` and run the tree once per part. Otherwise walk the six questions top-to-bottom; the FIRST match wins. For tie-cases, apply the precedence rule: HOOK > SKILL > RULE.

3. **Check the ecosystem index** via `triage_intent.py` to detect existing coverage:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/triage_intent.py" "<intent>" --json
   ```

   If the cache is stale (>24h) or missing, rebuild first:

   ```bash
   python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/ecosystem_index.py" --refresh
   python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/triage_intent.py" "<intent>" --json
   ```

   **3b. Overlap screen (bucket SKILL, every action except CLARIFY; pilot, decision due 2026-12-11).** `triage_intent.py` matches words; this matches meaning against every installed skill, in about a second, offline (local Ollama embeddings):

   ```bash
   S="${CLAUDE_SKILL_DIR}/../forge-eval/scripts/skilleval.sh"
   SKILLEVAL_CALLER=forge-triage "$S" screen ~/.claude/skills/<name>                       # IMPROVE / EXTEND: an existing skill
   SKILLEVAL_CALLER=forge-triage "$S" screen --name <name> --description "<draft description>"   # CREATE: nothing on disk yet
   ```

   Read the top matches as **candidates**: a score of 0.85 or more is evidence for USE_EXISTING or COMPOSE, so name that skill in `Reason:`; a whole family scores 0.75 to 0.85, so judge those by reading both descriptions. Ollama down (exit 3) → write `skipped (Ollama down)` and go on. Tool not installed (no script at `$S`, exit 2, or no terminal tools at all) → compare against the skill descriptions this chat already lists, and write `skipped (no screen tool here)`; never ask the user to install it. Record the line `Overlap screen:` in the verdict.

4. **Resolve the action** by combining bucket + ecosystem result via the Action × Bucket matrix above.

5. **Detect anti-patterns.** Cross-check against the 8-entry anti-pattern table; if a match, reroute to the corrected bucket.

5b. **Placement test (IMPROVE, EXTEND_EXISTING, COMPOSE; added 2026-12-08).** Before you name a host file, quote the host's own stated purpose (its description, BLUF or header line) and ask: does this content fit that purpose? "It is the nearest file that already fires on this work" is not a fit; neither is "a plan or an earlier commit put similar content there" (precedent is not a decision). A plan that already chose the home does not skip this test. Answers:
   - **Fits** → go on.
   - **Does not fit, and a better home exists** (usually the domain repo's own `.rules/`, `docs/patterns/` or `AGENTS.md` load table for work procedure; when that repo has no load table, a rule in the rule home, with `load_scope: subtree-lazy` where a rule router exists) → route there, and leave at most a one-line pointer in the first host.
   - **No logical home exists** → say so as an architecture gap, do quick research if it would inform the choice, and put the placement to the operator, in plain words (a structural, hard-to-reverse choice is theirs; use `asking-and-deciding` if it is installed). Do not build into the nearest file meanwhile.
   Record the line `Placement:` in the verdict.

6. **Substitution check (always).** Name each step in the component, or in the work it automates, that classifies, labels, routes, ranks, or gates on text and is done by a model call today. For each, ask whether an adopted cheaper capability fits: `cheap-sorter`, where installed (Jev: text-grounded sort / tag / route / rerank with a calibrated confidence, after any free rule; not for answers that live in someone's head, and text naming clients or people is privacy-dropped). Record the result in the output line `Substitution check: none | <capability> @ <step> (why it fits)`. A candidate is not a build order: it is evaluated through that capability's own calibration (`cheap-sorter` Step 4) before anyone proposes the swap. No such capability installed → write `Substitution check: none (no cheaper tool here)` and go on. The line is required so a later count can show whether this check ever fires.

6b. **Research basis (CREATE, IMPROVE, EXTEND_EXISTING, COMPOSE; added 2026-12-09).** Before the verdict routes to a build, apply `~/.claude/rules-conditional/research-before-build.md` where it exists: look in the research registry for this component's purpose, judge what you find with the four checks (purpose, elite, current, evidence; default: not sufficient), and size the research (none / reuse / quick look / full Titan / unclear: ask the operator with the design shown first). Where that file does not exist, do a quick web look only when the build rests on outside know-how you are not sure of, and write `none: <why no research is needed>` or `quick look: <what you read>`. Record the line `Research basis:` in the verdict. A new kind of skill or a harness change that alters behavior broadly is the full route.

6c. **First case (CREATE, IMPROVE, EXTEND_EXISTING, COMPOSE; added 2026-12-10).** Name the first piece of real, tracked work this component will run on: what it is, its anchor (an issue, queue row, plan line or other tracked item), and its date. Prefer work already scheduled. If there is none, write `none: park (<why>)` and park the capability with its likely users and a revisit trigger instead of building it to wait for use. Where the setup has no tracker, a direct request is its own first case: write `<what they asked for>, this chat, <today>` and never park it. Why: a capability built with no first case tends to wait for a use that never comes. Record the line `First case:` in the verdict.

7. **Emit the structured verdict** in the format shown in the worked examples. For a plain-language user, lead with one plain sentence: what you will make, and what will change for them.

8. **Await user confirmation** before routing to a downstream sub-skill on CREATE / IMPROVE / EXTEND_EXISTING / COMPOSE actions. USE_EXISTING ends the flow.

9. **Route** based on confirmed action:
   - USE_EXISTING → end, surface the existing component path
   - IMPROVE → invoke `forge-evolve`
   - CREATE → invoke `forge-plan` with bucket + scaffold path passed through
   - COMPOSE → invoke `forge-plan` with compose context
   - EXTEND_EXISTING → invoke `forge-evolve` or directly `forge-build --extend <path>`
   - CLARIFY → ask the disambiguating question, re-run triage with refined intent

## Output Format

Every Harness-Advisor invocation produces this structured verdict:

```
Bucket: <HOOK (event) | RULE | SKILL | AGENT | MCP WRAPPER | MEMORY CONFIG | LOOP (composite)>
Action: <USE_EXISTING | IMPROVE | CREATE | COMPOSE | EXTEND_EXISTING | CLARIFY>
Reason: <one-line rationale>
Suggested scaffold (if CREATE/EXTEND): <path under staging/<layer>/; for LOOP, a loop spec in the owning repo>
(LOOP only) Shape + Parts: <shape>; one line per part → its layer bucket or "project code (<owning repo>)"
Template: <path under forge/assets/templates/<layer>/>
Next sub-skill: <forge-plan | forge-evolve | none>
Substitution check: <none | <capability> @ <step> (why it fits)>
First case: <CREATE/IMPROVE/EXTEND/COMPOSE only: <named real work>, <anchor>, <YYYY-MM-DD> | none: park (<why>) | n/a (USE_EXISTING, CLARIFY)>
Overlap screen: <SKILL bucket only: top 3 installed skills with scores, e.g. seo-geo 0.83 | skipped (<reason>) | n/a (not a skill)>
Placement: <IMPROVE/EXTEND/COMPOSE only: host purpose "<quoted>" → fits | moved to <home> | no home (gap, put to the operator) | n/a (CREATE)>
Research basis: <one of: `[[RESEARCH_REPORT_<topic>]] (verdict: reuse | extend | new)` | `quick look: [[SEARCH_SURVEY_<topic>]]` | `none: <why no research is needed>` | `none: not a build` | `skipped by the operator <date>`; USE_EXISTING writes `none: not a build`; an unclear route asks the operator first>
Notes: <any anti-pattern flags, embedded-discipline requirements, governance-pause requirements (only where `~/.claude/hooks/governance-protector.js` exists)>
```

## Bypass Conditions

**Soft bypass.** If the user says "build a new <bucket>" explicitly (e.g., "create a new hook"), the Harness-Advisor still runs the decision tree but with reduced friction:
- CREATE: proceed immediately without asking for confirmation.
- USE_EXISTING (≥80% similarity): surface a warning but respect the user's explicit creation intent.
- IMPROVE / COMPOSE / EXTEND_EXISTING: still ask — the user may not know these options exist.

**Hard bypass.** `/forge build --no-triage --layer <name> <intent>` skips the Harness-Advisor entirely. Use only when the user has already confirmed both bucket and novelty.

## Emitting a Duplicate Warning to /aiops

If the verdict is USE_EXISTING and the user proceeds anyway (override), emit a structured warning to the AI Ops queue for later ecosystem cleanup. Only where that queue exists (an AIOps queue folder beside the Forge folder: `ls "${CLAUDE_SKILL_DIR}/../../.."`; or `AIOPS_QUEUE_PATH` is set); otherwise skip it and say in one line that a similar component already exists:

```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/aiops_emit.py" \
  --type issue \
  --title "Duplicate component attempt: <intent>" \
  --tags "duplication,triage,<bucket>" \
  --priority p3 \
  --body "User attempted to create a <bucket> for '<intent>' despite USE_EXISTING result for '<existing-name>' (score: X%)."
```

This surfaces duplication patterns for the monthly ecosystem cleanup pass.

## Output Artifacts

The Harness-Advisor produces no persistent artifacts on its own. Routing decisions are passed inline to the next sub-skill via the verdict block. The raw `triage_intent.py` JSON output is printed to the console for transparency. If the user wants a permanent record (rare), invoke with `/forge triage --emit-record` to drop a `triage-record-<timestamp>.md` in `_workspace/triage-records/` (or `triage-records/` in the user's folder when there is no `_workspace/`).

## See Also

- `forge/references/bucket-decision-tree.md` — long-form deep reference for the 6-bucket logic
- `forge/references/6-layer-taxonomy.md` — the harness model overview
