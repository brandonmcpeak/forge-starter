---
release: core
name: forge-review
description: "Checks something Forge made, or any Claude skill, and says in plain words what is good and what to fix."
---

# Harness Component Review & Validation

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

## Layer Awareness

This sub-skill operates across the 6 harness layers (hook, rule, skill, agent, mcp, memory).

### How to dispatch

1. Resolve the layer from the target path (e.g., `~/.claude/hooks/foo.js` → hook; `~/.claude/rules/my-claude/bar.md` or `~/.claude/rules-conditional/bar.md` → rule; `SKILL.md` → skill; etc.) or from explicit `--layer <name>`.
2. Load `forge/references/per-layer/review-<layer>.md` for the per-layer audit checklist.
3. Apply the shared scoring rubric below plus the per-layer criteria. Optionally invoke `--panel` for multi-reviewer synthesis (skill/agent only).

### Layer applicability for this sub-skill

Full coverage on all 6 layers (✅ hook / ✅ rule / ✅ skill / ✅ agent / ✅ mcp / ✅ memory).

**Loops (composite, 2026-10-02):** ✅ `--layer loop` loads `forge/references/per-layer/review-loop.md`: a read-only audit of a LIVE loop against `forge/references/loop-design/loop-checklist.md`, starting from `forge/scripts/loop_receipt.py`.

## Process

### Step 1: Locate Skill Files

Accept input as:
- Path to a skill directory
- Skill name (search in `~/.claude/skills/`)
- URL to a GitHub repository

Read all `.md` files, scripts, and asset files.

### Step 2: Structure Validation

Run the full gate sequence:

```bash
# Structural + trigger-count + target-env validation
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/validate_component.py" <path>

# Security scan (surface any HIGH/MEDIUM findings)
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/security_scan.py" <path>

# Staleness check (warns but does not block)
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/staleness_check.py" <path>

# Hygiene: body changelog, changelog-shaped frontmatter, body over 500 lines (report-only)
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/skill_hygiene.py" <path>
```

Raise every `skill_hygiene.py` finding in the report as a fix-now question with its number
(*"body carries a 29-line evolution log; move it to `references/changelog.md` now?"*). Never
auto-fix. Convention: `forge/references/anatomy.md` § "Version history lives in
`references/changelog.md`".

If `--panel` was passed (or skill is Tier 3–4), also run:
```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/panel_review.py" <path>
# Then invoke Task agents using the prompt files in <path>/review-prompts/
# Collect verdicts with: python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/panel_review.py" <path> --collect <verdict.json>...
```

Manual verification:
- [ ] SKILL.md exists (exact case)
- [ ] No README.md inside skill folder
- [ ] Folder name matches `name` field
- [ ] Valid kebab-case naming (1-64 chars)
- [ ] No "claude" or "anthropic" in name

### Step 2.5: Guardrail Regression (eliciting / judging / autonomous components)

If the component elicits from a human, critiques/judges/rates, assists an expert, or acts autonomously, run the **guardrail regression checklist** — the named failure modes (sycophancy, anchoring, probe-drift, productivity-illusion, premature-solutioning, plus the lighter set) in `forge/references/guardrails.md`. Scaffold the record, fill it, and gate it:

```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/guardrail_regression.py" --scaffold <component-path>   # emits the checklist
# fill each mode: pass | flag | n-a (+ evidence on every flag), then:
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/guardrail_regression.py" --check <record.json>          # fails on any unset / unjustified flag
```

Pure deterministic transforms (lint/format/validate) are exposed to none — record `n-a` and move on; do not theater the checklist onto a component it cannot fail. For eliciting/judging components, pin each live mode as an adversarial eval entry (Step 9) so the guardrail is falsifiable.

### Step 2.6: SkillEvaluator static read (skill layer; pilot, decision due 2026-12-11)

Only where the SkillEvaluator tool is installed. If the script `$S` is not there, the first command below exits 2, or you cannot run commands, skip this step and say so in one line; do not ask the user to install it. Keyless and offline. Two commands, about a minute together:

