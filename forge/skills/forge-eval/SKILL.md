---
release: core
name: forge-eval
description: "Tests a skill or helper with a few real tries and says what passed."
---

# Harness Component Evaluation Pipeline

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

## Layer Awareness

This sub-skill operates with assertion-testable scope across the 6 harness layers — only certain layers expose a testable surface.

### How to dispatch

1. Resolve the layer from the target path or `--layer <name>` flag.
2. Load `forge/references/per-layer/eval-<layer>.md` for the per-layer eval methodology (hook: synthetic stdin replay + JSON stdout assertions; skill: prompt-replay + workflow correctness; agent: subagent dispatch + scoped-tool assertion).
3. Apply the shared executor → grader → analyzer/comparator pipeline below plus the per-layer assertion shape.

### Layer applicability for this sub-skill

- ✅ Full: **hook, skill, agent** — each has a deterministic test surface.
- ⚠️ Partial: **rule, mcp, memory** — these layers are best validated by watching whether they are followed (a friction log, where one is kept) rather than assertion-replay. They have no per-layer eval file; the synthetic-coverage approach is in `forge/references/eval-strategy.md`.

When invoked against rule/mcp/memory, prompt the user: "This layer doesn't have a direct assertion-replay surface. Suggested: run `forge-review` for adherence audit, or use the partial-coverage approach in `forge/references/eval-strategy.md`." Refuse without that confirmation.

Run structured evaluations against Claude Code harness components to verify triggering,
correctness, and quality using a multi-agent pipeline.

## Process

### Step 1: Define Eval Set

> **The eval set IS the acceptance layer.** A component is DONE when it passes this set at a stated threshold — see the doctrine + the golden/edge/adversarial tiers in `forge/references/eval-strategy.md`. Author against `forge/assets/eval-set.schema.jsonl` and lint with `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/eval_lint.py" <set>.jsonl` before running. Keep all three tiers (golden 40-80 / edge 20-50 / adversarial 10-20); pin each applicable guardrail (`forge/references/guardrails.md`) as an adversarial entry so the guardrail is falsifiable, not advisory.

Accept eval definitions from:
- **Path to eval set JSON**: `evals/evals.json` or user-specified file
- **Inline prompts**: User provides eval queries directly
- **Auto-generated**: Generate from skill description (see Step 1b)

**Eval set JSON schema:**
```json
{
  "skill_name": "my-skill",
  "skill_path": "./my-skill",
  "evals": [
    {
      "eval_id": 0,
      "eval_name": "descriptive-name",
      "prompt": "The user's task prompt",
      "input_files": [],
      "assertions": [
        {
          "name": "output-has-score",
          "check": "Output contains a numeric score between 0-100",
          "weight": 1.0
        }
      ],
      "should_trigger": true
    }
  ]
}
```

#### Step 1b: Auto-Generate Eval Set

If no eval set exists, generate one:
1. Read the skill's SKILL.md description and instructions
2. Run `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/generate_eval_set.py" <skill-path>` to produce a starter set
3. Present the generated set to the user for review and editing
4. User approves or modifies before proceeding

Steps 2 to 5 closely follow the `skill-creator` skill by Anthropic (Apache License 2.0), changed for Forge. Credits and license: `../../UPSTREAM.md`.

### Step 2: Set Up Workspace

Create the eval workspace **outside** the skill directory to avoid confusing eval
artifacts with skill files. Use a sibling directory or a dedicated location:

```
eval-workspace/
  iteration-1/
    eval-0/
      eval_metadata.json        # Assertions and config for this eval
      with_skill/
        outputs/                # Skill execution outputs
        timing.json             # Token count + duration
        grading.json            # Assertion results + evidence
      baseline/
        outputs/
        timing.json
        grading.json
    eval-1/
      eval_metadata.json
      with_skill/
        outputs/
        timing.json
        grading.json
      baseline/
        outputs/
        timing.json
        grading.json
    benchmark.json              # Aggregated metrics
    benchmark.md                # Human-readable report
```

For each eval directory, create `eval_metadata.json` from the eval set entry:
```json
{
  "eval_id": 0,
  "eval_name": "descriptive-name",
  "prompt": "The user's task prompt",
  "assertions": [...],
  "should_trigger": true
}
```

### Step 3: Execute Eval Runs

For each eval in the set, spawn two parallel runs:

**With-skill run** (delegate to `agents/forge-executor.md`):
```
Execute this task:
- Skill path: <path-to-skill>
- Task: <eval prompt>
- Input files: <eval files if any, or "none">
- Save outputs to: <workspace>/iteration-<N>/eval-<ID>/with_skill/outputs/
- Outputs to save: <what the assertions check>
```

