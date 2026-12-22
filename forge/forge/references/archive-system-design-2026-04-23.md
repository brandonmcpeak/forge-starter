---
release: core
type: design-spec
status: draft
last_updated: 2026-04-23
owner: forge
---

# Skill Archive System — Design Spec (Draft v0)

## BLUF

Add skill lifecycle management to Forge: `archive`, `reactivate`, `list`,
`status`. Deactivates installed skills without deleting source, tracks them in
an append-only JSONL log, and surfaces them through existing `ecosystem_index`
so triage sees archived capabilities before users rebuild them. Fits alongside
Forge's existing create/review/evolve/convert lifecycle; no new top-level
concept.

## Problem

Every installed skill is loaded into context at session start, and many are not
in active rotation. Uninstalling by `rm` violates
"never-delete-always-archive" and destroys reactivation metadata. The operator
needs deactivation that is:

1. **Reversible in one command** — no "where was the source again?" later.
2. **Audit-logged** — when, why, what tier, what dependents.
3. **Triage-visible** — when building new work, Forge should see archived
   capabilities and recommend reactivation vs. rebuild.
4. **Safe against orchestrators** — the `ads` and `chief-of-staff` dispatchers
   route to sub-skills; archiving a sub-skill must flag the dependent.

## Design

### Three artifacts

