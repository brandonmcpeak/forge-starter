---
release: core
type: RULE
status: Active
version: 1.0
tags: []
# No ~/.claude/rules-conditional/ folder on this setup (no rule router)? Delete everything between the --- lines,
# keep only `paths:` if the rule is for certain files, delete the friction log section, and stay under about 150 words.
load_scope: router   # router | shape | subtree-lazy | subtree-eager | always (see build-rule.md)
# load_targets: [user]          # shape/always: [user]; subtree scopes: names from rules-conditional/_subtrees.yaml
# paths:                        # shape and subtree-lazy only
#   - "**/<file-shape>"
---
# <Rule Name>

## BLUF

<One sentence describing what this rule enforces and why.>

## Hard rules

1. <First declarative rule — "always X" or "never Y">.
2. <Second declarative rule>.
3. <…>

## When this rule applies

<Conditions: which subtrees, file types, contexts. Be specific.>

## Exemption clause

<When this rule does NOT apply. Every rule has legitimate exceptions; pre-name them so the rule is followable.>

## Friction log location

<Rule router only. Otherwise delete this section.>

Each violation goes into a dated monthly log at:

`~/.claude/rules-audit/<rule-slug>-friction-log-YYYY-MM.md`

Entry format:

```
### YYYY-MM-DD-NNN
- session cwd:
- offending text: (quoted)
- violation context:
- what the correct output should have been:
- notes:
```

Review monthly. Patterns recurring 3+ times become candidates for new hard rules or skill updates.

## See also

- <related rules or references>
