---
release: core
---
# What Forge can do

For "what can you do?" and "what else is there?". Do not read out the whole list. Ask what they are working on, or use
what you know, and offer the two or three rows that fit. Show each as "say this" and "you get this". Offer the rest if
they want it. When one interests them, do it with them right then.

## Every day

| Say | You get | Runs |
|---|---|---|
| "Log that" | A problem written down in a sentence, so it is not lost | `forge-aiops` |
| "Fix it" | A standing rule that new chats follow | `fix-this` |
| "What's in my problem log?" | Everything logged, and what is still open | `forge-aiops` |
| "Leave a note for next time" | A note the next chat picks up from | `handoff` |
| "Remember that..." | A lasting fact, kept in Claude's own memory | built in |
| "Update my working notes" | One page on what is going on now | `Working notes.md` in My AI |
| "Add ... to my folder map" | Each AI tool of theirs finds that folder by its nickname | `AGENTS.md` in My AI |
| "I use another AI too" | That AI follows the same words and rules: Codex, Antigravity, Cursor, Copilot, Claude in a chat | `references/ai-tools.md` |
| "Show me the choices" | A page of options to click through, for a decision with several parts | `visual-decision-surface` |

## For the week

| Say | You get | Runs |
|---|---|---|
| "Plan this with me" | One question at a time, my pick for each, and a one-page plan at the end | `plan-with-me` |
| "Help me decide" | The real choices side by side, and which one I would take | `plan-with-me` |
| "Look it up" | An answer from the web, with a link for each fact, and what I could not find | `look-it-up` |
| "Make it sound like me" | I learn how you write from a few of your own messages, and draft like that | `sound-like-me` |
| "Plan my day", "plan my week" | What has to happen, what can wait, and a first step of ten minutes | `plan-my-week` |
| "I just had a call" | What was decided, who does what, and a follow-up message to send | `after-a-call` |
| "Show me more rules" | Ready-made rules to pick from | `references/rules-to-pick.md` |

## When they want something new

Forge has eleven commands, and a front desk (`forge`) that picks the right one. They never need the names: these phrases
reach them.

| Say | You get | Command |
|---|---|---|
| "I keep having to..." | The simplest thing that would fix it: a rule, a skill, a helper or an automatic step | `forge-triage` |
| "Plan it first" | A one-page plan to agree on before anything is made | `forge-plan` |
| "Make me a ..." | The thing itself, for example "make me a skill that turns my notes into a weekly update" | `forge-build` |
| "Check it" | A review of something Forge made, in plain words | `forge-review` |
| "It doesn't kick in", "make it better" | A repair of something they already have | `forge-evolve` |
| "Test it" | A few real tries, and what passed | `forge-eval` |
| "Is it getting better or worse?" | The same test, repeated and compared | `forge-benchmark` |
| "How is it doing over time?" | A simple record of how often it works | `forge-track` |
| "Make it work in ..." | A version of that skill for another AI app | `forge-convert` |
| "Let me share it" | A clean copy someone else can use, checked for private details | `forge-publish` |
| "Someone sent me this one" | What it does, what it would add to yours, and whether to take it | `forge-upstream-eval` |

## House rules

Eight ways of working that Claude picks up by itself when the moment comes. Nothing to turn on. If they want one of
them to hold in every chat, use "fix it" to write a short version as their own rule.

| Rule | In plain words |
|---|---|
| `asking-questions-and-decisions` | Ask only when it is really your call, and say what I would pick |
| `surfaced-flags-must-terminate` | If I spot a problem, I deal with it or ask. I never just mention it |
| `provable-done` | "Done" means I checked, not that I think so |
| `checkpoint-discipline` | On long jobs, I stop at good points and show what I have |
| `file-references` | When I name a file, you can click it |
| `defense-in-depth` | Which instruction wins when two disagree |
| `claude-md-as-glue` | Standing instructions live in one place |
| `git-commit-policy` | How careful to be when saving versions of a project |

## Extras

| Extra | Who it is for | How |
|---|---|---|
| Clickable file links | People who work with many files. Needs Node, a free developer tool; without it, the `file-references` rule does the same job | `cold-start/hooks/link-hint.js` |
| "Open it in Obsidian" | People who keep notes in the Obsidian app | Without Node, open the note for them: Mac `open "obsidian://open?path=<encoded full path>"`, Windows `Start-Process "obsidian://open?path=<encoded full path>"`. With Node, `cold-start/services/README.md` adds one-click links |
| Notes read at the start of every chat | People who work outside the My AI folder | `cold-start/memory/README.md`, "Getting it back" |
| A map of what they know and where it is filed | People with years of notes or research | `cold-start/templates/knowledge-map.template.md` |
| Instructions for one project | People with a folder that needs its own ways of working | `cold-start/templates/wiring-local-governance.md` |

If Node is not on this computer, never ask them to install it. Use the way without it.
