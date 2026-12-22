---
release: core
name: forge-evolve
description: "Improves a skill, rule or helper they already have. Use for \"it doesn't kick in\", \"it kicks in too often\", \"make it better\"."
---

# Harness Component Evolution & Improvement

> **Forge folder:** `${CLAUDE_SKILL_DIR}/../..`. Every path below that starts with `forge/`, `skills/`, `agents/` or
> `cold-start/` is inside it, not in the user's folder. If Read says such a file does not exist, Forge is linked in
> rather than copied: read `~/.claude/skills/forge/...` for a `forge/...` path instead. Give a helper agent full paths.
> **No Python here?** Do not run the script. Follow `forge/references/without-python.md`, which has the by-hand
> version of every script named below.

## Layer Awareness

This sub-skill operates across the 6 harness layers (hook, rule, skill, agent, mcp, memory).

### How to dispatch

1. Resolve the layer from the target path or `--layer <name>` flag.
2. Load `forge/references/per-layer/evolve-<layer>.md` for the per-layer evolution playbook (hooks: kill-switch, plus the governance-pause workflow only where `~/.claude/hooks/governance-protector.js` exists; rules: friction-log analysis, or the user's own account where there is no log; skills: description tuning + sub-skill spin-out; agents: tool-restriction + system-prompt drift; mcp: verdict-not-data discipline; memory: scope creep + duplication).
3. Apply the shared diagnose-then-iterate logic below plus the per-layer guidance.

### Layer applicability for this sub-skill

Full coverage on all 6 layers (✅ hook / ✅ rule / ✅ skill / ✅ agent / ✅ mcp / ✅ memory).

**Loops (composite, 2026-10-02):** ➡️ evolving a loop = `forge/references/per-layer/review-loop.md` (find what is missing, with failure scenarios), then update its spec and the parts that own each fix. Harness parts (a skill or hook the loop uses) evolve through their own layer.

## Model & Effort

Only where `~/.claude/rules-conditional/model-effort-selection.md` exists (authority: its § "How to
derive it"): this evolve session, and the `forge-triage` / `forge-plan` work that feeds into it, floor at
**`[Opus|xhigh]`** — downgradeable to `high` for a single-file, single-component fix, stated not
silent. `forge-build` is excluded. Otherwise use the model this chat is already on.

## Process

When this evolve session was spawned out of friction discovered in another session, its first output
is the triage verdict and plan path from `forge-triage` / `forge-plan` — not a diagnosis or a fix. Do
not edit a deployed component until that exists.

### Step 1: Diagnose the Issue

**Panel REJECT first.** If the component's folder holds a `panel-verdict.json` with `status: PANEL_FAIL`, that verdict is the diagnosis: fix the dimension named in `failing_agent` (and the timelessness score if it is under 7), then re-run the panel (`forge/references/synthesis-panel.md`). At `iteration >= max_iterations` (3) stop and escalate to the operator; do not start another round. This is the producer-reviewer loop in `forge/references/patterns.md` § "Agent-team shapes" (added 2026-12-10: before this, no step read the verdict).

Otherwise, ask the user or analyze logs to identify the problem category:

**Category A: Triggering Issues**
- Under-triggering: Skill doesn't activate when it should
- Over-triggering: Skill activates when it shouldn't
- Mis-triggering: Wrong sub-skill activates

**Category B: Execution Issues**
- Incomplete workflows: Skill stops before finishing
- Incorrect output: Results don't match expectations
- Missing error handling: Failures not handled gracefully
- Performance: Too slow or too many token used
- Cost: Is there a classify, route, rerank, or verify step here that an adopted cheaper capability could do? Run the substitution check (`forge-review` Step 7.5) and put its `Substitution check:` line in the evolve summary, `none` included.

**Category C: Architecture Issues**
- Missing capability: New use case not covered
- Scale issues: Skill too large, needs decomposition
- Cross-reference problems: Links to non-existent files

**Category D: Quality Issues**
- Inconsistent results: Different outputs for same input
- Vague instructions: Claude interprets differently each time
- Missing examples: No concrete guidance

**Hygiene raise (every skill you touch, whatever the category):**

```bash
python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/skill_hygiene.py" <skill-dir>
```

It reports a version log in the body (`## Changelog` / `## Version` / `## Evolution log`,
`### vX.Y.Z` headings), a changelog-shaped frontmatter key, dated version entries in
`graduation_notes`, and a body over 500 lines. **Raise each finding; never fix it silently.**
Say it in one line with the number: *"This skill carries a 2,542-line evolution log in its body
(~65K tokens per activation). Move it to `references/changelog.md` now?"* On a yes, a changelog
move is mechanical: move the text byte-for-byte, leave one pointer line, and report the body's
`wc -c` before and after. An over-budget body split is only a proposal. It becomes its own packet. **The budget is a tripwire, not the target:** propose the split along how the skill is used (its phases, modes, or callers), so each run reads one required file in full, never "move the biggest chunks until it fits." A split that only gets under the number is the wrong split; the line count can pass while the token cost still fails. Worked example: a meeting-notes skill split into a router body + `phase-analyze.md` + `phase-apply.md`, 1,005 to 122 lines.
If a decision log or project doc names the current changelog location as the home, that owner
decides. Convention: `forge/references/anatomy.md` § "Version history lives in
`references/changelog.md`".

### Step 2: Apply Fix by Category

#### Fix: Under-Triggering

1. Read current description
2. Identify missing trigger phrases
3. Add domain keywords and paraphrases
4. Add file type mentions if relevant
5. Test with 5 queries that should now trigger

**Common causes:**
- Description too generic
- Missing common paraphrases
- Technical jargon without lay terms

**Fix template:**
```yaml
# Before (under-triggers)
description: Analyzes code quality

# After (specific triggers)
description: >
  Static code analysis and quality assessment. Checks code style,
  complexity, security vulnerabilities, and test coverage. Use when
  user says "code review", "code quality", "lint", "static analysis",
  "code smell", "code audit", or "check my code".
```

#### Fix: Over-Triggering

1. Read current description
2. Identify why unrelated queries trigger it
3. Add negative triggers ("Do NOT use for...")
4. Make description more specific
5. Test with 5 queries that should NOT trigger

**Fix template:**
```yaml
# Before (over-triggers)
description: Processes documents for review

# After (specific + negative triggers)
description: >
  Processes PDF legal documents for contract clause extraction and
  compliance review. Use for legal contracts, NDAs, terms of service.
  Do NOT use for general document editing, formatting, or non-legal PDFs.
```

#### Fix: Execution Issues

1. Identify the failing step in the workflow
2. Add explicit validation gates between steps
3. Add error handling with clear recovery instructions
4. Add "If X fails, then Y" fallback paths
5. Consider adding a script for fragile operations

#### Fix: Quality Issues

1. Replace vague instructions with specific ones
2. Add concrete examples of expected input/output
3. Add explicit "do this, not that" comparisons
4. Add quality check steps before final output
5. Consider adding a validation script

### Step 3: Iteration Workspace Protocol

Use structured workspaces to track improvements across iterations:

```
eval-workspace/
  iteration-1/          # First version
    eval-0/with_skill/  # Eval results
    eval-0/baseline/
    benchmark.json      # Aggregated metrics
    benchmark.md        # Human-readable report
    feedback.json       # User feedback
  iteration-2/          # After first improvement
    eval-0/with_skill/
    eval-0/baseline/
    benchmark.json
    benchmark.md
    feedback.json
```

**The iteration loop:**
1. Apply the fix to the skill
2. Run `/forge eval <path>` into `iteration-<N+1>/`
3. Run `/forge benchmark <path>` with `--previous iteration-<N>/`
4. Review benchmark comparison for regressions
5. Collect user feedback into `feedback.json`
6. Read feedback and iterate (back to Step 2)

**Stop iterating when:**
- User says they're happy
- All feedback is empty (everything looks good)
- Benchmark shows no meaningful progress between iterations
- Pass rate meets the defined thresholds

### Step 3b: Self-Annealing Loop

For quick fixes without full eval pipeline:

```
1. Apply the fix
2. Test with the original failing case
3. Test with 3 other cases (regression check)
4. If fix works:
   -> Update the directive/SKILL.md
   -> Document the learning in references or SKILL.md
5. If fix fails:
   -> Diagnose why
   -> Try alternative approach
   -> Repeat
```

### Step 3c: Description Optimization Loop

For triggering issues (Category A), use the automated optimization loop:

1. Generate trigger eval set: `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/generate_eval_set.py" <path>`
2. Review and refine the eval set with the user
3. Run optimization: `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/optimize_description.py" <path> --eval-set evals.json`
4. Review the train/test split scores and improvement suggestions
5. Apply suggested description changes
6. Re-run optimization to measure improvement
7. Select the description with the highest **test score** (not train — avoids overfitting)
8. Iterate up to 5 times or until test score plateaus

### Step 4: Architecture Evolution

When a skill outgrows its tier:

**Tier 1 -> Tier 2** (needs scripts):
1. Identify the fragile/deterministic operation
2. Create script in `scripts/`
3. Update SKILL.md to reference the script
4. Test script independently

**Tier 2 -> Tier 3** (needs sub-skills):
1. Identify distinct workflows that can be separated
2. Extract each into its own `skills/{parent}-{child}/SKILL.md`
3. Update main SKILL.md with routing table
4. Move shared knowledge to `references/`
5. Update install.sh

**Tier 3 -> Tier 4** (needs agents):
1. Identify workflows that can run in parallel
2. Create agent definitions in `agents/`
3. Update the audit/full-analysis sub-skill to delegate to agents
4. Test parallel execution

### Step 5: Version Management

After evolution:
1. Update `version:` / `metadata.version` in frontmatter (if present)
2. Add the version entry to `references/changelog.md`, newest first (create it if missing). Never
   add it to the SKILL.md body or to frontmatter: the body is injected on every activation, and
   `graduation_notes` is forward-looking only. A lesson that changes behavior goes in the step it
   changes, not in a log.
3. Update any affected cross-references
4. Re-run validation: `python3 "${CLAUDE_SKILL_DIR}/../../forge/scripts/validate_component.py" <path>`
5. Test full workflow end-to-end
6. **If the component was RENAMED or MOVED — update its registry row, don't append a new one** (only when the script below exists; if it does not, this setup keeps no skills registry. Check with `ls` in the shell, not with Read or Glob: through a linked skill folder those two can say a file is missing when it is there.):
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/../../../skills-library/scripts/registry_drift.py" --suggest-renames   # must exit 0
   ```

> ### ⚠️ Rename is THE registry-drift mechanism (applies where a skills registry exists)
>
> This is the step that matters most in this file and the one most likely to be skipped, because a
> rename feels like a cosmetic change.
>
> A rename leaves a registry row that names a skill which no longer exists, and nothing points at it.
> The skill was built and registered *correctly*; the row went wrong at the rename. A registration step in `forge-build` cannot catch this — by the time evolve renames
> something, build already ran.
>
> **Rename the existing row.** Do not delete-and-re-add: the row carries source path, deployment
> method, and status history that a fresh append throws away. If the component is being retired
> rather than renamed, move its row to `## Archived Skills` with a `Supersedes` value.

## Common Evolution Patterns

### Pattern: Adding Industry Detection
When a skill needs to adapt behavior by user type:
```markdown
## Industry Detection
Detect user type from context:
- **Type A**: [signals] -> [behavior]
- **Type B**: [signals] -> [behavior]
```

### Pattern: Adding Quality Gates
When output quality is inconsistent:
```markdown
## Quality Gates
Before delivering output:
- [ ] [Check 1]
- [ ] [Check 2]
- [ ] [Check 3]
```

### Pattern: Adding Scoring
When users need measurable output:
```markdown
## Scoring (0-100)
| Category | Weight |
|----------|--------|
| Category A | 30% |
| Category B | 30% |
| Category C | 20% |
| Category D | 20% |
```
