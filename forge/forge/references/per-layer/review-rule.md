---
release: core
---
# Review for rule components

## When this applies
Audit an existing rule markdown for clarity, enforceability, and friction-log discipline.

## Inputs needed
- The rule .md path
- The friction log (if exists)
- Whether this setup has a rule router (`~/.claude/rules-conditional/` exists). Steps marked "router" apply only then
- Other rules it references

## Step-by-step
1. Check BLUF: present, one sentence, captures the rule.
2. Check hard rules: numbered, ≤7, actionable, testable.
3. Check exemption clause: present and specific.
4. (router) Check friction log location: path matches `~/.claude/rules-audit/<slug>-friction-log-YYYY-MM.md`.
5. Check 'When this rule applies' section.
6. Check `release:` frontmatter, only where the setup's other rules carry that tag.
6b. Check it can load at all: the file sits in the rule home (`forge/references/per-layer/build-rule.md`). A rule in `~/.claude/rules-conditional/` with no router and no pointer is never read: that is a Critical finding. With no router, also check it is under about 150 words or has `paths:`.
7. (router) Check the load scope (`load_scope`, default `router`): it matches the trigger shape (a file path reliably signals it, or not); `shape` globs start with `**/`; each glob matches at least one real file and is not a catch-all; the rule is not a long authoring spec that would load on every read of a common file; no existing hook already injects the same content; a Hard-floor rule does not rely on lazy auto-load alone. Then run `python3 forge/scripts/rules_sync.py check` (exit 0 required).

## Pitfalls
- Rules with no numbered hard rules — prose doesn't enforce.
- No exemption clause — every rule has a legitimate exception; pre-name it.
- No friction log where the setup keeps them — without it, you can't tell if the rule is working.
- Multi-step procedure inside a rule body — that's a SKILL.
- A scope chosen because the rule feels important rather than because a file path signals it — auto-load trades tokens for recall; spend them where the path is a reliable signal.

## See also
- [[plan-rule]]
- [[evolve-rule]]
