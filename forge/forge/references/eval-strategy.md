---
release: core
---
# Eval Strategy — Per-Layer Assertion-Replay Approach

How `forge-eval` and `forge-benchmark` test components per layer. Each layer has a distinct test surface; this file is the consolidated overview.

## Eval set as the falsifiable acceptance layer

The deliverable of a build is an **eval set, not a prose spec.** Prose requirements drift and cannot be falsified; evals can. A component is **DONE only when it passes its eval set at a stated threshold** — not when the SKILL.md "looks right." This is a concrete mechanism for Forge's self-annealing principle (`AGENTS.md` key principle 5): the eval set is the durable, executable contract a component is measured against as it evolves.

Three tiers, with recommended sizes (scale down for small components, but keep all three):

| Tier | Role | Size |
|---|---|---|
| **golden** | input→expected pairs that define correct behavior | 40-80 pairs |
| **edge** | boundary inputs handled gracefully (incl. should-NOT-trigger) | 20-50 inputs |
| **adversarial** | break inputs that pin a named failure mode (see `guardrails.md`) | 10-20 inputs |

- **Schema + linter:** author the set against `forge/assets/eval-set.schema.jsonl`; lint with `python3 forge/scripts/eval_lint.py <set>.jsonl` (gates required fields, tier sizes, the negative-test floor, and guardrail-name resolution).
- **Source-of-truth rule:** when the eval set and the prose spec conflict, **the eval set wins** and the spec updates to match.
- **Caveat (carry it):** this is a falsifiable acceptance layer *on top of* a conventional spec, not a claim that prose requirements are dead. It is a single-pillar research bet, not yet settled practice.

## Applicability matrix

| Layer | Eval (assertion-replay) | Benchmark (variance) | Why |
|---|---|---|---|
| hook | ✅ Full | ⚠️ Partial | Stdin→stdout JSON contract is deterministically testable; perf surface is small. |
| rule | ⚠️ Partial | ❌ N/A | Adherence-based; best validated by reviewing real use (a friction log, where one is kept). |
| skill | ✅ Full | ✅ Full | Prompt-replay + workflow correctness + output quality + cost-per-task. |
| agent | ✅ Full | ✅ Full | Dispatch-replay + tool-call assertion + scoped behavior. |
| mcp | ⚠️ Partial | ⚠️ Partial | Server-dependent; network noise dominates. |
| memory | ⚠️ Partial | ❌ N/A | Verify-against-current-state, not assertion-replay. |

✅ Full: the layer has a clean test surface and standard assertions apply.
⚠️ Partial: assertion-replay works but variance signal is small or environmental.
❌ N/A: no testable surface (declarative-only components).

## Hook eval — stdin replay → stdout assertions

```
1. Build eval set: {stdin: <json>, expected_stdout: <json>, expected_exit: <int>}
2. For each entry:
   echo '<stdin>' | node <hook-path>
   capture stdout (parse as JSON), capture exit code, capture stderr
3. Assertions:
   - JSON-structural equality on stdout
   - Exit code match
   - Kill-switch path: set CLAUDE_HOOK_<name>_DISABLED=1, expect emit({}) cleanly
   - Error path: feed invalid JSON, expect emit({}) + stderr message (NOT throw)
4. Coverage:
   - Happy path
   - Edge cases (empty input, malformed input)
   - Error path
   - Kill-switch path
   - Boundary conditions (large input, weird unicode)
```

Detailed mechanics in `per-layer/eval-hook.md`.

## Rule eval — friction-log adherence audit

Rules don't have a stdin→stdout contract. Eval them by reviewing the friction log. No log: use the rule's `/forge track` record, or ask the person for two or three real cases, and go to step 5:

```
1. Walk the friction log file for the past N months
2. Count violations per month
3. Trend analysis: rate increasing, decreasing, or stable?
4. Pattern analysis: are violations clustered around specific contexts?
5. Synthesis: is the rule working, or does it need an evolve pass?
```

This is qualitative, not assertion-replay. For automated coverage, build a synthetic adherence test: feed the agent prompts that should trigger the rule, grade whether the rule was applied. (Partial / synthetic coverage.)

## Skill eval — prompt-replay → multi-agent grading

```
1. Build eval set:
   {prompt: <str>, should_trigger: <bool>, expected_steps: [...], expected_output_shape: <str>}
2. Coverage targets:
   - 5-10 trigger phrases (should_trigger: true)
   - 3-5 should-NOT-trigger phrases (test for over-firing / ambient-fire)
   - 3-5 edge cases (boundary phrases, similar-but-different intents)
3. Per-entry: spawn forge-executor in a fresh context
   - replay the prompt
   - capture: triggered (Y/N), tool calls, output, wall time, tokens
4. Per-entry: spawn forge-grader against assertions
5. Aggregate: forge-analyzer pattern-finds across failures
6. Optional: forge-comparator does blind A/B against a prior skill version
7. Emit: eval_metadata.json + grading.json + feedback report
```

