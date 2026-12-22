---
release: core
---
# Evolve for rule components

## When this applies
Improve a rule based on friction-log review or recurring violations.

## Inputs needed
- The rule .md path
- Friction log entries from the past month, where a log is kept. No log: the person's own examples of when it did not work, or its `/forge track` record

## Step-by-step
1. Read the friction log (or those examples). Look for 3+ recurrences — those signal hard-rule gaps.
2. Refine hard rules, exemption clauses, or add new sections.
3. Avoid bloating prose — keep hard rules numbered and short.
4. Update `When this rule applies` if scope shifts.
5. Log the evolution at the bottom of the friction log, where one is kept.

## Pitfalls
- Adding 5 paragraphs of prose to 'fix' a rule — adherence requires terseness.
- Removing exemption clauses to be 'stricter' — exemptions are why the rule is followable.
- Editing the rule without reviewing the friction log or the real examples first.
- Skipping the change log inside the rule (top of file or commit message).

## See also
- [[review-rule]]
- [[plan-rule]]
