---
release: core
type: rule
status: active
version: 1.0
tags:
  - git
  - commits
  - workflow
  - safety
audience: claude-code-agent
trigger_summary: "Lifecycle stage is the PRIMARY gate: pre_live → full auto (commit/push/PR/merge, no ceremony) regardless of deploy mechanism; live → ceremony at the declared release boundary. Stakes come from AUDIENCE, not mechanism: a pre-live app that deploys-on-merge is a deploy nobody sees. Declared per-app/per-site in AGENTS.md `lifecycle:` block. The go-live flip is the one guarded moment. Hard-rule floor (never bypass hooks / destructive / secrets / broad git add) applies at EVERY stage."
---

# Git Commit Policy

## BLUF

**Lifecycle stage is the primary gate.** Stakes come from whether something is *live to an audience*,
not from the deploy mechanism. A pre-live app that deploys-on-merge fires a deploy nobody sees - the
mechanism runs, but there is no audience, so it is not consequential.

- **`stage: pre_live`** → full auto: commit, push, PR, **and merge**, no ceremony. This is the default
  for anything not yet released (the vast majority of in-flight app/site work).
- **`stage: live`** → ceremony returns, applied only at the declared **release boundary** (commit /
  merge-to-main / none). Everything *before* that boundary - feature branches, integration merges -
  stays auto even when live.

Declared per-app / per-site in `AGENTS.md` (see schema below). The **pre_live → live flip is the one
guarded moment** (it silently makes every auto-merge consequential). The **hard-rule floor** (never
bypass hooks, never destructive without ask, never commit secrets, always stage by path) applies at
**every** stage - stage governs *ceremony*, never the absolute safety floor.

**This rule is the direct fix for "the agent auto-committed something I did not want committed."** It
replaces reflexive commit/push behavior with a declared, per-project gate: pre-live work flows
automatically; live work earns ceremony at exactly one declared boundary.

**Commit is decoupled from push.** Commit is cheap, local, reversible, and automatic at boundaries;
push is the deliberate act on repos with a shared remote (it is what others see and what triggers
remote CI/deploy). The common base default - *"commit or push only when the user asks"* - conflates
the two; this rule overrides it. For local-only repos with NO remote, push is moot, so the behavior is
pure auto-commit: leaving coherent work uncommitted is the only real failure mode, because uncommitted
work is unbacked-up and one `rm` from gone. For repos WITH a remote, still auto-commit at boundaries;
the *stage* gate above decides whether push/PR/merge are auto too.

## The primary gate: lifecycle stage

The thing that creates stakes is **audience**, not the deploy wiring. The gate is a declared lifecycle
stage, settable **per app / per site** (the repo root sets a default; a monorepo is mixed - one site
can be live while another is pre-live):

```yaml
# AGENTS.md - repo-root default, OR per-app / per-site override
lifecycle:
  stage: pre_live          # pre_live | live | unset   ← PRIMARY gate
  deploy_boundary: none    # commit | merge_to_main | none  (only consulted when stage: live / unset)
  commit_caution: false    # optional: pre_live but the mechanism still has a cost
```

### Behavior table

| stage | what's auto | ceremony |
|-------|-------------|----------|
| **pre_live** | commit, push, PR, **merge** - all of it | none (the common case) |
| pre_live + `commit_caution: true` | commit/merge auto; pause *only* before the costly trigger | minimal, named |
| live + `deploy_boundary: commit` | commit auto-local; explicit before the deploying push | at push |
| live + `deploy_boundary: merge_to_main` | feature + integration merges auto; explicit at merge-to-main | at merge-to-main |
| live + `deploy_boundary: none` | full auto | none |
| **unset** (TBD / undecided) | **same gate as `live` + `deploy_boundary: commit`** - conservative | gated, AND flagged as a pending decision |

`commit_caution` is the variant for "pre-live, but the mechanism has a cost even without an audience":
build-minute spam, a deploy side-effect, a preview URL already shared with a reviewer. It is a
*modifier on pre_live*, not a third stage. Rare; default `false`.

A beta / TestFlight channel is handled as `live` (it has a tolerant audience), not a separate stage.

### `unset` - the explicit "not yet decided" sentinel

`stage: unset` (the "TBD / needs-a-call" value) is for a repo or site whose liveness you genuinely
have not determined yet and want to work through one-by-one. It is NOT a confident state - it is a
*visible placeholder*:

- **Behaves like `live` + `deploy_boundary: commit`** for every gating decision - fully conservative,
  never auto-commit/push/merge something that might be live. Safety-equivalent to `live`.
- **But it is distinct from a confident `live`**: surface it as *"liveness unset - pending a call"*
  whenever you act in its scope, and treat it as a worklist item, not a settled gate.
- **It is the honest form of "absent → treat as live"**: rather than a silent conservative default,
  the undecided-ness is *named* so it shows up as the set of sites still awaiting a decision.

