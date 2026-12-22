---
release: core
---
# The same words in every AI tool

Their words live in one plain file: `AGENTS.md` in My AI. No tool owns it. Each AI tool only needs a way to it. There are two kinds.

| Kind | Tools | What it needs |
|---|---|---|
| Runs on this computer | Claude Code, ChatGPT Codex, Google Antigravity, Cursor | A few lines that point to the file. You put them there |
| Lives in an account | Microsoft Copilot, Claude in a chat or in Cowork, ChatGPT in a browser, Gemini | A copy of the words, pasted into its settings. You write it, they paste it |

Claude Code was connected when the starter went in. Do one tool at a time, and only the ones they name.

## On this computer

Run the second small script, which sits beside the setup helper. Give its full path, in quotes.

| Computer | Run |
|---|---|
| Mac | `sh "<this skill's folder>/scripts/connect.sh" on codex` |
| Windows | `powershell -NoProfile -ExecutionPolicy Bypass -File "<this skill's folder>\scripts\connect.ps1" on codex` |

- Its words: `on` and `off` with `codex`, `antigravity` or `claude`, and `list`. `off all` takes every pointer out.
- **Codex** is also what the ChatGPT app for Mac and Windows uses for work on the computer. The browser and phone are the other kind.
- `NOT HERE`: that tool is not on this computer. Say so, and ask whether they use it in a browser or on another computer.
- `LEFT ALONE`: say which file, and that you did not touch it.
- `SAVED FIRST`: someone had written between Forge's own lines there. Find what they wrote in the file it names, show it, and offer to put
  it in `AGENTS.md` in My AI. Until then no AI follows it.
- **Cursor, or any other tool on this computer:** it has no file for this that we know of. Run `lines`, and give them that text in its
  own box. In Cursor it goes in **Customize**, then **Rules**. In another tool: its settings, under "rules" or "custom instructions".
- After each one, tell them: "Start a new chat there and ask what it knows about you." That is the test. If it knows nothing, look
  with `list`, and say honestly that it does not work there yet.

## In an account

It cannot read this computer, so it gets a copy.

Two names are easy to mix up, and each app has its own menus. "Copilot" is Copilot Chat or Copilot Cowork. "Cowork" is Microsoft's or
Claude's. Ask which one they have before you say where to paste. When they do not know, give them both places, with how to tell:
in Microsoft's Cowork there is a **Plugins** page.

1. **Write the copy.** Take their My AI file, and what is in `~/.claude/rules/my-claude/` if an older setup put words there. Leave out "In this folder" and "Where my things are", because that AI cannot open those
   folders. A rule that points to `How I write.md`: put what that file says there instead, in a short form, under `## How I write`. For a work account, also leave out what is private, and say what you left out. For a private account, leave out what
   belongs to work. Show it, and ask for their yes.
2. **Save it** in My AI as `For <app>.md`, and put it on their clipboard. Mac: `pbcopy < "<file>"`. Windows:
   `Get-Content -Raw -Encoding UTF8 "<file>" | Set-Clipboard`. Tell them it is ready to paste.
3. **Say where it goes,** one click at a time. The table in `../../../any-ai/Forge-Starter.md` has the place for each app, and the limit on
   how long it may be. Menus change: if they cannot find it, look it up in that app's own help pages.
4. **Give them the page too,** if that app has skills. With it, the phrases work there as well. For Copilot Cowork, copy
   `../../../any-ai/Forge-Starter.md` into My AI. For Claude, copy `../../../any-ai/Forge-Starter-Claude-skill.zip`: Claude takes a ZIP, and they
   upload it without unzipping it. Show the file on their screen, and say where it goes: the same table has the clicks.
5. **If it is on another computer,** such as the one at work: they need nothing from here. They give that AI this one line:
   "Set up the Forge starter for me: https://github.com/brandonmcpeak/forge-starter".

Tell them one thing: a copy does not update itself. After a new rule, they paste the new line there too. "Fix it" gives them that line.

## When they stop using one

On this computer: `off` with its name. In an account: say where the text is, and they take it out. Their My AI file stays as it is.
