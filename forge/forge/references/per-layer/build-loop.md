---
release: core
---
# Build for loop compositions: the glue, not the runner

## When this applies
After `plan-loop.md` has produced a loop spec. Forge builds the **glue** that turns a spec into a running, registered loop. It does **not** generate runner code: a model stage runs on the harness's shared loop runner where one exists, and a deterministic stage's runner is project code in the owning repo, written against `loop-design/loop-checklist.md` §B. (Decided 2026-10-02: glue only. A runner skeleton here would be a second runner beside the shared one.)

## Inputs needed
- The loop spec (all of §1-§7 filled)
- The owning repo's path and its own `AGENTS.md` rules (for example a mandatory dry run, or loading a job being an operator step)
- The runner path, which must already exist (written by the owning repo) or be the shared runner

## Step-by-step
1. **Harness parts first.** Any skill, hook or rule the loop uses goes through its own layer's build (`build-skill.md`, `build-hook.md`, `build-rule.md`).
2. **Prompt file in git** for every model stage, at the path the spec names. The prompt is the design; an unversioned prompt is one deletion from gone.
3. **Plist from the template.** Copy `forge/assets/templates/loop/launchd-agent-template.plist`, fill every `{{MARKER}}`, keep exactly ONE trigger block, and `plutil -lint` it. Place it in the owning repo (versioned) and note the install path.
4. **Registry row**, where the harness keeps a loop registry: id, cwd, model, effort, pre-check, heartbeat path.
4b. **Cell receipt for every model stage.** The model and effort come from the spec's cell (picked from the harness's model and effort rule, where it has one), never the default. Launchd: they are in the `claude -p` line. Desktop routine: the model is a UI setting only the operator can make, so name it in the routine title and in the close-out; after the first fire, `get_session` on that run must show the intended model. Paste it with the other receipts.
5. **Bare-environment dry run** of the runner (`env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin <runner> --dry-run`) with the repo-state containment check clean.
6. **Hand off the load to the operator** if the owning repo treats loading as an operator step. Give the exact command.
7. **Close-out gate:** after the load and a first real fire, `python3 forge/scripts/loop_receipt.py --label <label> [--heartbeat <path>] --json` must return `"verdict": "ok"`. Paste the output into spec §8 along with the other receipts. A non-ok verdict means the loop is not built, whatever else is true.

## Pitfalls
- Declaring the loop built on a dry run alone. The first real fire under launchd is where PATH and login failures appear.
- Leaving a filled plist only in `~/Library/LaunchAgents/` with no versioned copy.
- Writing a bespoke runner for a model stage when a shared runner exists.
- Closing out with "register later". That is the phantom-control failure the receipt gate exists to stop.

## See also
- [[plan-loop]] · [[review-loop]] · `forge/scripts/loop_receipt.py`
