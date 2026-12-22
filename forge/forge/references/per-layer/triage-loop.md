---
release: core
---
# Triage for loop compositions

## When this applies
The intent is something that runs, repeats, or advances a stage WITHOUT the operator prompting each step: on a clock, when a file appears, when another stage finishes, or as an explicit `/goal` / `/loop` iteration. LOOP is a **composite** bucket: it frames the six layer buckets rather than competing with them. A loop *contains* skills, hooks, rules and project code.

## Inputs needed
- What advances without a prompt, and what starts it (a clock, a file, an upstream stage, an oracle iteration)
- Where the operator touches it, if anywhere (decides, fills, approves, or only hears when it breaks)
- What the loop writes, and who else writes there
- Whether any step needs judgment (a model) or all of it is deterministic

## Step-by-step
1. **Ask the loop question first.** Does it run, repeat or advance without the operator prompting each step? If no, skip this file and run the six-bucket tree.
2. **Apply the disambiguation:**
   - "Iterating until a check passes" means an explicit `/goal` or `/loop`. A skill, sub-agent or wrapper that retries internally inside one invocation is not a loop.
   - If the operator would arrive to an artifact something prepared before they got there (a morning panel, a drafted reply), the preparing step is a loop stage, even when the request is phrased around the artifact.
   - A hook fires on the agent's own tool events inside a session someone started. Not a loop.
   - "Remind me on a date" is a human-commitment tracker entry. Not a loop.
3. **Check for an existing loop** before creating one: `launchctl list | grep <prefix>`, `list_scheduled_tasks`, and the loop registry, where the harness keeps one (its loop-design overlay, `forge/references/loop-design/estate-overlay.md`, names the file and the command that lists every loop). On Windows there is no `launchctl`: use `list_scheduled_tasks`. A live loop that is close → IMPROVE via `review-loop.md`.
4. **Pick the action** (matrix below).
5. **Name the parts** and re-triage each one into its layer bucket: a skill the loop's prompt invokes → SKILL; a guard → HOOK; a convention its prompt cites → RULE; the runner, plist, prompt file and state files → project code in the repo that owns the work.
6. **Emit the verdict** and route to `plan-loop.md`.

| Action | Meaning for a loop |
|---|---|
| USE_EXISTING | A live loop covers it. Surface its label or task id and stop. |
| IMPROVE | A live loop is close. Run `review-loop.md`, then fix the findings. |
| CREATE | No loop covers it. `plan-loop.md` writes a loop spec. |
| COMPOSE | Existing loops chain into a pipeline. Design the handoffs (`loop-design/trigger-selection.md` §Pipelines). |
| EXTEND_EXISTING | Add a stage to an existing pipeline. |
| CLARIFY | The trigger or the human touchpoint is unclear. Ask which. |

Verdict shape:
```
Bucket: LOOP (composite)
Action: <action>
Shape: <unattended model pass | state-armed card | event-driven handoff | in-session convergence | pipeline of these>
Parts: <part → layer bucket or "project code (<owning repo>)">, one per line
Scaffold: LOOP_SPEC_<name>_<YYYY-MM-DD>.md in the owning repo, from forge/assets/templates/loop/loop-spec-template.md
Next sub-skill: forge-plan (loop) → per-layer/plan-loop.md
```

## Pitfalls
- Classifying a single skill with internal retries as a loop. It has no trigger and no unattended life.
- Missing the prep job behind a human-facing request ("I want a panel to review my day" needs something that builds the panel before the operator arrives).
- Treating LOOP as a seventh sibling that excludes the others. The parts still get their own buckets.
- Creating a new loop next to a live one that already does most of it.

## See also
- [[plan-loop]] · [[review-loop]]
- `loop-design/trigger-selection.md` · `loop-design/loop-checklist.md` · `loop-design/event-driven-handoff.md` · `loop-design/in-session-loops.md`
- [[bucket-decision-tree]]
