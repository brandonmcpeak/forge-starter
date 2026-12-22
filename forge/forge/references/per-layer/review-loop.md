---
release: core
---
# Review for loop compositions

## When this applies
Auditing a LIVE loop: before improving it (triage → IMPROVE), after an incident, before copying it as a model for a new loop, or as the `evolve` path for a loop. The review reads the loop's real files and its real run evidence. It never runs, loads, unloads or kickstarts anything.

## Inputs needed
- The loop's label or task id, its plist, its runner, its prompt file, and its state/heartbeat paths
- Its spec, if one exists (often none, for loops built before forge had a loop path)
- Its last several log lines

## Step-by-step
1. **Get the receipt first:** `python3 forge/scripts/loop_receipt.py --label <label> [--heartbeat <path> --max-age-hours <n>] --json`. It reports loaded/not, last exit status, whether the program path exists, log freshness and heartbeat age. A loop that is not loaded or whose last exit is non-zero is the first finding.
2. **Walk `loop-design/loop-checklist.md` §A-§D** against the runner and plist. For each line: ✅ present (cite `file:line`), ❌ missing, or N/A with a reason.
3. **Walk the trigger's own failure mode** from `loop-design/trigger-selection.md` (catch-up, wake window, never-fired, spoofed file, account binding).
4. **For a pipeline, walk every stage boundary** against trigger-selection §Pipelines rules 1-8.
5. **Check the dead-man's reader.** Find the independent process that reads the heartbeat and confirm it does not share the dependency it checks.
6. **Write findings** in the shape below, ranked by silent-failure risk first.

```
| # | Checklist line | Status | Evidence (file:line or receipt) | Failure scenario if missing | Fix size |
```

A ❌ finding must name a concrete failure scenario (a specific state → the wrong outcome). A finding without one is not reported.

## Pitfalls
- Trusting the runner's own log message ("✅ done") as evidence. Re-derive from disk, as the dead-man should.
- Reporting "no dead-man" without checking whether a separate watcher reads its heartbeat.
- Reviewing the prompt and skipping the plist. Most silent failures are in the trigger, PATH and registration, not the prompt.
- Fixing during the review. The review reports; the fix is a separate, scoped change.

## See also
- [[triage-loop]] · [[plan-loop]]
- `loop-design/loop-checklist.md` · `forge/scripts/loop_receipt.py`
