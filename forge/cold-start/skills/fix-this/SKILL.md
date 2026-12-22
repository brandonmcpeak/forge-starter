---
release: core
name: fix-this
description: >
  Turns a problem with how Claude behaves into a standing fix the person approves, usually one short rule that every new
  chat follows, in every AI tool they connected. Use when they say "fix it", "fix this", "never do that again", "make that a rule", "take that rule out",
  or want to work through the problem log. Not for fixing their documents, code or computer.
target: claude-code
allowed-tools: [Read, Glob, Grep, AskUserQuestion]
metadata:
  version: 1.0.0
---

# Fix this

A correction in one chat is gone in the next. This makes it stick.

## Steps

**1. Find the problem.** Something that just went wrong in this chat comes first. Otherwise read the open entries in the
problem log (`../forge-aiops/SKILL.md` says where it is). If there are several, ask which one, most seen first. If it is
not in the log yet, log it, without stopping to ask.

**2. Check what is already there.** Read their My AI file (`AGENTS.md` in the My AI folder), and in Claude Code also
`~/.claude/rules/**/*.md` and `~/.claude/CLAUDE.md`. If a rule already covers this, change that rule, in the file where it is. Never add a second one that says nearly the same thing. If two rules disagree, say so and settle
it with them now.

**3. Pick the smallest fix.**

| What is wrong | Fix |
|---|---|
| Claude did not know a fact about them | One line in their My AI file, under the heading where it belongs |
| Claude has a habit they do not like | A rule (step 4). This is most of them |
| They explain the same job every time | A skill. Hand over to `forge-build`, and say what you will make |
| A rule is there, and it still went wrong | First make the rule plainer. If that already failed once, an automatic check: hand over to `forge-build` for a hook that needs no script |
| It was a one-time slip | Nothing standing. Redo it right, close the entry, and say why no rule is needed |

**4. Draft it and show it.** Under 60 words:

- the rule itself, as a direct instruction that any AI can follow, so without the name of one tool in it
- when it applies, and when it does not
- one short example, only if the rule could be read two ways

Say it back in one plain sentence: "From now on, I will...". Then ask: save it, change it, or leave it.

**5. Save it on their yes.** The place is **the rule home**:

- Normally their My AI file: `AGENTS.md` in the My AI folder, under "My rules" (add that heading at the end if there is none). Every AI tool they connected reads it in each
  new chat. One bullet for one rule, next to a rule on the same subject if there is one. Take out "Nothing yet." when the first
  one goes in. Nothing else: no tags, no log, no links.
- No My AI folder: `~/.claude/rules/my-claude/<topic>.md`, where `<topic>` is one or two plain words. Claude Code loads
  everything there by itself.
- If `~/.claude/rules-conditional/` exists, this person has their own way of filing rules. Follow
  `forge/references/per-layer/build-rule.md` in the Forge folder instead.

**6. Do it right, now.** Redo the thing that went wrong, following the new rule, so they see the difference.

**7. Close the loop.** In the log entry, set `status: fixed`, and under "Fix" write the rule, the file it is in, and the
date. Then tell them:

- New chats follow it. A chat that was already open may not.
- If they pasted their words into an AI that lives in an account, such as Copilot or Claude in a chat, that copy is now one rule
  behind. Give them the new line in its own box, and say where it goes (`../forge-intake/references/ai-tools.md`).
- How to check: start a new chat and ask for the same kind of thing.
- How to take it back: "take that rule out".

## Taking a rule out

Find it, show it, and on their yes take just that rule out of the file. First copy its words into the log entry, so they can
have it back. Keep the rest of the file as it is. Set the log entry back to `open` with a line that says why.

## Keep it healthy

- If their My AI file holds more than about 900 words in all, every chat gets slower to follow it. Offer to merge
  rules that overlap, or to turn a long one into a skill that loads only when needed.
- Never write a rule that turns off a safety question the app asks, or that has Claude spend money, send messages or
  delete things without asking them first.
