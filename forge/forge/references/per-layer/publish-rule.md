---
release: core
---
# Publish for rule components

## When this applies
Deploy a rule from staging to the rule home (see `forge/references/per-layer/build-rule.md`).

## Inputs needed
- Staged rule at `staging/rules/<topic>.md`
- Where a rule router exists, a decision: which cluster index (and subtree `AGENTS.md`) points at it; its load scope (`router` default; `shape`, `subtree-lazy`, `subtree-eager`, rare `always`)

## Step-by-step

**No `~/.claude/rules-conditional/` folder (no rule router):**
1. Show the person the finished rule in chat and ask for a yes.
2. On the yes, write it to the rule home: "My rules" in the `AGENTS.md` of the person's My AI folder, one bullet for one rule, or `~/.claude/rules/my-claude/<topic>.md` if they have no such folder. Leave out `release:`, `load_scope` and the friction log section.
3. Read the file back to confirm it is there. Tell them it works in every NEW chat, and give them one sentence to try there that should show the rule working.

**Where a rule router exists:**
1. Where `~/.claude/hooks/governance-protector.js` exists, verify the governance-pause marker exists and is fresh.
2. Copy `staging/rules/<topic>.md` → `~/.claude/rules-conditional/<topic>.md`.
3. Add a trigger plus plain-path pointer to the matching cluster index `~/.claude/rules-conditional/INDEX_<cluster>.md` (not the AGENTS.md core). If the rule has a load scope other than `router`, run `python3 ~/.claude/skills/forge/scripts/rules_sync.py sync --rule <topic>` (exit 0 required), add the 🔁 marker to the bullet, and commit the generated copies with the rule in each repo that tracks them. Never place a file in `~/.claude/rules/` by hand.
4. If subtree-scoped: add the trigger plus plain-path pointer to the `AGENTS.md` at the right tree root.
5. Verify the sibling `CLAUDE.md` remains exactly `@AGENTS.md`.
6. Create the initial friction log file at the documented path.

## Pitfalls
- Copying to `~/.claude/rules-conditional/` when no router reads it — the rule is never loaded.
- Adding a subtree-specific rule pointer to global `~/.claude/AGENTS.md` — broadens its scope unnecessarily.
- Where friction logs are kept: skipping the friction log file creation — the rule looks complete but isn't trackable.
- Updating rules in-place without versioning — diff is hard to follow.

## See also
- [[plan-rule]]
- [[build-rule]]
- [[review-rule]]
