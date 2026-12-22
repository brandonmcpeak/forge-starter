---
release: core
name: forge-intake
description: "The front door of Forge: sets it up, shows what it added, undoes it, and shows what else it can do. Use for \"set me up\", \"finish setup\", \"what did you add?\", \"undo Forge\", \"undo Forge and delete my words\", \"what can you do?\"."
target: claude-code
allowed-tools:
  - Read
  - Glob
  - Grep
  - AskUserQuestion
metadata:
  version: 2.0.0
---

# Forge setup

**Forge folder:** three folders up from this file. A path below that starts with `forge/` or `cold-start/` is inside it.

## Which path

| They want | Do this |
|---|---|
| "Set me up", "set up Forge", "finish setup" | **Day one**, below. Run the helper's `status` first: if some of it is already done, say so and start at the first step that is not. |
| "What did you add?" | Run the helper's `finish` and show the page. |
| "Undo Forge", also with "and delete my words" | **Undo**, below. |
| "What can you do?", "what else is there?" | `references/tour.md` |
| They already run a big setup of their own and want Forge merged into it | `references/existing-setup.md` |

## How to talk

They may never have used a terminal. They came for help with their week, not for a tool.

- One step at a time. Short messages, everyday words. Never say: terminal, shell, script, Git, repo, commit, path, frontmatter, hook, plugin, config.
- Never ask them to type a command, install anything, or fill in a blank. You do it.
- Every question can be skipped. "Skip" is a full answer: move on, and do not ask again.
- Save their words only after they have seen the draft and said yes.
- The app asks permission before it changes a file. Say so before the first one: "A box will pop up asking if I may do this. Click Allow." If they click Deny, that is a no: ask what they would like instead.
- If something fails, say what happened in one sentence and what you will do next. Never show them an error message.

## The helper

One small script does the adding and removing, so it is the same every time. It is in this skill's `scripts` folder.
Give its full path, in quotes.

| Computer | Run |
|---|---|
| Mac | `sh "<this skill's folder>/scripts/starter.sh" install` |
| Windows | `powershell -NoProfile -ExecutionPolicy Bypass -File "<this skill's folder>\scripts\starter.ps1" install` |

Its words: `install`, `status`, `finish`, `undo`. What it says, and what you do:

- `STOPPED:` says why it stopped and whether anything changed. Tell them in plain words. If a file is open or locked, or
  Claude may not look into a folder, it says how to fix that: help them do it, then run the same word again. If it may
  have stopped part way, run `status`, then the same word once more.
- `PART OF AN INSTALL IS HERE`: `install` finishes it and `undo` clears it.
- It moved or copied something into My Claude: tell them where. That was a file they added or changed.
- `LEFT ALONE`: it was not sure that something is ours. Say where it is and that you did not touch it.
- `NOT FROM THE ZIP`: a file of theirs in the folder they downloaded. It is still there. See step 7.
- The record is damaged or gone: `undo` still works. After it, setup can start fresh.
- `ANOTHER FORGE IS HERE`: this is not a new person's computer. Do not install. Follow `references/existing-setup.md`.
- `MY CLAUDE IS NOT WHERE IT WAS`, or `COULD BE IT, OR A COPY THEY MADE`: only they can tell, so ask, with each full path:
  "Is this your My Claude folder, moved here? Or a copy you made?" Never decide this yourself, not even when there is only
  one. If it is the one they use, add `--my-claude "<full path>"` to the word you run. If it is a copy, leave it alone. If
  their folder is gone and they want a new one, run `install --new-my-claude`.

Do not run Python, Node or Git at any point in setup.

## Day one

About 30 minutes. They can stop at any step and say "finish setup" later.

**0. Say hello, before you run anything.** Skip this if you already did. Three or four sentences: what they will have at
the end (a Claude that knows them, knows where their things are, and gets better when they correct it), how long it takes,
that they can skip any question, that saying "undo Forge" removes the starter and keeps their words, and that a box may ask
for permission, about a dozen times in all: to run the setup helper, to look for their folders, to save their notes. That is
normal, it is not stuck, and they can click Allow each time. On Windows, add that some boxes have the word Bypass in them: that
lets this one helper run, and changes no Windows setting. Then go straight to step 1.

**1. Put the starter in.** Run `install`. Say one line: it is in, and their folder is called "My Claude" (say where it is).
If it lists files from their own Claude setup, read those now. Say you will not change them, and do not ask again about
anything they already answer.

**2. One real question.** Ask for something real from their week, asked the way they would normally ask it. Answer it as
well as you can with what you know now. Keep the question and your answer: step 5 uses both. If the answer is a file, such
as a letter, save it in My Claude. Never save their work in the folder this chat is open in: they throw that one away.

**3. Eight questions.** Two short rounds.

Round one, on one screen with the question tool (AskUserQuestion). Each has an "Other" box for their own words:

1. What do you want help with most? (choose any: writing and messages / planning and decisions / looking things up / files and paperwork)
2. How long should my answers be? (short, then more if I ask / medium / full detail)
3. When I am not sure what you mean? (make a good guess and tell me / ask me first)
4. What annoys you most about AI? (it goes on too long / it sounds fake / it makes things up / it does things I did not ask for)

Round two, in one chat message they can answer in any order, in one go. Do not number them:

