<!-- release: core -->
# The memory system: two stores, one habit

Most agent setups lose everything between sessions. This is the piece that fixes that. It is two
small stores plus one habit, and it is deliberately simple so you actually keep it up.

> **Set up by the Forge starter?** You already have both, with nothing to copy. The short-term store is `Working notes.md`
> in your My Claude folder. The long-term store is Claude's own memory: say "remember that...". The rest of this page
> explains how they work, and how to add them to another project.

## The two stores

**Short-term: `WORKING-CONTEXT.md`** is the sprint scratchpad. What you are working on right now,
what you decided this week, what you already tried that did not work. It changes often. It is meant to
be read at the top of every session and rewritten as the work moves. One per project (or per subtree),
kept short on purpose.

**Long-term: Claude Code's own memory** is the pattern library. Claude Code keeps it for each project, in
`~/.claude/projects/<project>/memory/`: one file per durable fact, indexed by a `MEMORY.md` that it loads by itself.
**Use that one. Do not make a second `memory/` folder beside it:** two stores drift apart, and only one is read.
These are the things that stay true across many sessions: who you are, a preference you stated, a
project decision with lasting weight, a system gotcha worth not relearning. Typed, so the agent knows
what kind of thing each one is.

They are **two parallel stores, not a pipeline.** Short-term is this week; long-term is forever. There
is no automatic conveyor that promotes one to the other, and that is on purpose: trying to auto-graduate
sprint notes into permanent memory is how memory stores fill with noise. You (or the agent, on your
nod) decide when something has earned a permanent file. Keep that honest and the system stays clean.

## The four memory types

Every long-term entry is one of these. The type tells the agent how to read it.

| Type | What it is | Body shape |
|---|---|---|
| `user` | Who you are: role, context, the facts that change how the agent should behave | plain statement |
| `feedback` | A correction or preference you gave, captured so it sticks | fact, then **Why**, then **How to apply** |
| `project` | A project decision or state with cross-session weight | fact, then **Why**, then **How to apply** |
| `reference` | A pointer to an external resource or a system gotcha | name it, say what it is for, say when it applies |

`feedback` and `project` entries carry **Why** and **How to apply** lines so a future session knows
not just the rule but when it fires. That is the difference between a note and a usable memory.

## The one habit (formation)

A fact becomes a long-term memory when it is durable and you will want it again. Two reliable triggers:

1. **You state a preference or correction.** Capture it the first time, do not wait for it to recur.
2. **A pattern shows up two or three times.** Now it is worth a file.

This trigger is a judgment call, not an automated detector. The agent should notice and propose;
you confirm. Before writing a new entry, check `MEMORY.md` for one that already covers it and update
that instead of adding a duplicate. If something turns out wrong, delete it: a wrong memory is worse
than none.

What does NOT belong in memory: anything the code or git history already records, anything that only
matters to one conversation, and raw event logs. Memory is for interpreted patterns, what things mean,
not a transcript of what happened.

## Getting it back (recall)

`WORKING-CONTEXT.md` is small enough to read at the start of any session, so the cheapest version of
recall is a habit: open it first. For automatic recall, `session-recall-hook.template.js` is an
optional SessionStart hook that finds the nearest `WORKING-CONTEXT.md` walking up from your working
directory and injects it, plus a one-line pointer to where `MEMORY.md` lives. It is opt-in because the
rest of this system works without any hook at all; add it when you want the load to be automatic.
Adapt it with `/forge build --layer hook` if you want to change what it injects.

## Files in this folder

- `WORKING-CONTEXT.md.template`: the short-term store. Copy to your project root, fill it, read it
  first each session.
- `memory-entry.template.md`: the shape of one durable fact, for tidying what Claude's memory holds.
- `MEMORY.md.template`: the index. Only for a tool that has no memory of its own. In Claude Code, leave it.
- `session-recall-hook.template.js`: optional auto-recall on session start. It needs Node. Without Node, one line in the
  project's `AGENTS.md` does the same job: "Read `WORKING-CONTEXT.md` at the start of every chat."

## What to fine-tune (this is a starting model, not a finished one)

Ship this as-is, then adjust the parts that are genuinely yours: how often you rewrite
`WORKING-CONTEXT.md`, how aggressive the formation trigger is, and whether you want the recall hook at
all. The two-store split and the four types are the load-bearing parts; the cadence around them is
yours to tune.
