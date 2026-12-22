# release: core
# Forge Intake - Phase 3 recommendation tiers

How the wizard decides default-on vs surfaced-for-review for each candidate Forge piece, and the
candidate-piece map.

## The two tiers

**default-on (safe universal).** Recommended ON; the adopter unchecks to skip. A piece qualifies when:
1. it helps essentially any Claude Code setup,
2. it does not overwrite an existing file (it adds a new one, or merges only missing sections), and
3. it does not encode a personal preference the adopter would want to set themselves.

**surfaced-for-review.** Recommended OFF by default; surfaced for an explicit yes. A piece lands here
when it interacts with the adopter's existing setup, their git posture, or their voice/preferences, OR
when the audit shows they already run a solid equivalent (skip to avoid duplication, but let them
compare).

## Candidate-piece map

| Piece | Source path | Default tier | Tier-flip condition (from the audit) |
|---|---|---|---|
| `git-commit-policy` rule | `../../../rules-conditional/git-commit-policy.md` | default-on | already have a commit-policy rule → surfaced-for-review (compare) |
| `defense-in-depth` rule | `../../../rules-conditional/defense-in-depth.md` | default-on | already cover the 3-layer frame → surfaced-for-review |
| `claude-md-as-glue` rule | `../../../rules-conditional/claude-md-as-glue.md` | default-on | single-repo adopter with no subtree CLAUDE.md sprawl → surfaced-for-review (lower value) |
| `asking-questions-and-decisions` rule | `../../../rules-conditional/asking-questions-and-decisions.md` | default-on | already run a strong asking rule → surfaced-for-review |
| `provable-done` rule | `../../../rules-conditional/provable-done.md` | default-on | - |
| `surfaced-flags-must-terminate` rule | `../../../rules-conditional/surfaced-flags-must-terminate.md` | default-on | - |
| `checkpoint-discipline` rule | `../../../rules-conditional/checkpoint-discipline.md` | default-on | - |
| `file-references` rule | `../../../rules-conditional/file-references.md` | default-on | pair it with the `link-hint` hook below where Node is present |
| `handoff` skill + lite-convention | `../../handoff/` | default-on | already run a handoff skill → surfaced-for-review |
| visual decision surface bundle | `../../visual-decision-surface/` | default-on | already run a visual/decision-panel skill → surfaced-for-review |
| `forge-aiops` problem log + `fix-this` | `../../forge-aiops/` + `../../fix-this/` | default-on | already run an `aiops`/issue queue → surfaced-for-review (it reads and matches the log they have, and never starts a second one) |
| five everyday skills | `../../plan-with-me/`, `../../look-it-up/`, `../../sound-like-me/`, `../../plan-my-week/`, `../../after-a-call/` | surfaced-for-review | has no skill for that job yet → default-on for that one |
| `link-hint` hook | `../../../hooks/link-hint.js` | surfaced-for-review | works with many files and has Node → default-on; no Node → skip, the `file-references` rule covers it |
| Obsidian link service | `../../../services/` | surfaced-for-review | keeps notes in Obsidian and has Node → default-on; everyone else → skip |
| starter global hierarchy | `../../../templates/AGENTS.md.template` + `../../../templates/CLAUDE.md.template` | surfaced-for-review | no AGENTS.md at all → default-on (write the filled instruction file + one-line shim); has AGENTS.md → offer section-merge and shim repair only |
| routing-map template | `../../../templates/routing-map.template.md` | surfaced-for-review | multi-repo adopter → default-on |
| working notes + memory | `../../../memory/` | default-on | already run working notes → surfaced-for-review (compare). Long-term memory is Claude Code's own; never add a second store |
| local-governance templates | `../../../templates/AGENTS.md.template` + `../../../templates/wiring-local-governance.md` | surfaced-for-review | multi-repo / monorepo adopter → default-on |
| knowledge-map template | `../../../templates/knowledge-map.template.md` | surfaced-for-review | accumulates research/docs across areas → default-on |

## The git-commit-policy lead recommendation

`git-commit-policy` is the highest-leverage default-on for most adopters: the lifecycle-stage model
(pre-live → full auto, live → ceremony at the declared boundary) plus the never-bypass hard-rule floor
is the direct fix for the common "the agent auto-commits things I did not want committed" pain. Lead
with it in Phase 3, calibrated to the adopter's audit ("your setup commits aggressively - this gives
you a stage gate").

## Recommendation language (per piece)

State a tier and a one-line "why" calibrated to the audit:

- default-on: "You lack X and Y would help. **Recommend ON.**"
- surfaced-for-review (duplication): "You already run a strong X - skipping to avoid duplication, but
  here is the Forge version if you want to compare. **Recommend OFF.**"
- merge: "You have an AGENTS.md but no precedence ladder - recommend adding just that section.
  **Recommend ON (merge).**"

## Honoring skips

Every unchecked piece is final. The wizard never adopts a piece the adopter unchecked, and never
re-recommends it in the same run. If the adopter wants it later, they re-run the wizard or follow
`../../../templates/which-pieces-to-adopt.md`.
