---
release: core
---
# Merging Forge onto a setup that is already there

For someone who already runs a real Claude setup of their own (their own instructions, rules and skills) and wants
Forge's pieces merged into it. A new person never needs this: `../SKILL.md`, "Day one", is their path, and it leaves
whatever they already have alone.

Set up Forge ON TOP OF the harness you already have. This skill does not assume a blank
slate. It assumes you run a real `~/.claude` with your own `AGENTS.md`, a one-line `CLAUDE.md` import
shim, rules, and skills, and its whole
job is to **enhance that, never overwrite it.**

## The organizing principle (read first; it governs every step)

**Enhance the adopter's existing harness; never overwrite it.** The flow is fixed and non-negotiable:

> **safety copy → audit → recommend → consent → enhance.**

1. **Safety copy.** Before ANY change, make sure it can be undone. If the adopter already keeps `~/.claude` in Git,
   that means a clean, committed tree. If they do not, it means a dated copy of every file you are about to change.
2. **Audit + respect what is there.** Read their `AGENTS.md`, verify the `CLAUDE.md` shim, and inspect
   rules / skills / hooks. Summarize what
   they already run. Never overwrite their files.
3. **Recommend.** Surface strong, opinionated recommendations on which Forge pieces to adopt:
   default-on for the safe universals, surfaced-for-review for anything that touches their existing
   setup or their preferences.
4. **Consent.** Apply nothing until they say so. Present the adopt-decisions through the visual
   decision surface (see `../../visual-decision-surface/`).
5. **Enhance.** Apply only the adopted pieces, additively, and report exactly what changed.

A guided process that checks what you have and makes strong recommendations before touching anything is
the right way to drop a high-powered system onto an existing one. This is not hand-holding, and it is
not a one-size bootstrap that ignores your setup.

## State management (survives compaction)

This skill collects a lot across several phases. To survive a context compaction or a restart, write
state to disk after every phase.

- Create a `.forge-intake/` directory at the adopter's `~/.claude/` root at the start.
- After each phase, append findings to `.forge-intake/state.md`.
- If the session compacts or restarts, read `.forge-intake/state.md` to restore context and resume
  from the last completed phase.
- At the end, leave `.forge-intake/` in place (it is the adopt-record) unless the adopter asks to
  remove it.

`.forge-intake/state.md` skeleton (write it at Phase 0 start):

```markdown
# Forge Intake - State

## Phase 0: Pre-flight
(filled below)

## Phase 1: Safety copy
## Phase 2: Audit
## Phase 3: Recommend
## Phase 4: Consent + Enhance
## Adopt-record (what changed)
```

## Phase 0 - Pre-flight (detect tools BEFORE gating capability-dependent steps)

Check what is available before any phase that depends on it. Run these silently (no permission ask).
Write each result to `.forge-intake/state.md` under `## Phase 0`.

1. **git** - is `~/.claude/.git` there? If it is, note `safety: git`. If not, note `safety: copy`. Do not run `git`
   to find out: on a Mac without developer tools that opens an install window. Never ask them to install Git.
2. **Visual decision surface** - is `show_widget` available in this host? If the tool is present, note
   `visual-mcp: available` (you will render adopt-decisions as a panel). If not, note
   `visual-mcp: absent` (you will degrade to an HTML-panel file). See `../../visual-decision-surface/SKILL.md`
   "graceful degradation" for the pick logic.
3. **AskUserQuestion** - present in this host? Note `askuserquestion: available | absent`. If absent,
   fall back to a numbered prose ask for consent.
4. **Their `~/.claude` exists** - `test -d ~/.claude && echo present || echo absent`. If absent, this is
   a new person: stop here and use "Day one" in `../SKILL.md`.

Tell the adopter what is connected and what is not, in one short line. Nothing here is required to
continue.

## Phase 1 - Safety copy (before touching anything)

The point of this phase: every change made later must be one step away from undone.

**`safety: git`**

1. Check for uncommitted changes (`git -C ~/.claude status --porcelain`). If there are any, say so and recommend
   committing them first. Commit someone else's pending work only on their yes.
2. Record the starting commit SHA in `.forge-intake/state.md`. This is the rollback point.

**`safety: copy`**

1. Before each file is changed, copy it to `~/.claude/.forge-intake/before/`, keeping its path and name. A new file
   needs no copy: undoing it means removing it.