```bash
S="${CLAUDE_SKILL_DIR}/../forge-eval/scripts/skilleval.sh"
SKILLEVAL_CALLER=forge-review "$S" tier1 <skill-dir> /tmp/forge-review-skilleval/<name>
SKILLEVAL_CALLER=forge-review "$S" screen <skill-dir>
```

- **Use:** the quality score and grade (a trend line across reviews), **PII** hits, the **Harness** rows for `claude-code` (description length, body size, skill-list budget), and the overlap screen's top matches (a score of 0.85 or more is a routing ambiguity to name in the report).
- **Do not use:** the Security Scan section. It is SkillSpector, dropped on 2026-11-06 at 99.7% false alarms; Step 2's `security_scan.py` owns security.
- Ollama down → run `tier1` only and say the screen was skipped.

### Step 3: Frontmatter Audit

| Check | Pass Criteria |
|-------|--------------|
| Name format | kebab-case, 1-64 chars, no leading/trailing hyphens |
| Description present | Non-empty, 1-1024 characters |
| Description has WHAT | Explains capabilities |
| Description has WHEN | Includes trigger phrases |
| Trigger phrase count | 3–5 quoted phrases (hard rule) |
| Description has keywords | Domain-specific terms included |
| No XML tags | No < or > characters |
| Target field | `target: claude-code` (or other valid target) |
| Optional fields valid | license, compatibility (<500 chars), metadata |
| Staleness | `last_verified` present and within 180 days |
| Description matches body | Step 3.5: no critical or major finding. D1 and D3 are reported, not gated: routing lines that live only in the description ("NOT for X, use Y") pull D1 down without being defects |

### Step 3.5: Description claim check (any component with a `description:` field)

A description is what gets a component picked. If it promises more than the body does, the component gets chosen for work it cannot do. Check it with the shared `claim-auditor` agent (`~/.claude/agents/claim-auditor.md`): the description is the claim, the body is the source. This checks whether the body carries each sentence; it does not check whether the component works in the world. Applies to skills, agents, MCP wrappers, and any rule with a `description:` field. Hooks and memory entries have none: write `Description check: n/a (no description field)` and move on. No `claim-auditor` agent in this setup → give the step 3 prompt to one general-purpose helper agent instead, and ask it to return a `Coverage:` line (claims listed), then per finding: severity, `claim_span`, `source_span`, `fix`, and D1 and D3 as scores from 1 (poor) to 5 (good) (D1: the source supports each claim; D3: no claim is stronger than its source).

1. **Write the description to a scratch file**, verbatim, so the auditor can quote exact spans:
   ```bash
   mkdir -p /tmp/forge-review-desc && python3 -c 'import sys,re,yaml; m=re.match(r"^---\n(.*?)\n---\n", open(sys.argv[1]).read(), re.S); print(yaml.safe_load(m.group(1))["description"])' <SKILL.md or agent .md> > /tmp/forge-review-desc/<name>.description.txt
   ```
   If the frontmatter does not parse, or there is no Python, copy the description lines by hand, unchanged.
2. **List the sources:** the body and every file it routes to. Skill: the `SKILL.md` file itself (the auditor skips its frontmatter), `references/`, `scripts/` (docstrings and argument help are enough), `assets/templates/`. Agent: the agent file (its system prompt is the body). Absolute paths.
3. **Dispatch one `claim-auditor`** (Opus high, read-only) with `subagent_type: claim-auditor`. If that type is not loaded in this session, or the agent file changed after the session started (a loaded type keeps its old definition), run it headless from a scratch directory: `claude -p "<prompt>" --agent claim-auditor --model opus --effort high --allowed-tools "Read Grep Glob Bash" --output-format stream-json --verbose < /dev/null > out.jsonl`, and take the audit from the longest assistant text block (a Stop hook can make the last message a close-out line); if that reports the agent "not found", pass the agent file inline with `--agents`. Use this prompt and add nothing about what you suspect, because a hinted audit proves nothing:
   ```text
   artifact: /tmp/forge-review-desc/<name>.description.txt
   sources: <the absolute paths from step 2>
   claim_mode: every-sentence
   scope: every sentence that says what the component does, checks, produces, or covers. Skip trigger-phrase lists ("Use when user says ...", "Triggers on ...") and <example> tags; Step 4 reviews those.
   fetch_budget: 0
   ```
