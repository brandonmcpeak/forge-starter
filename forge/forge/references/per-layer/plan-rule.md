---
release: core
---
# Plan for rule components

## When this applies
After triage routes to RULE, plan the body: BLUF, hard rules, exemption clause, and where it will live (the rule home, see `forge/references/per-layer/build-rule.md`).

## Inputs needed
- Rule name and topic
- Hard rules (numbered, ≤7 ideally)
- When this rule applies (conditions)
- Exemption clause text
- Friction log file path (only where a rule router exists)

## Step-by-step
1. Write the BLUF in one sentence — what's enforced and why.
2. Number the hard rules. Keep each rule actionable and testable.
3. Define the exemption clause — when does the rule NOT apply?
4. Where a rule router exists, pick the friction log location: `~/.claude/rules-audit/<rule-slug>-friction-log-YYYY-MM.md`.
5. **Decide how it loads.** No rule router: it loads in every new chat, so keep it under about 150 words, or give it `paths:` so it loads only with matching files; then skip the rest of this step and step 6. Where a rule router exists, **decide the load scope** (per `build-rule.md` "Deployment location and load scope"):
   - **What triggers the rule?** An action, command or intent (send, commit, ask) → `router`. A file type that means the same thing anywhere → `shape`. Work on files inside one registered subtree → `subtree-lazy`, or `subtree-eager` if it must be present before any file is touched and is small.
   - **Router is the default.** Add a scope only when a file path reliably signals the trigger; Bash-only actions and files outside the chat's folder never auto-load.
   - Write the globs and check each matches at least one real file; `shape` globs start with `**/`; subtree globs are relative to the subtree root; never absolute or `~/` globs.
   - Reference the rule from its cluster index (and the subtree `AGENTS.md`) with a plain path in every case; scoped rules get the 🔁 marker. **DO NOT use `@`-pointer syntax** for the rule.
6. **Surface the scope decision via AskUserQuestion when it costs every chat or a lot of tokens**: `always`; `subtree-eager` over 3 KB; any auto-loaded rule over 10 KB; any catch-all glob. The prompt names the rule, its byte size, the token cost (bytes ÷ 4) and where it loads, with "router (Recommended)" first unless the evidence says otherwise. The approval lands as a dated frontmatter field (`always_approved`, `eager_approved`, `size_approved`, `catchall_approved`) only on explicit confirmation. Background: the 2026-05-25 ~100K-token always-load incident.

## Pitfalls
- Mixing declarative rules with procedural steps — those belong in a SKILL.
- Rule body >300 lines — split into sub-rules or move details to a reference.
- No exemption clause — every rule has a legitimate exception; pre-name it to avoid friction.
- Friction log not actually consulted, where one is kept — review monthly per the convention.

## See also
- [[build-rule]] — scaffold once planned
- [[publish-rule]] — install to the rule home
- [[triage-gates]] — overall triage flow