**Scoping (do NOT over-gate a whole tree):** `unset` only applies where a tree *declares* it (a repo
root may set `stage: unset` to cascade to its untagged children). The **global absence default stays
permissive**: a repo with no `lifecycle:` block anywhere up its tree → the gate does NOT apply →
commit normally. `unset` is opt-in conservatism for trees known to contain live deploy-on-commit
children, not a default flip.

### The go-live transition (the one guarded moment)

Flipping `stage: pre_live → live` is where 1-in-100 silently becomes 100-in-100: every auto-merge you
had been doing freely now lands in front of a real audience. So:

- Flipping the flag to `live` is a **deliberate, logged human edit** to AGENTS.md (not something an
  agent infers or sets autonomously).
- On the FIRST commit/session after a repo/app reads `stage: live`, **surface it once**: *"X is now
  live - release ceremony is active at the `<deploy_boundary>` boundary as of this stage."* Then
  proceed under the live posture.
- If you hit an **undeclared** consequential boundary (about to merge into a branch that may be
  deployed, in a repo with no `lifecycle:` block), do NOT auto-write the policy from a guess. **Ask
  once**, then record the answer into that AGENTS.md so it never asks again. Ask-once-then-record
  beats both silent-conservatism (a velocity tax) and auto-write-from-inference (the riskier failure:
  a wrong policy stamped and then trusted).

### Default for new repos / apps

New things are pre-live by definition - scaffold them `stage: pre_live`. Ceremony is therefore opt-in
at go-live: you add friction when you finally have an audience to protect, never before.

## When this rule applies

Load this rule when ANY of the following is true:

- About to call `git commit` (or any tool that invokes it).
- Reviewing whether to commit work that has just completed.
- Encountering a stop-point in multi-step work where logical-boundary committing applies.
- Working in a subtree whose `AGENTS.md` declares a `lifecycle:` block for the first time this session.
- About to push, open a PR, or **merge** in a repo with a shared remote.
- Asked by the user about commit cadence or git workflow.

## Default behavior: commit at logical boundaries

Commit without explicit ask at logical task / checkpoint boundaries. Examples of "logical boundary":

- Finished writing a design spec.
- Completed a milestone phase.
- Landed a working implementation that passes its own verification.
- Archived a deprecated file.
- Closed a checkpoint in a multi-step task.

Ongoing saves are preferable to leaving hours of work uncommitted.

## Live-stage ceremony

When `stage: live`, ceremony returns at the declared `deploy_boundary` - because now a real audience is
on the other end of the mechanism. Two earning conditions that put a repo/app at `stage: live` with a
real boundary:

1. **Deploy / build / publish / notify reaches an audience** - the commit or merge ships something
   users see (a production deploy, a package publish, a webhook/notification). Boundary = `commit` if
   the deploy fires on commit, `merge_to_main` if it fires on merge to the production branch.
2. **Genuinely shared / commercial-product codebase** - multiple collaborators or a commercial product
   where every change lands on others.

At a live boundary, do NOT auto-cross it; wait for the user to explicitly ask (or surface + confirm).
*Before* the boundary - feature branches, integration merges, local commits - stays auto.

**If you discover an undeclared deploy-on-commit / live subtree mid-task**, surface it before crossing
the boundary (ask-once-then-record):

> "this looks like a live deploy-on-commit repo per its CI config, but it has no `lifecycle:` block:
> confirm the stage and I'll record it in AGENTS.md?"

## Hard rules

Carried forward from the base harness; non-negotiable. **The lifecycle stage governs ceremony only;
it never lowers this floor.** `stage: pre_live` means "full auto through the lifecycle," NOT "no
guardrails": every rule below applies identically at pre_live and live.

1. **Never bypass hooks.** No `--no-verify`. If a hook fails, investigate and fix the underlying issue.
2. **Never destructive without explicit ask.** No `git reset --hard`, no `git push --force`, no
   `git checkout --` / `git restore .` that wipes working changes, no `git branch -D`, no
   `git clean -f`.
3. **Never commit secrets.** No `.env`, no `credentials.json`, no `*.key`, no API tokens in any file.
4. **Stage specific files by path.** Avoid `git add -A` and `git add .` to prevent accidental
   secret-staging or unintended file inclusion.
5. **Match the repo's existing commit-message pattern.** Check `git log` first; mimic the existing
   style (one-line vs multi-line, prefix conventions, footer format).
6. **Never `--amend` after a hook-failed commit.** If a pre-commit hook fails, the commit did NOT
   happen, so `--amend` would modify the PREVIOUS commit (the wrong target). Instead, fix the issue,
   re-stage, create a NEW commit.

## When the user has approved a sensitive action once, that approval is scope-bounded

A one-time approval (e.g., `git push --force` on a specific branch) does NOT mean blanket approval.
Each sensitive action in a new context requires its own confirmation. Match the scope of the action to
what was actually requested.

## See also

- `checkpoint-discipline.md` - evidence-first verification (separate concern: checkpoint discipline
  governs WHAT to evidence, this rule governs WHEN to commit).
- `asking-questions-and-decisions.md` - destructive-action gates use the 4-behaviors decision tree for
  confirmation discipline.