2. Write each one in `.forge-intake/state.md`, so undo is a list to walk backward.

Offer Git only to someone who already uses it elsewhere, and only once.

## Phase 2 - Audit (read + respect what they already run)

Read their existing harness and summarize it. Do NOT edit anything in this phase.

1. **Global hierarchy** - read `~/.claude/AGENTS.md` if it exists. Summarize: do they have an identity
   block, communication rules, a skill-awareness section, a precedence ladder, and canonical paths?
   Then inspect `~/.claude/CLAUDE.md`: it passes only when its complete body is `@AGENTS.md`. Note
   missing instruction sections and any shim drift so recommendations do not duplicate content.
2. **Rules** - list `~/.claude/rules-conditional/*.md` and `~/.claude/rules/*.md` (files there that carry `generated_from:` are copies of rules-conditional rules made by `rules_sync.py`, not separate rules). Note which topics
   they already cover (so the wizard recommends only the Forge rules they LACK or that would upgrade
   what they have).
3. **Skills** - list `~/.claude/skills/*/SKILL.md`. Note names + one-line purposes.
4. **Hooks** - list `~/.claude/hooks/*.js` and check `~/.claude/settings.json` for wired hooks.
5. Write the audit summary to `.forge-intake/state.md` under `## Phase 2`. Tell the adopter, in a short
   scannable block, what you found: "You already run: [N rules covering X, Y], [M skills], [hooks]."

The audit is what makes this integrative. A piece the adopter already has a good version of is NOT
recommended for overwrite. A piece they lack, or have a weaker version of, IS recommended.

## Phase 3 - Recommend (strong, opinionated, calibrated to the audit)

Build the adopt-list. For each candidate Forge piece, decide a recommendation tier from the audit:

- **default-on (safe universal)** - pieces that help any setup and do not touch their preferences or
  overwrite their files. These are recommended ON by default; the adopter unchecks to skip. Examples:
  the eight rules they LACK (`../../../rules-conditional/`), the `handoff` skill + lite-convention (`../../handoff/`),
  the visual decision surface bundle (`../../visual-decision-surface/`), the problem log with its fix step
  (`../../forge-aiops/` and `../../fix-this/`), and working notes (`../../../memory/`) for a project folder that has none.
- **surfaced-for-review** - pieces that interact with their existing setup, their git posture, or their
  voice/preferences. These are recommended OFF by default and surfaced for an explicit yes. Examples:
  the starter `AGENTS.md` template when they already have substantial global instructions (offer to
  MERGE sections they lack, never replace), plus the one-line Claude shim; the local-governance templates (`../../../templates/AGENTS.md.template`
  + `../../../templates/wiring-local-governance.md`) for monorepo adopters; the knowledge-map template.

For each piece, state the recommendation tier and a one-line "why" calibrated to THEIR audit:
- "You lack a git-commit policy and your setup auto-commits aggressively - `git-commit-policy` solves
  that. **Recommend ON.**"
- "You already run a strong asking-and-deciding rule - skipping the Forge one to avoid duplication.
  **Recommend OFF.**"

Write the recommendation set to `.forge-intake/state.md` under `## Phase 3`.

## Phase 4 - Consent + Enhance (apply ONLY what they approve)

1. **Present the adopt-decisions through the visual decision surface.** Load `../../visual-decision-surface/SKILL.md`
   and pick the rung + medium per its graceful-degradation logic:
   - If `visual-mcp: available` (Phase 0): render the adopt-list as a `show_widget` panel - one
     toggle per piece, defaults pre-set to the recommendation tier, a free-text "anything else"
     channel, a compile-to-chat button.
   - If `visual-mcp: absent`: write a standalone HTML adopt-panel file to `~/.claude/.forge-intake/`
     and tell the adopter to open it, pick, and paste the compiled block back.
   - If even HTML is not wanted: degrade to `AskUserQuestion` (one multi-select question per cluster)
     or a numbered prose adopt-list. Never block on the visual surface.
2. **Read their picks.** Honor every skip. The adopter is the decision authority - never adopt a piece
   they unchecked.
