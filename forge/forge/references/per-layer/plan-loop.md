---
release: core
---
# Plan for loop compositions

## When this applies
After triage routes to LOOP (CREATE, COMPOSE or EXTEND_EXISTING). The output is a **loop spec**: one file, in the repo that will own the runner, from `forge/assets/templates/loop/loop-spec-template.md`. Forge designs the loop; the owning repo builds its runner (see "Who builds what" below).

## Inputs needed
- The triage verdict (shape, parts, owning repo)
- 2+ real items the loop will process, for the manual walk
- The system of record each stage reads
- The operator's touchpoints and how often they look at each surface

## The four canonical shapes
Real loops are pipelines of these. The spec names the shape of every stage.

These four are loop **stage** shapes (what triggers and runs one stage). They do not replace the agent-team shape: when the loop has 2+ agents or stages handing work on, also write the `Shape:` and `Runtime:` lines from `forge-plan` Step 4a, picked from `../patterns.md` § "Agent-team shapes" (a stage chain, where one loop's output starts the next, is the **pipeline** team shape). Added 2026-12-10 (after-sweep finding: loop plans used only this table).

| Shape | Flow | Reference instance to read |
|---|---|---|
| **Unattended model pass** | launchd → runner → `claude -p --model --effort` → artifact → dead-man | a nightly or end-of-day model pass with a lock, watchdog and disk-derived dead-man |
| **State-armed card** | launchd → deterministic armer → scheduler row → the attended ritual fires a canned card → attended chat | a daily armer that queues one card only when input is waiting |
| **Event-driven handoff** | human fills a panel → file drop → WatchPaths ingest (nonce) → next stage | a panel whose download is ingested and landed within seconds |
| **In-session convergence** | `/goal` + `/loop` until an oracle passes | `loop-design/in-session-loops.md` |

Operator-specific reference instances, where the install carries them, are listed in the harness's loop-design overlay.

## Step-by-step
1. **Walk the manual pass** on 2+ real items and record each step as deterministic or judgment (`loop-checklist.md` §A). Mark the misses of the last hand pass.
2. **Split stages** at every change of actor (clock, model, human) and pick each stage's shape.
3. **Pick a trigger per stage** with `loop-design/trigger-selection.md`. Answer the wake-window and never-fired questions in writing.
4. **Write the handoff contract** for every stage boundary (trigger-selection §Pipelines rules 1-8).
5. **Set oracle, budget and autonomy rung** (`loop-checklist.md` §A). First runs propose, never dispose.
6. **Choose the surfacing class per outcome** from the existing surfaces. Never invent a new surface for one loop.
7. **Walk `loop-checklist.md` §B and §C** for each runner. Every N/A carries a reason.
8. **Write the Definition of Done** as receipts (`loop-checklist.md` §D; the template's last section). `forge/scripts/loop_receipt.py` produces the launchd receipt.
9. **Re-triage each harness part** (skill, hook, rule) through its own layer's plan file.

## Who builds what
The glue (prompt file, plist, registry row, receipt gate) is `build-loop.md`. Runner code is not forge's.

| Part | Built by |
|---|---|
| Skill / hook / rule the loop uses | forge, through that layer's build path |
| Runner for a model stage | the harness's shared loop runner, where one exists; otherwise the owning repo, copying the reference implementation's mechanics, not re-deriving them |
| Runner for a deterministic stage | the owning repo |
| Plist, prompt file, state paths, registry row | the owning repo, from the spec |
| Registration and the first real fire | the owning repo's operator step, with receipts pasted into the spec |

## Pitfalls
- Designing from the abstract instead of from the manual walk. The walk finds the system-of-record and state-machine problems the design will otherwise ship.
- One trigger for a whole pipeline.
- A spec whose Definition of Done says "register later". That is a phantom control.
- Re-arming a downstream stage from inside an upstream card or chat.
- A model doing a deterministic stage's job.

## See also
- [[triage-loop]] · [[review-loop]]
- `loop-design/loop-checklist.md` · `loop-design/trigger-selection.md` · `loop-design/event-driven-handoff.md`
