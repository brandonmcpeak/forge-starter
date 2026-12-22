<!-- release: core -->

# The Forge starter kit

Everything a person needs to go from a blank Claude to one that knows them, and gets better when they correct it. The same
kit also merges into a setup someone already has. Either way: nothing of theirs is overwritten, and one sentence undoes it.

## Two ways in

1. **A new person: say "set me up".** Setup puts the starter in, asks eight plain questions, writes a short page about them
   and a map of their folders, then fixes one real annoyance with them. No terminal, no Git, no blanks to fill in.
   → `skills/forge-intake/SKILL.md`
2. **Someone with a big setup of their own.** Forge looks at what they run, recommends what they lack, and adds only what
   they approve. → `skills/forge-intake/references/existing-setup.md`, or `templates/which-pieces-to-adopt.md` to read
   instead of run.

## The loop

Work → "log that" → "fix it" → a better rule in every new chat.

## What is in the kit

| Path | What it is |
|---|---|
| `skills/forge-intake/` | Setup, the finish page, undo, and "what can you do?". Its `scripts/starter.sh` (Mac) and `starter.ps1` (Windows) do the adding and removing |
| `skills/forge-aiops/` | The problem log: "log that" |
| `skills/fix-this/` | Turns a logged problem into a standing rule: "fix it" |
| `skills/handoff/` | "Leave a note for next time", and a fuller handoff for bigger work |
| `skills/visual-decision-surface/` | How to put a choice in front of a person: a quick question, a widget or a page |
| `always-on/` | The one short note that loads in every chat and connects plain phrases to the right piece |
| `home-base/` | The pages the My Claude folder starts with |
| `rules-conditional/` | The eight house rules. The starter turns each one into a skill that loads when its moment comes |
| `memory/` | Working notes, how they fit with Claude's own memory, and an optional recall hook |
| `templates/` | Instructions for one project, a routing map, a knowledge map, and the read-it-yourself checklist |
| `hooks/`, `services/` | Clickable file links, and one-click links into Obsidian. Optional; both need Node |

## Whose files are whose

- **The starter's:** `~/.claude/skills/forge-starter/` and `~/.claude/rules/forge-starter.md`. An update replaces them. Undo
  removes them. A file of the person's found in there is moved into My Claude first.
- **The record:** `~/.claude/forge-starter/`, how things were before. An update adds to it. Undo keeps it, and says where it is.
- **The person's:** `~/.claude/rules/my-claude/`, their My Claude folder, and Claude's memory of it. An update never touches
  them. Undo always keeps them. No script and no Claude deletes them, not even when asked: the person drags those folders to
  the Trash (on Windows, the Recycle Bin) themselves.
- **Everything else** in `~/.claude` is left alone.

## The eight house rules

- `git-commit-policy` - how careful to be when saving versions of a project.
- `defense-in-depth` - which instruction wins when two disagree, and what kind of fix holds best.
- `asking-questions-and-decisions` - when to ask, when to act, and how to put a choice to someone.
- `surfaced-flags-must-terminate` - a problem that is noticed gets handled, never just mentioned.
- `provable-done` - "done" means checked.
- `checkpoint-discipline` - on long work, stop at good points and show the evidence.
- `claude-md-as-glue` - instructions live in `AGENTS.md`; every sibling `CLAUDE.md` is exactly `@AGENTS.md`.
- `file-references` - file links in chat that open. The pair to the `link-hint` hook.