| Artifact | Location | Role |
|----------|----------|------|
| `archive_log.jsonl` | `~/.claude/skills/_archive/archive_log.jsonl` | Append-only event log. Source of truth. |
| `_archive/<name>/` | `~/.claude/skills/_archive/<name>/` | Physical location for archived plain-dir skills (symlinks don't need a body here). |
| `SKILLS_REGISTRY.md` "Archived Skills" section | a sibling skills library's `SKILLS_REGISTRY.md` | Human-readable rollup. Regenerated from log by `--update-registry` flag. Optional, not primary. |

### Deactivation flow by skill type

```
~/.claude/skills/<name> is a symlink (the common case):
  1. Read target with os.readlink()
  2. Look up dependents via ecosystem_index.py (flag orchestrator conflicts)
  3. Append archive event to archive_log.jsonl
  4. os.unlink(~/.claude/skills/<name>)
  5. Source at target is NEVER touched

~/.claude/skills/<name> is a plain directory (e.g., bookkeeper, repo-blueprint):
  1. Look up dependents
  2. Append archive event
  3. shutil.move(~/.claude/skills/<name>, ~/.claude/skills/_archive/<name>/)

~/.claude/skills/<name> is plugin-namespaced (anthropic-skills:*, superpowers:*, etc.):
  REJECT. Different lifecycle (plugin enable/disable, not file-system).
  Return exit code 2 with pointer to plugin management.
```

### Reactivation flow

```
Read last archive event for <name> from log.
If type=symlink: os.symlink(target, ~/.claude/skills/<name>)
If type=directory: shutil.move(~/.claude/skills/_archive/<name>/, ~/.claude/skills/<name>)
Append reactivate event with timestamp and reason.
```

### Log event schema

One JSON object per line. Two event types: `archive`, `reactivate`.

```json
{
  "event": "archive",
  "name": "example-skill",
  "timestamp": "2026-04-23T16:22:00Z",
  "type": "symlink",
  "original_path": "~/.claude/skills/example-skill",
  "target": "<your-skills-library>/skills/example-skill/",
  "reason": "Not needed in the current sprint",
  "tags": ["example", "variant-of:parent-skill"],
  "dependents": ["parent-skill", "related-skill"],
  "dependents_warning": "An orchestrator routes to this skill; audit the flow before running"
}
```

```json
{
  "event": "reactivate",
  "name": "ads-meta",
  "timestamp": "2026-05-15T10:00:00Z",
  "reason": "A new project needs it"
}
```

### Current-state query

Fold the log from oldest to newest. The last event per `name` determines
current status. No separate state file to drift.

```python
def current_status(name: str) -> dict | None:
    last = None
    for event in read_log():
        if event["name"] == name:
            last = event
    return last  # None means never archived
```

### Tag vocabulary (extensible)

Seed tags for the operator's first archive pass:

- `ad-platform`: skills that each cover one ad platform
- `executive-advisor`: skills that play one executive role
- `legal-variant`: near-copies of one legal skill
- `cloud-infra`: skills for one cloud vendor
- `ops`: day-to-day operations skills that are rarely used

Tags are free-form; enforce nothing. They're for the operator's later "reactivate
all `ad-platform`" bulk ops.

### Integration with ecosystem_index.py

Current behavior: `ecosystem_index.py --refresh` scans `~/.claude/skills/`
(excluding plugin prefixes) and builds `~/.cache/forge/ecosystem.json`.

Patch:
1. Also scan `archive_log.jsonl` and include archived skills in the index
   with `status: archived` field.
2. `triage_intent.py` then sees archived capabilities during phase-0 and can
   suggest "this exists in archive — reactivate rather than rebuild."

One-line change in `ecosystem_index.py`. Deferred until CLI is approved.

### Integration with SKILLS_REGISTRY.md

Current: skill rows have `Status` column (values: `active`, `active -- provisional`, etc.).

Patch: add `archived` as a valid value, and add an "Archived Skills" section
at the bottom with a generated table. CLI's `--update-registry` flag rewrites
that section from the log; users can still hand-edit the `active` sections above.

### CLI surface

```
forge archive <name> [--reason "..."] [--tag TAG [--tag TAG ...]]
                        [--update-registry] [--dry-run] [--force]

forge reactivate <name> [--reason "..."] [--update-registry] [--dry-run]

forge archive-list [--tag TAG] [--archived-only | --reactivated-only]

forge archive-status <name>

forge bulk-archive --from-file <path> [--reason "..."] [--tag TAG ...]
                     [--update-registry] [--dry-run]
```

Hook into forge dispatcher in `SKILL.md` "Quick Reference" table:

```
| `/forge archive <name>` | Deactivate an installed skill (logs metadata, reversible) |
| `/forge reactivate <name>` | Restore an archived skill |
| `/forge archive-list` | Browse archived skills, optionally by tag |
```

### Orchestrator-dependent safety

Before archiving, CLI computes dependents by reading installed skills'
`SKILL.md` files and finding ones that route to the target (grep for the
target name in orchestrator SKILL.md files). If found, emit warning:

```
WARNING: 2 skills reference 'ads-meta' in their routing:
  - ads (delegates for Facebook/Instagram campaigns)
  - ads-audit (called during multi-platform audit)
Archiving 'ads-meta' will leave those routes dangling.
Proceed? [y/N]
```

`--force` skips the prompt. `--dry-run` shows the warning without acting.

This is the main safety against the "half-killed C-suite" problem I flagged
in the earlier conversation.

## Approval checkpoint

Before I ship Wave 2 (the CLI becoming default forge surface), confirm:

1. Log location: `~/.claude/skills/_archive/archive_log.jsonl` — OK or elsewhere?
2. Event schema above — missing fields? Overcomplicated?
3. Tag vocabulary seed — add/remove?
4. CLI subcommand names — `archive` / `reactivate` / `archive-list` read clearly?
5. `--update-registry` as opt-in vs. always-on — I lean opt-in so registry doesn't churn on experiments.
6. Orchestrator-dependency check — grep-based is cheap; alternative is
   explicit `dependents_of` field maintained in each SKILL.md. Worth the
   discipline?

After approval I'll:
- Ship the CLI (tested against a single dry-run archive of a non-dependent skill like `ads-apple`)
- Patch `ecosystem_index.py` for archive-awareness
- Add the forge SKILL.md "Quick Reference" rows
- Update SKILLS_REGISTRY.md with the Archived section header
- Run your first bulk-archive pass once all above is green