- What should I call you, and what fills your days?
- Who or what comes up a lot, that I should know by name? (people, places, a team, a project)
- Which folders on this computer matter to you? Just the names, like "taxes" or "house photos".
- What should I never do without asking you first?

If the question tool is missing, ask round one in chat the same way.

**4. Draft, show, save.** Look for each folder they named (their home, Documents, Desktop, Downloads and Pictures
folders, two levels deep). On Windows, ask the computer where Documents, Desktop and Pictures really are, because OneDrive
often moves them: `[Environment]::GetFolderPath('MyDocuments')`, `'Desktop'`, `'MyPictures'`. On a Mac, say first that the
computer may ask whether Claude may use each of those folders, and that you only look at folder names there. If they say
no to one, go on without it. If you find two that fit, ask which. If you find none, leave it out and say so. Then show both drafts in chat, in full:

- **About me:** `~/.claude/rules/my-claude/about-me.md`. Under 200 words, as direct instructions to Claude, using only
  what they told you. Headings: Who I am, How I like answers, Always ask me first, Names to know. Leave out a heading
  with nothing under it.
- **Folder map:** `~/.claude/rules/my-claude/folder-map.md`. One line on top: "When I name one of these, this is the
  folder I mean." Then a table with two columns, `Nickname` and `Folder`, with the full path. Always include "My Claude".
  If they named no folder, that is the only row.

If one of these two files is there already, from an earlier setup or their own, it is kept. Never write over it or start it
again. Read it first, show what it says now next to what you would add or change, and change only what they say yes to.

Ask: "Save these?" Change what they want changed, show the new wording, then write the two files. If their change is
really a correction of how you work, leave it out of these files and say you will use it in step 6. If they answered
nothing at all, skip About me and save only the map.

**5. The same question again.** Answer the question from step 2 again, following what you just saved. Show the two
answers side by side: "Before" and "Now that I know you". Name the one or two things that changed, and be honest if the
difference is small.

**6. Fix one annoyance.** If they already corrected you in this chat, use that and do not ask again. Otherwise ask what you
got wrong, today or before. If nothing comes to mind, use what they said annoys them most about AI. Then show
them the two phrases that make this work, and let them say each one:

- "Log that": follow `../forge-aiops/SKILL.md`.
- "Fix it": follow `../fix-this/SKILL.md`.

**7. The finish page.** Run `finish`. Then, in chat, in this order and in your own short words:

- **What was added:** their words (name the two files, their rule and the My Claude folder) and the starter itself.
- **How to undo it:** say "undo Forge" any time. It removes the starter. It keeps their words, and a small record of how
  things were before.
- **What to try next:** start a new chat, because this one started before Forge was in. In the Code tab, open the "My
  Claude" folder, and ask for the thing they fixed, to see the new rule work. Their rules count in every new chat in the
  Code tab on this computer, not in chats on their phone or in Cowork. Then one more phrase that fits them, from
  `references/tour.md`.

Open the My Claude folder on their screen (Mac: `open "<folder>"`; Windows: `explorer "<folder>"`). The page is also
saved there as "What Forge added".

The last lines of `finish` are for you, about the folder they downloaded. Do not show them:

- `CAN BE DELETED`: tell them they can delete that folder once they close this chat.
- `DO NOT DELETE YET`: the files listed under it are theirs, or were changed since. Name them, offer to move each one into
  My Claude, and run `finish` again. Say the folder can go only when the line says so.
- No such line, or `COULD NOT LOOK`: say nothing about deleting it.

Setup is done only when that page exists and you have said all three parts.

## Undo

1. Run `status`. In two or three sentences, say what goes (the starter) and what stays (their words, which Claude keeps
   following). If it lists things made since then, say those stay too, and name them. If a file is listed under DIFFERENT
   NOW, look at what changed. If Forge made the change, such as an automatic step, say so and offer to put the original
   back: `--put-back "<full path>"`. Any other change to that file since then goes too.
2. Ask once: remove the starter and keep my words / leave everything as it is.
3. Run `undo`. Tell them it is out, and that new chats no longer have the Forge phrases. Then tell them every line under
   `TELL THEM`, with the full name of each folder. If it says `ALSO KEPT` or `LEFT AS THEY ARE NOW`, name those as well.
4. If they want their words gone too, they do that part themselves. You never delete them, and never offer to: not the
   folders, not one file out of them, and not when they ask again. Say it kindly: "I never delete what you wrote. You can do
   it in a few seconds: drag these folders to the Trash." (On Windows, the Recycle Bin.) Some of those folders are hard to
   find, so open the place on their screen. Mac: `open -R "<full path>"`. Windows: `explorer "<the folder it is in>"`. Then
   say three things: if this chat is open in My Claude, close it first; if iCloud or OneDrive copies their Documents, the
   folder goes from their other computers too; and their chats stay, because the Claude app keeps those.

## Rules that hold throughout

- Never delete their words, their rules or the small record of how things were before, and never offer to. They can drag those
  folders to the Trash or the Recycle Bin themselves. (Taking one rule out of a file is `../fix-this/SKILL.md`. The file stays.)
- Their existing files are theirs. Never edit their `CLAUDE.md`, `AGENTS.md`, `settings.json`, skills or rules in setup.
- Ours and theirs stay apart: the starter replaces its own files on an update, and never touches `my-claude` or My Claude.
- If a piece you are about to save holds a password, a card number or an ID number, leave it out and say why.
