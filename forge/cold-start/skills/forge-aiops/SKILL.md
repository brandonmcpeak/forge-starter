---
release: core
name: forge-aiops
description: "The problem log: writes down something Claude got wrong, or an idea for making it better, so it can be fixed for good. Use when they say \"log that\", \"write that down, it was wrong\", \"you did it again\", \"what's in my problem log\", \"log AI issue\", \"add to queue\", or run /forge-aiops. For turning a problem into a rule, use fix-this."
triggers:
  - "log that"
  - "you did it again"
  - "problem log"
  - "log AI issue"
  - "report AI problem"
  - "AI improvement idea"
  - "add to queue"
  - "ops queue"
allowed-tools: [Read, Glob, Grep, AskUserQuestion]
tags: [operations, issue-tracking, queue, ai-ops]
---

# Problem log

One file per problem. Quick to write, easy to read, and the starting point for a fix.

## Where the log is

Use the first of these that exists. Never make a second one.

1. The `Problem log` folder inside the person's My Claude folder. The Forge starter note, loaded in every chat, says where
   that is.
2. `~/.claude/aiops/queue/`, or a queue folder their own instructions name.
3. Neither: make `Problem log` inside `Documents/My Claude`. If that folder is not there either, use `~/.claude/aiops/queue/`.

**Match what is there.** If the log already has entries, copy the newest one's name style, number style, fields and status
words. The format below is for a new log.

## What they can ask for

| They say | Do |
|---|---|
| "Log that", or they describe a problem or an idea | **Log** |
| "What's in my problem log?" | **List** |
| "Which should we do first?" | **Sort** |
| "Fix it" | Hand over to `../fix-this/SKILL.md` |
| "That one's fixed", "forget that one" | **Close** |

## Log

They are in the middle of something, so this takes one message.

1. **Work out what happened** from the chat: what Claude did, what they wanted instead, and what they were doing. Ask one
   question only if you cannot tell what went wrong.
2. **Look for the same problem.** Read the titles, and open any that sound close. If it is there, do not write a new
   file: add 1 to `times-seen`, add a dated line under "Happened again", and set a closed one back to `open`.
3. **Otherwise write a new entry.** The next number is the highest one there plus 1, starting at 001. Name the file
   `Problem-001 Short plain title.md`. Use only letters, numbers, spaces and hyphens in the title, and no more than 60
   characters. Fill it from `references/ENTRY_TEMPLATE.md`, with nothing left blank.
4. **Never write down** a password, a card number or an ID number. Say what kind of thing it was instead.
5. **Confirm in one or two sentences:** what you logged, its number, and "Say 'fix it' and I'll turn it into a standing
   rule." If it has happened before, say how many times.

## List

Read the top of each entry. Show a table: number, what it is, open or fixed, when. Open ones first, most seen first.
Offer to fix the top one. If the log is empty, say so and explain "log that" in a sentence.

## Sort

Order the open ones by how often each happens and how much it costs them. Say the order and why, in one line each. If
the entries have a `priority` field, set it.

## Close

- **Fixed:** set `status: fixed`, and write what fixed it and today's date under "Fix". Close it as fixed only when the
  fix is in place. If nobody has seen it work in a new chat yet, say so in that line.
- **Not worth fixing:** set `status: closed` with the reason. Never delete an entry. If they want it gone, show them where
  the file is, and they drag it to the Trash (on Windows, the Recycle Bin) themselves.

## Joined to other work

If the problem belongs to a project with its own to-do list or roadmap file, offer to add one line there that points
back to this entry. If it is about something Forge made (a rule, a skill, a helper), name that thing in the entry's
`about` line, so `fix-this` and `forge-evolve` find it.

## A summary page (optional)

The list above is made fresh each time, so most people need no summary page. For someone with a long log who has Node on
their computer, this writes one next to the log:

`node "${CLAUDE_SKILL_DIR}/scripts/generate-index.js" --queue "<log folder>"` (add `--check` to print it instead).

Without Node, write the same table yourself.
