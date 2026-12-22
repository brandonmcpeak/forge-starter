# release: core
# How to derive your routing map

The routing-map template (`routing-map.template.md`) is blank because your repos cannot be copied from
anyone else's. This is the flow to fill it. The agent can run most of it for you.

## Step 1 - enumerate your repos

Find every git repo under your main work root(s):

```bash
# Replace WORK_ROOT with your top-level directory.
find "$WORK_ROOT" -type d -name .git -prune 2>/dev/null | sed 's,/.git$,,'
```

Each result is a repo. Drop a row in the **Repository map** for each, with its absolute path.

## Step 2 - name what each repo owns

For each repo, answer one question: *what is this the source of truth for?* That is the "authority"
column. If you cannot answer it, the repo may not need a routing-map row yet. Read the repo's README or
top-level `AGENTS.md` if you are not sure.

## Step 3 - capture verbal nicknames

List the directories you refer to by a nickname in conversation ("the templates folder", "the task
system", "the site repo"). Each one gets a row in **Key subtrees** mapping the nickname to its absolute
path. This is the highest-value part: it is what stops the agent re-deriving a path every turn or
inventing a wrong one.

## Step 4 - note open cross-cutting flags

Anything that affects multiple repos and that you keep re-explaining (a naming quirk, a path hazard, a
known-broken integration) goes in **Open cross-cutting flags** once, so it is loaded instead of
rediscovered.

## Step 5 - wire it in

Point your `AGENTS.md` "Canonical paths and routing" section at the filled routing map. Add an
observable trigger so the agent reads it when it needs to resolve a path.

## Why this is what makes fuzzy prompting work

The map is the lookup table behind loose, natural references. When you say "work on the X" or "run the
Y plan," the agent resolves the nickname through this map to an exact path instead of guessing. The
verbal-nickname rows (Step 3) are what let heavy voice-to-text and approximate phrasing land on the
right file. With no map, there is no reliable fuzzy resolution and the agent is left guessing paths.
Pair the map with a trigger plus plain-path pointer in `AGENTS.md` (see
`wiring-local-governance.md`) so it loads only when needed.

## Keep it small

A routing map is not a directory dump. Include only:
- repos you actually work in,
- nicknames you actually use,
- flags you actually keep re-explaining.

Everything else is noise that costs tokens. Prune aggressively.
