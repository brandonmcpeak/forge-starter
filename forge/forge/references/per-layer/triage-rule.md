---
release: core
---
# Triage for rule components

## When this applies
User wants a persistent declarative constraint the agent reads and applies — e.g., naming conventions, voice rules, when-not-to-X clauses. Rules need adherence, not enforcement; if enforcement matters, route to HOOK.

## Inputs needed
- The constraint in one sentence
- Where the rule applies (global / per-project / per-subtree via the applicable `AGENTS.md`)
- Whether an exemption clause is needed
- Whether a friction log will be needed (only where a rule router exists; rules >3 hard rules usually do)

## Step-by-step
1. Confirm the constraint is declarative (`always do X` / `never do Y`) — not a multi-step workflow (that's a SKILL).
2. Confirm the constraint does not need deterministic enforcement (else HOOK).
3. Check for overlap with existing rules. No rule router: read `~/.claude/rules/**/*.md` and the person's `CLAUDE.md`. Where a rule router exists: `~/.claude/rules-conditional/*.md` (every canonical rule lives there). There, native folders (`~/.claude/rules/`, `<subtree>/.claude/rules/`) hold generated copies of those same rules (`rules_sync.py status` lists them), plus any project-owned rule folders such as a client repo's own `.claude/rules/`; check those too.
4. If new, emit verdict: `Bucket: RULE / Action: CREATE / Scaffold: staging/rules/<topic>.md / Template: forge/assets/templates/rule/declarative-rule-template.md / Home: the rule home ("My rules" in their My AI file, or ~/.claude/rules/my-claude/ without one, or ~/.claude/rules-conditional/ where a rule router exists) / Load-scope default, router setups only: router (see plan-rule.md steps 5-6 for shape, subtree and always).`

## Pitfalls
- Writing a 5-paragraph rule body — rules need adherence; prose doesn't enforce. Keep them numbered + short.
- Skipping the exemption clause — every rule eventually has a legitimate exception; pre-name it.
- Forgetting the friction log location, where logs are kept — without a log, you can't tell if the rule is working.

## See also
- [[triage-hook]] — when enforcement matters
- [[triage-memory]] — when the rule is really a fact, not a constraint
- [[bucket-decision-tree]]