3. **Enhance (apply additively):** for each adopted piece:
   - **Rules** - if the Forge starter is installed, all eight already load by themselves as skills when their moment
     comes: nothing to copy. Otherwise copy `../../../rules-conditional/<name>.md` to `~/.claude/rules-conditional/<name>.md`
     only where that folder exists and something of theirs already points into it (Claude Code never loads it by itself).
     Where it does not exist, write a short version, under 150 words, under "My rules" in the `AGENTS.md` of their My AI folder,
     or to `~/.claude/rules/my-claude/<name>.md` where there is no such folder. Both load in every chat. If a same-named file exists, do NOT overwrite - surface it
     and ask whether to merge, rename, or skip.
   - **Skills** - if the Forge starter is installed, they are all in it: nothing to copy. Otherwise copy a
     consent-adopted full skill (`handoff`, `forge-aiops` together with `fix-this`, any of the five everyday ones) from
     `cold-start/skills/<name>/` into `~/.claude/skills/<name>/`. **Same-name guard (do this BEFORE any
     `cp -R`):** check whether `~/.claude/skills/<name>` already exists as a real directory OR a symlink
     (an adopter may already run their own `handoff`, or an `aiops` that points elsewhere). If it exists,
     do NOT copy over it - surface it and ask whether to skip, rename the incoming copy, or replace.
     Skip-and-surface is the default. This is the rules branch's no-overwrite discipline applied to
     skills, made dir-or-symlink aware. (`forge-intake` and `visual-decision-surface` are already wired
     by `install.sh`, so they are not re-copied here.) The folder name is the slash command: `/forge-aiops`, `/handoff`.
   - **Working notes** - the template goes in the root of a project they work in, never in `~/.claude/memory/`, where no
     work happens. Long-term facts go in Claude Code's own memory for that project. Do not make a second `MEMORY.md`.
   - **Global instructions** - if they adopted the starter and have no `AGENTS.md`, write the filled
     `AGENTS.md` starter. If they HAVE one, merge only the sections they lack (for example, add a
     precedence ladder if missing); show the diff before writing. Create or repair the sibling
     `CLAUDE.md` only after preserving any unique instruction content in `AGENTS.md`; its complete body
     must then be `@AGENTS.md`.
   - After each apply, append a line to the `## Adopt-record` section of `.forge-intake/state.md` with
     the file path + the action (added / merged / skipped-existing).
4. **With `safety: git`, commit the enhancement** (Phase 1 left a clean base, so this is one reviewable commit). Surface the
   commit message; on consent: `git -C ~/.claude add <explicit paths> && git -C ~/.claude commit`.
   Stage by explicit path, never `git add -A` here.
5. **Report what done looks like.** Three short parts: what changed (pieces added, merged and skipped, each file by its
   full path), how to undo it (the commit to revert, or the list of copies to put back), and what to try next. Say that
   new skills and rules appear in a new chat, not in one that is already open.
6. **Running this again adds nothing twice.** Read `.forge-intake/state.md` first, and skip every piece in its adopt-record.

## Hard rules

- **Never overwrite an existing file** without surfacing it and getting explicit consent. The default on
  any collision is skip-and-surface, never replace.
- **The safety copy is a precondition**, not a suggestion. No enhancement lands before Phase 1 is done.
- **The adopter is the decision authority.** Recommendations are strong but the adopter's unchecks are
  final. Present through the visual surface; honor every skip.
- **Stage by explicit path** on the enhancement commit.
- **Save state after every phase** to `.forge-intake/state.md`. This is what survives compaction.
- **No Forge piece carries author-specific content.** Everything shipped under `cold-start/` is
  genericized; if you ever notice a leaked absolute path or a private name in a piece you are about to
  apply, stop and flag it.

## The static companion (for non-interactive reading)

An adopter who prefers to read rather than run the wizard can follow
`../../../templates/which-pieces-to-adopt.md` - the same recommend → consent → enhance arc as a guided
checklist. The wizard and the checklist reach the same adopt-list; the checklist is the manual path.

## Reference files (load on demand)

| File | What it carries |
|---|---|
| `audit-checklist.md` | The exact files/globs to read in Phase 2 + what to summarize per category. |
| `recommendation-tiers.md` | The default-on vs surfaced-for-review tiering logic + the candidate-piece map. |
| `../scripts/preflight.sh` | The Phase 0 probe, for a Mac or Linux computer (safety mode, `~/.claude` presence). |