**Baseline run** (delegate to `agents/forge-executor.md`):
- For new skills: run without the skill loaded
- For improved skills: run with the previous version (snapshot it first)

Save timing data to `timing.json` in each run directory:
```json
{
  "total_tokens": 84852,
  "duration_ms": 23332,
  "total_duration_seconds": 23.3
}
```

### Step 4: Grade Results

Delegate to `agents/forge-grader.md` for each completed run:

1. Grade against assertions defined in eval_metadata.json
2. Save results to `grading.json` per run:
```json
{
  "eval_id": 0,
  "run_type": "with_skill",
  "assertions": [
    {
      "name": "output-has-score",
      "passed": true,
      "evidence": "Found score: 87/100 on line 14"
    }
  ],
  "pass_rate": 1.0
}
```

### Step 5: Aggregate and Analyze

1. Run `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/aggregate_benchmark.py" <workspace>/iteration-<N> --skill-name <name>`
2. This produces `benchmark.json` and `benchmark.md` with:
   - Pass rate per eval (with_skill vs baseline)
   - Average time and token usage
   - Improvement ratio (with_skill / baseline)

3. Delegate to `agents/forge-analyzer.md` to:
   - Surface patterns that aggregate stats might hide
   - Identify consistently failing assertion types
   - Flag regressions from previous iterations

### Step 6: Present Results

Generate a summary report:

```markdown
# Eval Report: [skill-name] — Iteration [N]

## Overall
| Metric | With Skill | Baseline | Delta |
|--------|-----------|----------|-------|
| Pass Rate | X% | Y% | +Z% |
| Avg Time | Xs | Ys | -Zs |
| Avg Tokens | X | Y | -Z |

## Per-Eval Results
| Eval | With Skill | Baseline | Status |
|------|-----------|----------|--------|
| eval-0 | PASS | FAIL | Improved |
| eval-1 | PASS | PASS | Maintained |

## Patterns & Insights
[From analyzer agent]

## Recommendations
[Specific improvements based on failures]
```

### Step 7: Collect Feedback

Save user feedback to `feedback.json`:
```json
{
  "reviews": [
    {
      "run_id": "eval-0-with_skill",
      "feedback": "the chart is missing axis labels",
      "timestamp": "2026-03-06T12:00:00Z"
    }
  ],
  "status": "complete"
}
```

Pass feedback to `/forge evolve` for the next iteration.

## Advanced: Blind Comparison

For rigorous A/B testing between skill versions:
1. Delegate to `agents/forge-comparator.md`
2. Pass two directories: `eval-<ID>/with_skill/outputs/` and `eval-<ID>/baseline/outputs/`
3. Comparator assigns random labels (Version A / Version B) so it cannot know which is new
4. Rates each output on assertion criteria from `eval_metadata.json`
5. Returns preference scores without knowing which is "new" vs "old"

## Error Handling

- **Executor timeout**: If a run exceeds 5 minutes, terminate and mark as `"timed_out": true` in timing.json
- **Executor failure**: If a run crashes, save the error to `error.txt` in the run directory and continue with remaining evals
- **Grading failure**: If grading cannot determine pass/fail, mark assertion as `"passed": null` with evidence explaining why
- **Missing files**: If timing.json or grading.json is missing after a run, flag the eval as incomplete in the report
- **Partial completion**: Always aggregate and report whatever results are available — do not block on one failed eval

## Quality Gates

Before marking an eval run as complete:
- [ ] All evals executed (with_skill + baseline)
- [ ] Timing data captured for every run
- [ ] All assertions graded with evidence
- [ ] Benchmark aggregated with pass rate, time, tokens
- [ ] Analyzer patterns documented
- [ ] Results presented to user

## Mode: decision graduation (`/forge eval --decisions <manifest>`)

A second kind of eval: it tests a **routing rule** for an operator's own decisions, not a component. Each case is a decision the operator actually made, harvested from the domain's log through a **domain manifest**; the rule says which classes of decision may auto-apply, which escalate, and which are blocked. A class graduates only on the operator's yes; one harmful case demotes it automatically. **Tiers** (golden / edge / adversarial) sort past cases; **zones** (auto-apply / escalate / block) route new ones. Never merge the two.

Load before acting: `forge/references/decision-graduation/method.md` (doctrine) and, for a run, `forge/references/decision-graduation/eval-build-procedure.md` (the steps). If `forge/references/decision-graduation/estate-overlay.md` exists, load it too.

