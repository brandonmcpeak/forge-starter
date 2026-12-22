# release: core
# Forge Intake - Phase 2 audit checklist

The exact reads `existing-setup.md` performs in Phase 2, and what to summarize per category. Read only; never
edit in this phase. The audit is what makes adoption integrative: a piece the adopter already has a
good version of is not recommended for overwrite.

## What to read

| Category | Glob / file | Summarize |
|---|---|---|
| Global instructions | `~/.claude/AGENTS.md` | Does it have: identity block, communication rules, partnership/contract section, output conventions, skill-awareness section, a precedence ladder, canonical-paths section? Note each present/absent. |
| Claude import shim | `~/.claude/CLAUDE.md` | Does the complete body equal `@AGENTS.md` followed by one newline? Any other content is hierarchy drift; preserve unique instructions in `AGENTS.md` before repairing it. |
| Conditional rules | `~/.claude/rules-conditional/*.md` | List filenames + the one-line topic of each. Build a set of covered topics so recommendations target only gaps. |
| Native rules (auto-load) | `~/.claude/rules/*.md` | Same, if the directory exists. Files with `generated_from:` are `rules_sync.py` copies of a rules-conditional rule; a file without it and without `paths:` loads in every chat. |
| Skills | `~/.claude/skills/*/SKILL.md` | Name + the first line of each description. Note any that overlap Forge skills (handoff, visual surface, asking/deciding). |
| Hooks | `~/.claude/hooks/*.js` | Filenames + the event each fires on (read the top comment). |
| Settings | `~/.claude/settings.json` | Which hooks are actually wired (a hook file that exists but is not wired does not fire). |

## Per-category summary format (write to `.forge-intake/state.md`)

```markdown
## Phase 2: Audit

### AGENTS.md and Claude shim
- identity: present | absent
- communication rules: present | absent
- precedence ladder: present | absent
- canonical paths: present | absent
- skill awareness: present | absent
- CLAUDE.md shim: exact | missing | contains instruction content

### Rules (covered topics)
- <topic> (file: <name>.md)
- ...

### Skills
- <name>: <one-line purpose>

### Hooks (wired)
- <name>.js (<event>) - wired | present-but-unwired
```

## The audit-to-recommendation handoff

After the audit, every recommendation in Phase 3 is calibrated against this summary:

- A covered topic with a solid existing rule → recommend the Forge equivalent **OFF** (avoid
  duplication; note it in the surfaced-for-review band so the adopter can compare if they want).
- A gap (no rule on that topic) → recommend the Forge rule **ON** (default-on safe universal).
- A weak existing version (for example, an `AGENTS.md` with no precedence ladder) → recommend the
  Forge upgrade **ON, as a merge** (add the missing section; never replace their file).

## Respect signals

If the audit shows the adopter clearly has strong opinions encoded (a long, well-structured `AGENTS.md`;
many custom rules), bias toward surfaced-for-review and merges over default-on replacements. A heavy,
intentional existing harness earns a lighter touch.
