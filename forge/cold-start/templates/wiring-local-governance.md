<!-- release: core -->
# Wiring local governance: how your files actually get loaded

Templates only help if the agent actually reads them. This is the part most setups miss: putting an
`AGENTS.md` deep in a tree and assuming Claude Code picks it up. It does not. Here is what loads
automatically, what does not, and how to wire the rest.

## What loads on its own

**`CLAUDE.md`, walking up the tree.** When Claude Code runs in a directory, it reads `CLAUDE.md` from
that directory and every directory above it up to your home. Each one is a one-line load shim. Its
complete body is `@AGENTS.md`, which imports the sibling instruction source.

## What does NOT load on its own

**A bare `AGENTS.md`.** Claude Code keys off `CLAUDE.md`, not `AGENTS.md`. A subtree `AGENTS.md` sitting
on its own is silently ignored by Claude Code (other tools like Cursor and Codex do read it, which is
why it is still the right home for your conventions). The fix is to pair it.

## The pairing: CLAUDE.md imports AGENTS.md

Put a one-line `CLAUDE.md` next to your `AGENTS.md` that imports it. The shim's complete body is:

```markdown
@AGENTS.md
```

The `@AGENTS.md` line is an import: Claude Code pulls that file into context when it loads the
`CLAUDE.md`. Because the `CLAUDE.md` loads by walk-up, and it imports the `AGENTS.md`, your governance
now loads deterministically. This is stronger than a prose pointer like "see AGENTS.md," which only
works if the agent chooses to go read it. The `@import` makes it automatic.

Do not add provenance, routing pointers, or instructions below that line. Put all of that content in
the sibling `AGENTS.md`. This keeps one instruction source and prevents drift.

## Loading your routing map globally

Your top-level routing map (the repo-and-tree map) is most useful when it is easy to discover. Add a
plain-path pointer with a short trigger description to your global `~/.claude/AGENTS.md`:

```markdown
Routing map, load when resolving an informal project or folder name: `/absolute/path/to/your/routing-map.md`
```

Now verbal references ("the templates folder," "the X project") can resolve through the map without
you restating paths each session. The trigger tells the agent when to read it without loading the full
map into every session.

## Monorepo inheritance

In a monorepo, a subtree should load its own `AGENTS.md` and its parent's. Declare the parent in the
subtree's `AGENTS.md` with an `Inherits from` table (see the AGENTS.md template) and pair the subtree
with its own one-line `CLAUDE.md` that imports the local `AGENTS.md`. An agent working in the subtree
then has both the local and the inherited conventions in context.

## The checklist

- [ ] Every global, project, or subtree instruction body lives in `AGENTS.md`.
- [ ] Every `AGENTS.md` that Claude must load has a sibling `CLAUDE.md` whose complete body is `@AGENTS.md`.
- [ ] Your global `~/.claude/AGENTS.md` points to your routing map and states when to load it.
- [ ] Monorepo subtrees declare their parent in an `Inherits from` table.
- [ ] No imported file is large enough to be worth trimming (imports cost tokens every session).