| Situation | Do |
|---|---|
| A domain wants its decisions to graduate | Copy `forge/assets/decision-graduation/domain-manifest-template.yaml` and `routing-policy-template.yaml` into `<domain repo>/config/decision_graduation/`, map roles, pre-register classes, add `probe_cases`, then run `decision_graduation.py` `class-hash` and `validate` (commands below). **Commit before the first real decision is logged**: that commit is the pre-registration proof. |
| The domain's threshold row fired | Run `eval-build-procedure.md` in a fresh chat on the domain's repo. Labels before rates; one Fork per class; nothing auto-applies until the first graduation builds the runtime reader. |
| Check a graduated class | `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/decision_graduation.py" check --manifest M --policy R` (exit 3 = demotion or suspension owed). |

```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/decision_graduation.py" validate --manifest M --policy R
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/decision_graduation.py" score    --manifest M --policy R [--replay picks.jsonl]
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/decision_graduation.py" report   --manifest M --policy R
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/decision_graduation.py" tier     --manifest M --as-eval-set > set.jsonl && python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/eval_lint.py" set.jsonl
```

Hard lines: a class predicate never reads an operator field or an outcome; no class, band or bar is tuned on the cases being scored; no de-bias evidence means ineligible; the write tier is the floor; graduated acts are do + show, never silent.

## Real-Traffic Evidence (run-logs)

Offline eval sets prove a component works on held-out cases; an **assessment-instrumented** skill (see `forge/references/assessment-instrumentation.md`) also writes a real-traffic run-log at `~/.claude/logs/<skill>-runs.jsonl` (shared envelope: `forge/assets/run-log.schema.json`) — the evidence that it actually *helped on real work*. Read it with:

```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/reassessment_check.py" ~/.claude/logs/<skill>-runs.jsonl --min-runs 5
```

It returns promote / iterate / descope from accumulated runs + operator verdicts — the longitudinal complement to the assertion-replay pipeline above.

## Static pre-check: SkillEvaluator Tier 1 + overlap (pilot, decision due 2026-12-11; only where installed)

**Run this only if `~/.venvs/skillevaluator/bin/skillevaluator` and this skill's own `scripts/skilleval.sh` both exist** (the starter does not carry that script). If either is missing, skip it, say "overlap tool not installed, checked by reading" in one line, and compare the skill's name and description with every installed skill's by reading them. Never install it for someone who did not ask.

A keyless, offline step: NVIDIA SkillEvaluator (Apache-2.0, pinned 1.3.1, own venv `~/.venvs/skillevaluator`), called through `${CLAUDE_SKILL_DIR}/scripts/skilleval.sh`. It stays a standalone tool behind this thin script; Forge does not fold its code in. Overlap uses local Ollama embeddings (`nomic-embed-text`); with Ollama down the script exits 3 and the caller says "skipped".

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/skilleval.sh" tier1   <skill-dir> <out-dir>                    # quality score, PII, harness checks (ignore its Security Scan)
bash "${CLAUDE_SKILL_DIR}/scripts/skilleval.sh" screen  <skill-dir> | --name N --description D   # one skill or a draft vs every installed skill, ~1 s
bash "${CLAUDE_SKILL_DIR}/scripts/skilleval.sh" overlap <out-dir> <skill-dir>...                 # pairwise inside a family
bash "${CLAUDE_SKILL_DIR}/scripts/skilleval.sh" catalog                                          # rebuild the installed catalog (auto when older than 7 days)
```

**Where it is called (each a step on a path that runs anyway; set `SKILLEVAL_CALLER` so uses can be counted):**

| Job | Called by | When it fires |
|---|---|---|
| Build a new skill / improve one | `forge-triage` Process step 3b (`screen`) | every triage of a skill, which forge-build runs first and which fires before any SKILL.md edit |
| Review a skill | `forge-review` Step 2.6 (`tier1` + `screen`) | every `/forge review`, and the review step of forge-plan and forge-evolve |
| Adopt or modify an outside skill | the setup's own skill bake-off procedure, where it has one (`tier1` + `screen`) | every bake-off |
| Periodic sweep, upstream syncs | the setup's own monthly skill review, where it has one (`overlap`, `screen`) | the monthly loop |

**Use log:** every run appends one line to `~/.claude/logs/skilleval-runs.jsonl` (ts, cmd, caller, target, summary), so uses can be counted by caller before the pilot is kept or dropped.

Read the output as **candidates, not verdicts.** Tier 1 security hits are SkillSpector (dropped 2026-11-06 at 99.7% false alarms) and its PII "criticals" can be synthetic test fixtures; the quality rubric was written for registry skills. Overlap ranks pairs well, but a whole family sits at 0.75 to 0.85, and a boundary fix that names a sibling RAISES the score: confirm a fix with a routing check, not the score. Undo: remove the call sites above, this section, `scripts/skilleval.sh`, any `pilot-reports/skillevaluator/` folder, `~/.cache/skilleval/` and the venv.
