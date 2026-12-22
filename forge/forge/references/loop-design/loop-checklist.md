---
release: core
type: REFERENCE
status: Active
version: 1.0
date: 2026-10-02
tags: [forge, loops, checklist, dead-man, launchd, registration]
usage: "The loop-design checklist. plan-loop.md walks it to write a loop spec; review-loop.md audits a live loop against it. Every line prevents a real way for a loop to fail, so 'N/A' needs a reason."
---

# Loop-design checklist

Five sections. **A** is decided before any code exists. **B** is the runner. **C** is how the loop proves it ran. **D** is what "built" means. **E** is one standing exemption. A line marked N/A carries a one-line reason.

## A · Shape, before code

- [ ] **Walk the manual pass first.** Run the work by hand on 2+ real items, as the loop would, and mark every step deterministic or judgment. Mark what the last hand pass skipped or got wrong. The manual pass the loop replaces is its first spec input.
- [ ] **Deterministic pre-pass, model pass only where judgment is needed.** Gathering, counting, filtering and arming are code. Classification, drafting and tuning may be a model. A model doing a script's job costs tokens and trades a check for a guess.
- [ ] **Name the system of record and re-derive from it.** An owner's diagnosis, a brief's numbers, or a status in a tracker are claims, not ground truth. The loop reads the source (the lead sink, the queue API), never a summary of it.
- [ ] **Check every other writer of the store the loop writes to.** Read their transition rules. A loop that writes a state another writer reopens creates its own daily rework.
- [ ] **An oracle the model does not grade.** Done or healthy is decided by an exit code, a count, a sentinel, a diff, or a file check. A model never grades its own output. Where only a judge is possible, pair it with every deterministic check available.
- [ ] **A budget.** Watchdog seconds (measured against real run times, with headroom stated), max passes, a no-progress cutoff (same action, same output → stop), and for a model stage a pinned model and effort, picked from the harness's model and effort rule where it has one (never the app default) and proven by the first run's session metadata.
- [ ] **An idle run starts no model.** If the loop's first step is "anything to do?", that check is a deterministic precheck before the model call (exit 1 = skip, logged), not the model's step 1. An empty model run still pays the whole session start. Erroring checks exit 0, so the prompt's own error handling runs. Check that a skip day does not starve the owner's heartbeat.
- [ ] **Slot picked by when the output is needed, not by a rumoured cost window.** Re-check the provider's current official limits page before scheduling around "peak hours"; do not inherit a window from a forum post or a UI warning.
- [ ] **An autonomy rung, set by reversibility.** What the loop decides alone (reversible, mechanical), what it proposes (everything else), what it never touches. First runs PROPOSE and never dispose. Widen only on evidence (observe → propose-and-approve → hands-off, each rung earned).
- [ ] **A surfacing class per outcome.** Pick from: silence (the success case), a decision body (a fork only the operator can settle), a fix body (the runner is broken), an alert (urgent, same-day), a card (the next step needs an attended chat), a panel (structured operator input). Zero output is a valid output. Never invent a new surface for one loop.
- [ ] **Anything meant for the operator arrives where they already look, never as a card the loop creates itself.** A card created by an unattended run (routine or `claude -p`) lands in that run's own session, which nobody opens. Use the harness's own path for work, reminders and decisions; where `forge/references/loop-design/estate-overlay.md` exists, it names them (the scheduler script, the decision-body folder, the ritual step that fires them). No such path: write a dated file in the operator's folder and send a notification. Schedule it BEFORE the operator's next check-in, or it waits a day.
- [ ] **A trigger per stage** (`trigger-selection.md`), with the wake window and the never-fired case answered.

## B · Runner mechanics

