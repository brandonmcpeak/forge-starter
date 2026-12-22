---
release: core
---
# Staleness Policy

Guidelines for keeping Forge skills fresh. Staleness signals warn but do NOT block
publish (unlike security_scan.py). They feed into the evolve workflow and the /aiops queue, where one exists.

## Decay Thresholds

| Signal | Threshold | Severity |
|---|---|---|
| `last_verified` field missing | Immediate | MEDIUM |
| `last_verified` age | 180 days (6 months) | MEDIUM |
| Deprecated model name in `model` field | Immediate | HIGH |
| Deprecated model reference in body | Immediate | MEDIUM |
| Pinned library version in scripts | Informational | LOW |
| Body date older than 360 days | Informational | LOW |

## The `last_verified` Field

Add `last_verified` to your skill's `metadata` frontmatter:

```yaml
metadata:
  author: forge
  version: 1.0.0
  last_verified: 2026-04-10
```

Update `last_verified` whenever you:
- Verify the skill still activates correctly
- Test it against a real use case
- Run it through the eval pipeline
- Review the instructions for accuracy

You do NOT need to update it just because Claude improved — only when you have
actively verified the skill still does what it claims.

## Deprecated Models

The following model names are considered stale in Forge skills:

| Model string | Replacement |
|---|---|
| `claude-1.*` | `claude-haiku-4-5` or `claude-sonnet-4-6` |
| `claude-2.*` | `claude-sonnet-4-6` |
| `claude-instant` | `claude-haiku-4-5` |
| Any pinned `gpt-3.5-turbo-0301` or `gpt-4-0314` | Unpin — use current alias |

Forge skills should use the semantic model aliases (`sonnet`, `opus`, `haiku`) or
`inherit` (default) rather than pinning specific model version strings. Aliases
automatically resolve to the best current version.

## Scheduled Staleness Check

Run periodically to surface aging skills across the entire ecosystem:

```bash
# Check a single skill
python3 forge/scripts/staleness_check.py skills/my-skill/

# Custom threshold (90 days for fast-moving domains)
python3 forge/scripts/staleness_check.py skills/my-skill/ --days-threshold 90
```

During `forge-review`, staleness findings appear in the review report. The reviewer
can choose to:
1. **Update now** — run `/forge evolve` to refresh the skill
2. **Defer** — log a `/aiops` goal for later (no queue: note the date in the review report)
3. **Accept** — document in SKILL.md if staleness is intentional (e.g., a skill that
   intentionally references a legacy API for compatibility)

## Skills Exempt from Staleness

Some skills are intentionally time-stable:
- Skills built around unchanging specs (RFC-level protocols, POSIX standards)
- Utility skills that wrap core CLI tools that rarely change

Document exemptions in the skill's `metadata`:

```yaml
metadata:
  staleness_exempt: true
  staleness_exempt_reason: "Wraps POSIX tar — interface stable since 1988"
```

`staleness_check.py` skips skills with `staleness_exempt: true`.
