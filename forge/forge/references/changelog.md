---
release: core
type: REFERENCE
status: Active
version: 1.0
tags: [forge, changelog]
usage: "Version history for the forge orchestrator skill, newest first. Read only when you need why something changed; behavior lives in the steps themselves."
---
# Forge changelog

## forge-triage 2.2.0 (2026-12-08): placement test

Process step 5b and a `Placement:` verdict line: on IMPROVE, EXTEND_EXISTING and COMPOSE, quote the host's stated purpose and test whether the content fits it, before naming a host file. Nearest-file and precedent are not fits; a plan's chosen home does not skip the test; no logical home is an architecture gap put to the user.

## 1.3.1 (2026-12-08): meta-skill change gate, and its first review's fixes

`forge/scripts/meta_skill_gate.py` (+ `test_meta_skill_gate.py`, 18 tests): for the 7 meta skills, a reach check on every commit (does anything on the normal path load each added or changed file? shadow to 12-14, blocking from 12-15, via check C in `commit-test-gate.js` once deployed) and a background cross-lineage review (Gemini, else Grok) on commits that add a capability. `forge-review` Step 6 runs the reach check on every component. The first live review (Gemini on the 1.3.0 commit `e4e63050`) found five issues, fixed here: `forge-triage` now loads `bucket-decision-tree.md` Q5 and `patterns.md` for multi-agent work; Q5 names LOOP and the full runtime list; the runtime rule in `patterns.md` gains a separate-sessions question and sends a one-off with no Workflow opt-in to sub-agents; `forge-plan` Step 4a lists sessions as a runtime; this metadata and the Reference Files line are current.

## 1.3.0 (2026-12-04): agent-team shapes in patterns.md

`forge/references/patterns.md` gains a section for jobs split across agents: the six team shapes from revfactory/harness v2.1.0 (pipeline, fan-out/fan-in, expert pool, producer-reviewer, supervisor, hierarchical delegation), each with its live instance in this harness; the selection rule (the control flow decides the shape and the runtime, not the team size); persistent vs fresh agents with measured costs; typed handback (from aden-hive/hive); and seven verification add-ons. Supervisor has no live instance yet; hierarchical is partial. One outside-context review (opus-reviewer) fixed two wrong instances (deliberation-modes `/council` as independent skeptics; cross-examine as a revise loop) and split the rule into shape vs runtime. `bucket-decision-tree.md` Question 5 links to it. Found while writing it: the synthesis panel allows 5 revise rounds where revfactory caps at 2 to 3 (not changed).

## 1.2.0 (2026-12-03): rule layer load scopes

A rule now says how it reaches a session, in a `load_scope` frontmatter field:

- `router` (the default): pulled through its index bullet, as before.
- `shape`: auto-loads when the chat touches a matching file type anywhere (copy in `~/.claude/rules/`).
- `subtree-lazy`: auto-loads when the chat touches a matching file inside one registered subtree.
- `subtree-eager`: loads at chat start for chats in that subtree (3 KB cap without approval).
- `always`: every chat; needs a dated `always_approved`.

The canonical rule stays in `~/.claude/rules-conditional/` where a rule router exists. `forge/scripts/rules_sync.py` writes generated
copies into native `.claude/rules/` folders. Each copy carries `generated_from` and `source_sha256`, and
`rules_sync.py check` fails on a stale, hand-made or orphan copy. Validation is fail-closed: a bad scope
removes the rule's copies. Caps: 10 KB per auto-loaded rule (`size_approved` to exceed), 12 KB of
chat-start rules along any folder chain, no catch-all globs without `catchall_approved`. The subtree
registry is `~/.claude/rules-conditional/_subtrees.yaml`; with no registry, only `shape` and `always` work.

Why copies and not symlinks: Claude Code 2.1.334 never loads a symlinked path-scoped rule from a subtree
`.claude/rules/` folder, and an `@import` stub loads without its body. Path globs in `~/.claude/rules/`
match only files inside the chat's own folder, on Read, Write or Edit (never on Bash).

Changed: `per-layer/build-rule.md` (scope table, steps), `plan-rule.md` (scope decision and approval gate),
`triage-rule.md`, `review-rule.md` (new load-scope check), `publish-rule.md`, the rule template
(`load_scope: router`), `forge-rule-writer` and `forge-validator` agents, `ecosystem_index.py` (indexes
`load_scope`), forge-intake's audit. New: `forge/scripts/rules_sync.py`, `forge/scripts/test_rules_sync.py` (16 tests).

Also: the skill description was trimmed from 1,210 to 1,019 characters (the Agent Skills limit is 1,024;
`validate_component.py` score 66 to 86). Dropped trigger phrases: "skill builder", "scaffold skill",
"skill architecture", "multi-platform", "cross-platform", "register skill".

## 1.1.0 (2026-10-02): loop design

Composite LOOP frame over the six layers (triage, plan, review), loop-design references, loop-spec and
plist templates, `loop_receipt.py`.