- [ ] **Explicit PATH and a pinned interpreter.** launchd's PATH is minimal and can resolve `python3` to an older version than your shell does. Verify with a bare environment (`env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin <script>`) or a real `launchctl kickstart`, never only from your own shell. 🔴 Not `env -i` on a path that calls `gws`: it deletes its own credential when the keychain is unreachable; use the real launchd run.
- [ ] **Refuse unknown arguments.** A runner that ignores an unknown flag runs for real when someone types `--help`.
- [ ] **Single-flight lock, pid inside the lock.** A plain `mkdir` lock races itself: B finds A's lock before A wrote its pid, calls it stale, and both run. Write the pid inside the lock directory; treat a lock with no pid as young; reclaim only when the pid is dead AND the lock is older than the longest possible run.
- [ ] **Catch-up window guard.** If the run time is far outside the slot's window, it is a replay of a missed slot: skip loudly rather than write a record dated for the wrong day.
- [ ] **Idempotent, and never clobber human work.** Upsert. If an artifact the operator may already have touched exists, switch to an update path, never overwrite.
- [ ] **Readiness before a model call:** network up and the CLI login confirmed, with a bounded wait and backoff. A slot replayed at wake fires before Wi-Fi reconnects; a readiness timeout is logged as "not ready", which the dead-man must not report as a broken runner.
- [ ] **Watchdog** that kills a hung model run, plus `caffeinate -i` so the machine does not idle-sleep mid-run.
- [ ] **Release the lock before handing off to a long child run.** A runner that holds its lock across a long fallback or follow-on run starves the next stage, which waits on the same lock and loses its window. The child takes its own lock.
- [ ] **Concurrency cap and skip-stale on wake.** After a long sleep, several missed slots must not fire at once. Drop a slot older than its staleness window and log it as skipped.
- [ ] **Dry-run mode with structural containment.** A dry run writes to a scratch directory, AND the runner snapshots `git status` before and after and reports any new write inside the repo. A prompt that says "dry run" is a request, not a sandbox.
- [ ] **Paths the model writes are variables, passed verbatim.** If the prompt names one path and the skill file names another, the model follows the skill file.
- [ ] **Kill-switch env var** that makes the runner a no-op.
- [ ] **One log path**, dated, plus stdout/stderr paths in the plist.

## C · Verification: the dead-man

- [ ] **Re-derive success from disk.** Never trust the run's own report.
- [ ] **Existence is not authorship.** Every artifact must be newer than the moment this run started. Two overlapping runs can each write half the artifacts, and the check then goes green over a file its own run never produced.
- [ ] **Positive control on every zero-result check.** A check that finds nothing must be able to tell "nothing to find" from "the query is wrong". Anchor greps on real values, not on boilerplate: a bare `data-row` match also matches the template's own JavaScript and passes on zero rows.
- [ ] **Instrument fields are stamped by code, never by the model.** A field that a measurement depends on, written as a prompt bullet, is skipped more often than not.
- [ ] **The heartbeat exercises the whole dependency path, every run.** A job that skips its upstream read on quiet days reports healthy over a broken credential for a day.
- [ ] **An independent reader** checks the heartbeat, and the reader does not share the dependency it checks (a watcher that also needs the app open is not a watcher for the app).
- [ ] **An under-evaluated run is PARTIAL, never PASS.** Timeout, missing input, or a skipped check → partial, said plainly.
- [ ] **Failure surfaces on a surface the operator is actually looking at, the same day**, and a separate fix body repairs the runner. A dead loop is an alert, not a decision.

## D · Registration and surfacing are part of the build

A loop is not built until every receipt below is pasted into the close-out. A note saying "register this later" is the failure, not a mitigation of it.

- [ ] **Registered, with a receipt.** launchd: the `launchctl list | grep <label>` row. Scheduled task: the `list_scheduled_tasks` row with `enabled: true` and a future `nextRunAt`. A file that exists is not a loop that runs.
- [ ] **The first REAL fire observed**, not only the dry run: a `launchctl kickstart`, or the first scheduled run's log line.
- [ ] **The failure path forced once** and seen to surface where the operator looks.
- [ ] **The prompt versioned in git.** The loop prompt IS the design; an unversioned prompt is one deletion from gone.
- [ ] **A row in the loop registry**, where the harness keeps one.
- [ ] **Any human fire step is a numbered ritual step with a script behind it.** A step that is only described in prose tends never to run.
- [ ] **A template that claims parity with a reference is diffed against the reference's CURRENT mechanism.** A copy of an older mechanism ships a Submit button that calls a server nothing runs.

## E · Standing exemption: canned card bodies

A card body rendered by a script from a versioned template may skip the per-fire work-order pipeline when (1) its commands were verified by hand once, (2) the script fills only fixed slots with no free-form model text, and (3) it is re-verified whenever the template changes.
