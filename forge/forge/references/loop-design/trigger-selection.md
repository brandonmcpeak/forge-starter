---
release: core
type: REFERENCE
status: Active
version: 1.0
date: 2026-10-02
tags: [forge, loops, triggers, launchd, pipelines]
usage: "Pick the trigger for each STAGE of a loop. Loaded by per-layer/plan-loop.md and per-layer/review-loop.md."
---

# Trigger selection for a loop

## BLUF

- **Pick a trigger per stage, not per loop.** Most real loops are pipelines: a clock stage, a human stage, a model stage. Each gets its own trigger.
- **Default for an unattended stage that needs a model:** a launchd job that runs `claude -p --model <m> --effort <e>`. The model and effort live in code, where they can be reviewed. A stage with no judgment step gets a plain script and no model at all.
- **Every trigger has its own way of failing silently.** The table names it. The loop spec must answer it.

## The menu

The launchd rows are for a Mac. On Windows, or for a person who does not use a terminal, use a Claude Code scheduled task.

| Trigger | Choose it when | Its silent failure, and the answer |
|---|---|---|
| **launchd calendar** (`StartCalendarInterval`) | A clock slot. Deterministic pre/post logic (a lock, an idempotency check, a catch-up guard). | A missed slot replays when the machine wakes, and `date` returns the wake day, not the slot day → **catch-up window guard**. A laptop on battery sleeps through the slot → **check the wake window** (`pmset -g sched`); a stage that must never slip needs a catch-up rule or a dead-man. |
| **launchd interval** (`StartInterval`) | Periodic sync with no meaningful clock time. | Two runs overlap → **single-flight lock**. |
| **launchd WatchPaths** (or `QueueDirectories`) | A file landing should advance the stage, with no polling and no paste-back. | It fires on EVERY change in the directory → **a cheap, silent no-op path**. A bare filename match is spoofable → **nonce** (see `event-driven-handoff.md`). An event trigger can never fire at all and nothing notices → **pair it with a dead-man or a periodic sweep**. |
| **launchd KeepAlive service** | A long-lived local endpoint (a loopback server a panel posts to). | Any local process can call it → **per-request token + origin check**. It dies and launchd restarts it in a crash loop → a health endpoint someone reads. |
| **Claude Code scheduled task** (desktop routine) | ONLY when the value is opening the run as a session in the app's Runs pane, and none of the launchd reasons apply. Say which in the spec. | It runs only while the app is open AND signed into the account that holds it. It cannot pin effort, and an agent cannot set its model either: `create_scheduled_task` has no model parameter and the app rewrites its own `scheduled-tasks.json` (measured 2026-10-02), so an unset routine runs on the app default (Opus 5.5 high). → **put the cell in the title, have the operator set the model in the UI, and prove it with `get_session` on the first run.** A task file that was never registered looks live and never runs → **paste the registry receipt**. |
| **Ritual-carried card** (a scheduled chat card, or a decision body that the attended morning ritual fires) | The next step needs the operator in an attended chat. | A card is a card until someone clicks it; the chat never starts on its own → **never re-arm a loop from inside its own card**. Arm from outside, from state (see Pipelines). |
| **In-session `/goal` + `/loop`** | Converge on an oracle within one sitting. | Session-scoped (expires with the session). A natural-language evaluator layered on a script oracle is weaker than the script → see `in-session-loops.md`. |
| **Human-commitment tracker entry** (a dated reminder the operator owns) | A promise, a decision, or a relationship touch that only the operator resolves. | **Not a trigger for system state.** "Is the job still healthy" is a probe a script checks, never a reminder to a human. |

## Decision questions, in order

1. **Does any stage need judgment?** No → a plain script; no model anywhere. Yes → only that stage gets a model.
2. **What starts the stage?** A clock → calendar. A file → WatchPaths. A finished upstream stage → see Pipelines. The operator's attention → a ritual-carried card.
3. **Does it need to run unattended?** Yes → launchd. A scheduled task only for the Runs-pane reason above.
4. **What happens when the machine is asleep at the slot?** Name the wake window and the catch-up rule, or accept a slip in writing.
5. **What happens when it does not fire at all?** Name the dead-man and its reader (`loop-checklist.md` §C).

