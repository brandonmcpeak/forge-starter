---
release: core
---
# Build for rule components

## When this applies
After plan-rule completes, scaffold the rule markdown in staging.

## Inputs needed
- Plan output: name, BLUF, hard rules, exemption clause, and (only where a rule router exists) friction log path

## Deployment location and load scope (default: router)

> **The rule home.** If `~/.claude/rules-conditional/` exists, this setup has a rule router: the canonical file goes
> there, with a pointer in its index, exactly as before. If it does not exist, write the rule under
> "My rules" in the `AGENTS.md` of the person's My AI folder, which every AI tool they connected reads in each new chat; keep it
> under 40 words. No My AI folder, or a rule for certain files only: write it to `~/.claude/rules/my-claude/<topic>.md`, which
> Claude Code loads by itself (under about 150 words, or with `paths:` frontmatter so it loads only with matching files).

**No rule router? Stop here and go to the steps.** The rule needs no `load_scope`, no `release:` tag, no friction log and
no `[[wikilinks]]`. To load it only with certain files, this is all the frontmatter it needs:

```yaml
---
paths:
  - "**/*.csv"
---
```

**The rest of this section applies only where a rule router exists.**

**There, the canonical file always lives in `~/.claude/rules-conditional/<topic>.md`.** That folder is NOT
auto-loaded. How the rule reaches a session is its **load scope**, declared in the rule's frontmatter
(`load_scope`, `load_targets`, `paths`). Native rules folders (`~/.claude/rules/` and any
`<subtree>/.claude/rules/`) hold only **generated copies** written by
`forge/scripts/rules_sync.py`; never hand-write or symlink a file there.

| Scope | Loads when | Use for |
|---|---|---|
| `router` (default) | the model reads the index bullet, then the rule | actions, commands, intents; anything a file path cannot signal |
| `shape` | a chat reads or writes a file matching a `**/`-prefixed glob inside its own folder | file types that mean one thing anywhere (`**/WORKING-CONTEXT.md`) |
| `subtree-lazy` | a matching file in a registered subtree is read or written (globs relative to the subtree root) | rules for some files in one subtree |
| `subtree-eager` | a chat starts at or below the subtree, or touches any file in it from above | small rules needed before any file is touched |
| `always` | every chat | rare; needs `always_approved: <date>` from the harness owner |

Proven limits (proof tests 2026-12-03): auto-load never fires on Bash-only access, never for a file
outside the chat's folder (sibling repos), and lazy loads drop at `/compact` until the next matching
touch. So a Hard-floor rule never relies on lazy auto-load alone: it keeps its core line or hook.

Caps (`rules-conditional/_subtrees.yaml`, enforced fail-closed by `rules_sync.py`): an auto-loaded
rule over 10 KB needs `size_approved`; an eager rule over 3 KB needs `eager_approved`; chat-start
rules along any folder chain stay under 12 KB; catch-all globs (`**/*.md`, `**/SKILL.md`, ...) need
`catchall_approved`. A rule that fails a check gets no copy and stays router-only.

Why: rules that load in every chat can eat a large part of it before any work starts.
Load scopes (added 2026-12-03, Forge 1.2.0; see `forge/references/changelog.md`)
prevent that: nothing reaches every chat without a dated yes, and every copy is checked.
Friction logs go to `~/.claude/rules-audit/<rule-slug>-friction-log-YYYY-MM.md`, never inside
`rules-conditional/` (keeps the rule folder to rules only).

## Step-by-step
1. Copy `forge/assets/templates/rule/declarative-rule-template.md` to `staging/rules/<topic>.md`.
2. Fill in BLUF, numbered hard rules and exemption clause. Where a rule router exists, also the friction log location and the load-scope frontmatter (`load_scope`, plus `load_targets` / `paths` when not `router`). Where it does not, delete the template's friction log section and its frontmatter, except `paths:` when the rule is for certain files.
3. Add 'When this rule applies' section listing the conditions.
4. Add 'See also' footer linking to related rules, if there are any.
5. Spawn `forge-rule-writer` sub-agent with the per-layer reference and template.
6. Validator pass: run `forge-review --layer rule <path>`.

## Pitfalls
- Writing the rule to `~/.claude/rules-conditional/` on a setup without a rule router. Nothing loads that folder, so the rule is never read.
- Where a `release:` convention exists: no frontmatter — rules there need at minimum a `release:` tag. Content with private paths, names or personal preferences takes this setup's private tag (`private_release_tag=` in `forge/assets/local-setup.txt`), never `core`: everything tagged `core` can be published.
- Where a rule router exists: a hand-made or symlinked file in a native `.claude/rules/` folder: it loads without the scope checks (and a symlinked lazy rule in a subtree folder never loads at all).
- Body that mixes declarative rules with multi-step procedure — that's a SKILL, not a rule.
- No friction log location, where friction logs are kept — without it, you can't tell if the rule is working. Without logs, `/forge track` keeps a simple "did it work?" record.
- Long prose paragraphs — rules need adherence; prose doesn't enforce.

## See also
- [[plan-rule]]
- [[review-rule]]
- [[publish-rule]]