4. **Zero claims listed is a failure, not a pass.** If the return has no `Coverage:` line or lists 0 claims, dispatch once more with the same prompt. If it fails again, report `Description check: FAILED (auditor listed 0 claims)` and do not count the row above as passed.
5. **Check the spans before you use them.** For each critical or major finding, `grep -F` the `claim_span` in the scratch file and the `source_span` in the file it names. Drop any finding whose spans do not check out, and say so in the report.
6. **Use the result.** Each critical or major finding goes in the report's Critical Issues or High Priority list with both spans and the auditor's `fix`; minor findings go under Recommendations. Write the report line `Description check: D1 <n> · D3 <n> · <n> claims listed · <findings by severity>`.

Cost: one Opus reviewer run per component, no web fetches. Do not skip it on a skill or agent; say why if you do.

### Step 4: Triggering Analysis

Assess the description for activation quality:

**Under-triggering risks:**
- Too generic ("Helps with projects")
- Missing common paraphrases
- No domain keywords
- Missing file type mentions (if relevant)

**Over-triggering risks:**
- Too broad ("Processes documents")
- Overlaps with built-in Claude capabilities
- Missing negative triggers for disambiguation

**Generate test queries:**
- 5 queries that SHOULD trigger the skill
- 5 queries that SHOULD NOT trigger
- 3 edge cases (ambiguous queries)

### Step 5: Instruction Quality

| Criterion | Score (0-10) |
|-----------|-------------|
| Specificity | Are instructions actionable? (not "validate properly") |
| Completeness | All workflows covered? |
| Error handling | Common failures addressed? |
| Examples | Concrete examples provided? |
| Progressive disclosure | Detailed docs in references/ not SKILL.md? |
| Length | Under 500 lines / 5000 tokens? |
| Cross-references | Clear links to references/scripts? |

### Step 6: Architecture Review (Multi-skill)

For skills with sub-skills:
- [ ] Main skill has clear routing table
- [ ] Sub-skills have focused responsibilities
- [ ] Cross-references are valid (files exist)
- [ ] Naming follows `parent-child` convention
- [ ] Shared references in parent, not duplicated
- [ ] Agents have clear roles (if Tier 4)

For every component, whatever the tier (added 2026-12-08):
- [ ] Run `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/meta_skill_gate.py" reach <each new or changed file>`. `unreached` → High priority finding: name the step that should load it and add the line there, or mark it `reach: on-demand — <who runs it and when>`. A file listed only under "Reference Files" or a see-also is `unreached` by design. The check proves a reader exists, not that it is the step where the file is needed: judge that here.

For any component where 2+ agents do the work (sub-agents, sessions, chips, reviewers, loops), whatever the tier:
- [ ] The plan or SKILL.md names its team shape and runtime (`forge-plan` Step 4a; `forge/references/patterns.md` § "Agent-team shapes"). Missing → High priority finding
- [ ] The runtime matches the control flow: a fixed or codable split is not run as persistent agents; a reviewer whose value is independence starts fresh; a revise loop caps its retries (2 to 3)

### Step 7: Script Quality (if present)

- [ ] Docstrings with purpose, input, output
- [ ] CLI interface (argparse or similar)
- [ ] Structured output (JSON)
- [ ] Error handling (try/except with clear messages)
- [ ] No hardcoded paths or secrets
- [ ] Minimal dependencies

### Step 7.5: Substitution check (always, scripts or not)