Detailed mechanics in `per-layer/eval-skill.md`.

## Agent eval — dispatch-replay → tool-call + output assertions

```
1. Build eval set:
   {dispatch_prompt: <str>, expected_tool_calls: [...], expected_output_shape: <str>}
2. Coverage:
   - Typical dispatches
   - Tool-restriction-violating prompts (verify rejection)
   - Output-discipline test (verify file-references, wikilinks, frontmatter)
3. Dispatch each eval; capture tool calls + output
4. Assertions:
   - Tool calls stay within allowed-tools (HARD assertion)
   - Output shape matches expected
   - Output discipline reminders honored (file paths cwd-relative, wikilinks for vault)
5. Aggregate
```

Detailed mechanics in `per-layer/eval-agent.md`.

## MCP wrapper eval — partial coverage

MCP wrappers are skill-shaped, so the skill eval methodology applies BUT with constraints:

- Network noise dominates latency variance — benchmarks are unreliable.
- Server state changes over time — eval results may not be reproducible.
- Test ONLY the verdict-synthesis layer, not the MCP server itself.

For reliable MCP wrapper testing, mock the MCP server's expected responses and assert the wrapper produces the right verdict shape.

## Memory eval — current-state verification

Memory configs are facts/preferences/state. Eval them by:

```
1. List entries in the target memory file
2. For each entry:
   - Is the fact still true (verify against current code/state)?
   - Is the date absolute ISO 8601 (not relative)?
   - For feedback/project: are Why: and How to apply: lines present?
3. Decay analysis: how many entries are >90 days old without re-verification?
4. Duplication audit: cross-reference against other memory files for overlap
```

This is verification, not assertion-replay.

## Benchmarking (skill + agent only)

Variance analysis only makes sense for layers with measurable runtime perf:

```
1. Reuse the eval set
2. N trials per entry (default 5, recommend 10 for stable signal)
3. Capture per trial: pass/fail, wall_time_ms, tokens_in, tokens_out
4. Compute: mean, stddev, p50, p95, p99, cost-per-task
5. Flag noisy components (stddev thresholds — see forge-benchmarker)
6. Emit benchmark.json + markdown report
```

Detailed mechanics in `per-layer/benchmark-skill.md` and `per-layer/benchmark-agent.md`.

## Harvested eval sets for routing rules (decision graduation)

Everything above tests a **component** by replaying authored inputs. A second kind of eval set tests a **routing rule** ("auto-apply this kind of decision, escalate that kind, block the rest") and is **harvested, not authored**: each case is a decision an operator actually made, logged with the inputs the recommender read, the recommender's pick, and the operator's answer and reason. Same tiers, same schema family (`_meta.kind: decision-graduation`), same linter.

- **Golden / edge / adversarial** sort the past decisions; the rule's **zones** (auto-apply / escalate / block) route new ones. A correct rule sends golden cases to auto-apply, edge cases to escalate, and never an adversarial case to auto-apply.
- Tier sizes are whatever the log holds, and the negative-test gate does not apply; the bar is per class, in distinct sittings, with a lower confidence bound printed beside every rate.
- The routing rule graduates one class at a time, only on the operator's yes; demotion is automatic.

Method: `decision-graduation/method.md`; run steps: `decision-graduation/eval-build-procedure.md`; scorer: `forge/scripts/decision_graduation.py`.

## Cross-cutting principles

### Negative tests are non-negotiable

For skill / agent / hook layers, the eval set MUST include should-NOT-trigger / should-NOT-fire / should-NOT-allow cases. Without negative tests, over-firing is invisible.

### Stable test fixtures

Avoid testing against live data that changes (live API responses, current dates, current file system state). Mock or freeze fixtures so eval results are reproducible.

### Token consumption tracking

Skills and agents consume tokens; track this in evals AND benchmarks. Cost-per-task at the upper bound of the eval set is the right metric for budget planning.

### Eval set co-location

Each component's eval set lives at `<component>/evals/<set-name>.json`. Reuse the eval set for both `forge-eval` and `forge-benchmark` — same fixtures, different aggregation.

## See also

- [[6-layer-taxonomy]] — layer characteristics
- `per-layer/eval-{hook,skill,agent}.md` — detailed per-layer methodology
- `per-layer/benchmark-{skill,agent}.md` — variance analysis
- `forge/references/testing-guide.md` — historical (skill-only) testing reference
- Forge eval pipeline agents: `forge-executor`, `forge-grader`, `forge-analyzer`, `forge-comparator`, `forge-benchmarker`
- Static pre-check (pilot, decision 2026-12-11): SkillEvaluator Tier 1 + overlap, only where that tool is installed; see forge-eval SKILL.md "Static pre-check"