## Pipelines: interlocking loops

A pipeline is a sequence of loops where one stage's output, or its stage change, is the next stage's trigger. A loop that moves the ball through a process, then something else picks up what is now in the next stage.

### The handoff contract (every stage boundary)

1. **Read only the predecessor's output; write only your own.** The handoff is a state value: a file in a known place, a status field, a label. "No label, no pickup."
2. **Idempotent from state.** A stage that crashes leaves state unchanged, so the next run retries. A stage that runs twice does not double-act.
3. **Arm from state, not from the upstream stage.** The downstream stage asks, every cycle, "is input waiting, and is my next step already queued?" It does not wait to be told. An upstream stage that re-arms the downstream one dies silently the first day the upstream step is skipped.
4. **Every boundary is a place for silent death.** Either each stage carries its own heartbeat, or the downstream stage checks for STALE input and goes loud (a positive-control check: "my input is older than it should be" is a finding, not a no-op).
5. **Check the other writers.** If a stage writes into a store another process also mutates, read that process's transition rules first. A stage that writes a status the other writer reopens creates its own daily rework.

### Extra rules when a stage is a human

Humans answer late, out of order, or never. Three more rules apply at a human stage boundary:

6. **A human stage expires.** State its window. When a downstream stage proceeds without the answer (for example, the next morning bridges the missed evening from evidence), it marks the pending input as superseded: invalidate its nonce or registry entry. A late answer then routes to an explicit reconciliation step. It is never applied over the newer state.
7. **"Unanswered" is a recorded state, written by code.** The runner stamps a field such as `operator-answered: false`, and only the consume path may flip it to true. A missing file alone cannot tell "not yet" from "abandoned", and a prompt-written flag drifts.
8. **Declared cycles are allowed.** A human stage may ask the upstream stage to re-run on the gap since its first pass (a "bridge the gap" button). The re-run upserts the SAME artifact as a second pass. It never creates a second artifact.

### Choosing triggers inside a pipeline

| Stage kind | Trigger | Example shape |
|---|---|---|
| Deterministic (gather, arm, ingest) | launchd calendar or WatchPaths | an armer at 02:10 that queues a card only when input is waiting |
| Model (draft, triage, plan) | launchd + `claude -p` through the shared runner | a 16:30 pass that writes an artifact and a panel |
| Human (decide, fill, approve) | a panel whose download drops a file, or a ritual-carried card | the operator fills a panel; the download is the stage boundary |

A human stage ends in a **file drop**, not a paste-back, wherever the human is working in a browser panel. That is what removes the relay.

### Example, three stages with a human in the middle

```
set time launchd → model pass writes the day's record + a panel          (stage 1, model)
operator fills the panel → Download drops SUBMIT-<date>.txt            (stage 2, human)
WatchPaths ingest verifies the nonce, lands the file, writes a receipt (stage 3, deterministic)
next morning's prep reads the landed file; if absent, it bridges from evidence and says so
```

Stage 3 re-derives from disk. The morning prep treats a missing stage-2 file as a known state ("not answered"), never as an error and never as silence.

## Anti-patterns

| Anti-pattern | Why it fails | Instead |
|---|---|---|
| "Runs even if the app is closed" as the only reason for launchd | True but moot for an operator who never closes the app | Name the real reason: deterministic pre/post logic, account binding, or effort pinning |
| A scheduled task that audits something which also needs the app open | It shares the dependency it checks; on the day that matters neither runs | launchd |
| One trigger for the whole pipeline | The human stage and the clock stage do not share a cadence | A trigger per stage |
| A WatchPaths job with no dead-man | Event triggers fail silently | Heartbeat + an independent reader |
