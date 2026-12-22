<!--
release: core
  ROUTING MAP - blank template. Fill this with YOUR repos and key directories.

  A routing map resolves verbal references ("the templates folder", "the task system", "the site
  repo") to absolute paths, so the agent does not re-derive them every turn and does not write files
  to invented locations. Point to this file from your AGENTS.md "Canonical paths and routing" section.

  This is a STARTER STRUCTURE. Delete the example rows, fill your own. See
  "how-to-derive-routing-map.md" for the discovery flow.
-->

# Routing Map

## Repository map

One row per git repo you work in. The "authority" column is what that repo is the source of truth for.

| Repo | Absolute path | Authority / what it owns | Open flags |
|---|---|---|---|
| {{repo-name}} | {{/absolute/path/to/repo}} | {{what this repo is canonical for}} | {{any known issue}} |
| {{repo-name}} | {{/absolute/path/to/repo}} | {{...}} | {{...}} |

## Key subtrees (verbal name → path)

One row per directory you refer to by a nickname. This is what lets "put it in the templates folder"
resolve without you restating the path.

| Verbal name | Absolute path | Notes |
|---|---|---|
| {{"templates folder"}} | {{/absolute/path}} | {{...}} |
| {{"task system"}} | {{/absolute/path}} | {{...}} |
| {{...}} | {{...}} | {{...}} |

## Open cross-cutting flags

System-wide issues that affect multiple repos (so the agent does not rediscover them each session).

- {{Any known cross-repo gotcha. Delete this section if none.}}
