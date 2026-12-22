---
release: core
type: REFERENCE
status: Active
version: 1.0
date: 2026-10-02
tags: [forge, loops, goal, loop-command, oracle, budget]
usage: "The in-session convergence shape: Claude Code's /goal and /loop. The minority loop case: most loops worth designing are unattended (launchd) or event-driven. Single source for the oracle / stop / budget material; the goal-loop-design skill is a thin front door that loads this file."
---

# In-session loops: `/goal` and `/loop`

## BLUF

- **This is the minority case.** It is a loop that lives inside one chat session: keep trying until a check passes, or re-check something on an interval while the session is open. Anything that must survive the session, run while nobody is in a chat, or advance a pipeline belongs in `trigger-selection.md` (launchd, file drop, ritual card), not here.
- **The oracle carries all the weight.** A separate evaluator checks an external, objective condition after every turn. If the condition is subjective, the loop stalls or games itself.
- **Cap both iterations and spend.** Either one alone can run away.

## When this shape fits (and when it does not)

| Fits | Does not fit → use instead |
|---|---|
| "Keep fixing until the test suite passes", in this sitting | "Every night, draft X" → launchd calendar (`trigger-selection.md`) |
| "Re-check every hour for a reply while I work in this chat" | "Tell me when a reply lands, whenever that is" → a durable poll (launchd) or a human-commitment tracker entry |
| A bounded refactor converging on a diff or a pixel threshold | Anything that must run with the session closed |

## Mechanics (Claude Code)

- **`/goal <condition>`** — two models: a worker does the work; a small evaluator reads the transcript after every turn and returns yes/no against the condition. `/goal clear` (also stop / off / reset / cancel) aborts.
- **`/loop`** — a session-scoped scheduler on the same cron primitives as scheduled tasks. Cleared on a new conversation; capped at 7 days on resume. Not the same thing as a desktop scheduled task or a cloud routine, which are not session-bound.
- **Compose them:** `/goal` sets the target; `/loop until: goal met` sets the cadence and the stop. A goal without a loop evaluates once and stops.

## 1 · Oracle (the highest-leverage step)

Prefer, in order: an **exit code** from a command you already trust (tests, build, lint, a `verify-*` script) · a **sentinel string** emitted only on true completion · a **pixel-diff / visual-parity** threshold for visual work · last resort, an **LLM-judge rubric**, and then only paired with every deterministic check available (both above threshold, not either).

- A subjective condition ("clean", "better", "works well") is not an oracle. Name the observable signal, or name the closest proxy and say it is a proxy.
- **Once a deterministic script oracle exists, drive the loop off it directly.** A natural-language evaluator layered on top is a second, weaker check, and a plausible cause of a loop that "thinks" it is done when the script says otherwise.
- **Validate the baseline before the oracle.** If the ground-truth capture is broken (lazy-loaded content not rendered; viewport not pinned identically on both sides), every downstream check is poisoned however good the diff logic is.

## 2 · Stop condition

- For `/goal`, the condition string IS the stop condition: it must be binary-checkable, never an open instruction.
- For `/loop`, `until:` is required (usually `until: goal met`). Without it the loop runs on its interval with no defined end.

## 3 · Budget and runaway guards

- `max:` iterations AND `budget:` dollars, independently.
- Loop fingerprinting: halt on a repeated identical failed action (same action, same output).
- Idempotency keys for any side-effecting tool (writes, emails, API calls) so a timeout-and-retry cannot double-execute.
- Notify before the cap (around 85% consumed), not after.
- Expect 1-3 adversarial review rounds before a first-of-its-kind loop is clear to fire; that is the normal cost, not friction.

## 4 · State across iterations (only for long or destructive runs)

- Light: compact before a long run. Medium: a todo-style file, objective restated near the end of context.
- Heavy: externalize all state to disk and give each iteration a clean context; keep failed attempts visible in that state, because erasing failure removes the evidence the model needs to avoid repeating it.
- Worktree isolation for anything parallel or destructive.

## 5 · Output of a design pass

Draft the exact `/goal ...` and/or `/loop ...` string, ready to paste. The operator fires it, not the designer. Any unresolved oracle, stop or budget question is named in the hand-off, never drafted around.
