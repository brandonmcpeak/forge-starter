# release: core
# Knowledge map (template)

The companion to the routing map. The routing map answers "where does each repo live"; this answers
"where does knowledge live, and how is it organized" so the agent files things in the right place and
finds prior work instead of redoing it. Optional, and easy to add later: start it once you have enough
notes, research, or docs that the agent guesses wrong about where they go.

Fill the {{PLACEHOLDER}} rows, delete the rest, and point your routing map or `AGENTS.md` at this file.

## Knowledge areas

One row per durable area of knowledge you accumulate. The "home" is where new material in that area
should be written; the "find it via" column is how the agent locates existing material.

| Area | Home (where new material goes) | Find it via | Notes |
|---|---|---|---|
| {{Research}} | `{{path/to/research/}}` | `{{an index file, a naming convention, or a registry}}` | {{e.g. one report per file, dated}} |
| {{Decisions}} | `{{path/to/decisions/}}` | `{{a DECISIONS.md log}}` | {{append-only}} |
| {{Meeting notes}} | `{{path/to/notes/}}` | `{{date-based filenames}}` | |
| {{Reference docs}} | `{{path/to/reference/}}` | `{{a REFERENCE_INDEX.md}}` | |

## Naming + filing conventions

State the rules that keep the areas above consistent, so the agent files new work the same way every
time:

- {{Filename convention. Example: append an ISO date (YYYY-MM-DD) to persistent files.}}
- {{One-file-per-thing vs. append-to-a-log, per area.}}
- {{Where the index lives for each area, and whether it is hand-maintained or generated.}}

## Before creating new knowledge

The point of this map: check it first. Before writing a new doc, the agent should look here for the
area's home and existing index, and add to or update what is there rather than starting a parallel
copy. A wrong or duplicated knowledge file is worse than none.