Name each step in the component, or in the work it automates, that classifies, labels, routes, ranks, or gates on text and is done by a model call today. For each, ask whether an adopted cheaper capability fits: `cheap-sorter`, where installed (Jev: text-grounded sort / tag / route / rerank with a calibrated confidence, after any free rule; not for answers that live in someone's head, and text naming clients or people is privacy-dropped). Record the result in the output line `Substitution check: none | <capability> @ <step> (why it fits)`. A candidate is not a build order: it is evaluated through that capability's own calibration (`cheap-sorter` Step 4) before anyone proposes the swap. No such capability installed → write `Substitution check: none (no cheaper tool here)` and go on. The line is required so a later count can show whether this check ever fires (it left no trace in its first two weeks, 2026-10-09 to 10-23).

### Step 8: Generate Skill Health Score

**Scoring methodology (0-100):**

| Category | Weight | Checks |
|----------|--------|--------|
| Frontmatter Quality | 25% | Name, description, format; capped at 15 when Step 3.5 has a critical or major finding or FAILED |
| Trigger Accuracy | 20% | WHAT + WHEN + keywords |
| Instruction Quality | 25% | Specificity, completeness, examples |
| Structure Compliance | 15% | File naming, organization, references |
| Script Quality | 10% | If applicable (full marks if no scripts needed) |
| Progressive Disclosure | 5% | Proper use of 3-level system |

### Step 9: Generate Trigger Eval Set

After reviewing, generate a structured trigger eval set for ongoing testing:

1. Run `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/generate_eval_set.py" <path>` to auto-generate a starter set
2. Review and refine the generated queries:
   - Ensure 8-10 should-trigger queries cover different phrasings and edge cases
   - Ensure 8-10 should-not-trigger queries are near-misses (not obviously irrelevant)
   - Include casual speech, typos, and uncommon domain uses in should-trigger set
3. Save the eval set to `evals/evals.json` in the skill directory

**Good queries** are realistic and specific (include file paths, context, domain details).
**Bad queries** are overly generic ("format this data") or obviously irrelevant.

4. Run `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/optimize_description.py" <path> --eval-set evals/evals.json`
   to score the current description and get improvement suggestions
5. Recommend running `/forge eval <path>` for full functional evaluation

### Step 10: Synthesis Panel Summary (if --panel)

If the panel was run, summarize the panel verdict alongside the health score:

```markdown
## Synthesis Panel Verdict: [PANEL_PASS | PANEL_FAIL]

| Agent | Vote | Notes |
|-------|------|-------|
| Design | APPROVE / REJECT | [key point] |
| Usability | APPROVE / REJECT | [key point] |
| Evolution | APPROVE / REJECT (timelessness: X/10) | [key point] |
| Script | APPROVE / REJECT / N/A | [key point] |

[If PANEL_FAIL: blocking issues and what must change before next pass]
```

On any PANEL_FAIL (a REJECT, or timelessness < 7), route to `forge-evolve`; its Step 1 reads `panel-verdict.json` (send the Evolution agent's breakdown when timelessness is the cause).
If iteration count has reached 3, escalate to user (do not auto-re-route).

### Step 11: Generate Report

```markdown
# Skill Review: [name]

## Health Score: [X]/100

## Summary
[2-3 sentence assessment]

Substitution check: [none | <capability> @ <step> (why it fits)]
Description check: [D1 <n> · D3 <n> · <n> claims listed · <findings by severity> | FAILED (auditor listed 0 claims) | n/a (no description field)]

## Scores by Category
| Category | Score | Notes |
|----------|-------|-------|
| Frontmatter | X/25 | [issues] |
| Triggering | X/20 | [issues] |
| Instructions | X/25 | [issues] |
| Structure | X/15 | [issues] |
| Scripts | X/10 | [issues] |
| Disclosure | X/5 | [issues] |

## Critical Issues (fix immediately)
- [issue 1]
- [issue 2]

## High Priority (fix within 1 week)
- [issue 1]

## Recommendations
- [suggestion 1]
- [suggestion 2]

## Suggested Test Queries
### Should Trigger
1. [query]
2. [query]
3. [query]

### Should NOT Trigger
1. [query]
2. [query]
3. [query]
```
