# Forge starter

**Teach Claude how you like things, in about 30 minutes, by answering a few questions.**

At the end, Claude knows who you are, how you like your answers, and where your files are. After that, when Claude gets something wrong, say "fix it". Claude writes a rule, and you approve it. From then on, new chats follow that rule.

It is made for people who use the Claude app and don't code.

## Start

You need the [Claude app](https://claude.com/download) on a Mac or a Windows PC, signed in with a paid plan.

1. Open the Claude app on your computer (not the website) and click **Code** at the top.
2. Look at the buttons by the box where you type. If one lets you choose where Claude works, choose **Local**. Then click the folder button and pick your **Downloads** folder.
3. One of the buttons under that box should say **Manual**, so that Claude asks you before each step. If it says something else, click it and choose Manual.
4. Paste this and press Enter:

```text
Set up the Forge starter for me. Download this file:
https://github.com/brandonmcpeak/forge-starter/releases/latest/download/Forge-Starter.zip
Unzip it into a new folder called "Forge Starter" in my Downloads folder.
Then open AGENTS.md in that folder and follow it.
Before you set anything up, tell me what will happen.
I don't use a terminal, so please do every step for me.
```

5. Click **Allow** when a box asks for permission. It asks about 15 times in all: to download the starter, to run the setup helper, and to save your notes. On Windows, a box may show the word Bypass. That lets this one helper run, and changes no Windows setting.

Claude first tells you what will happen, then asks its questions. You can skip any of them. If you stop halfway, open the same folder again later and say "finish setup".

**Would you rather download it yourself?** Get [the zip](https://github.com/brandonmcpeak/forge-starter/releases/latest/download/Forge-Starter.zip), unzip it, and open `START HERE.html`.

## Changed your mind?

Say **"undo Forge"** in any chat in the Code tab. It removes the starter and keeps everything you wrote. Claude then tells you where your notes are, so you can drag them to the Trash yourself if you want them gone too.

## What it puts on your computer

| Where | What |
|---|---|
| `My Claude`, in your Documents folder | Your notes, and a list of the problems you asked Claude to fix |
| `.claude/rules/my-claude`, in your home folder | What Claude knows about you, and the rules you approved |
| `.claude/rules/forge-starter.md` | A short note that tells Claude the starter is there |
| `.claude/skills/forge-starter` | The starter itself |
| `.claude/forge-starter` | A small record of how things were before, for the undo |

It leaves your own `CLAUDE.md`, `settings.json`, skills and rules as they are. It adds nothing that runs by itself.

One script puts these in and takes them out again. It does not use the internet. You can read it first: [the one for a Mac](forge/cold-start/skills/forge-intake/scripts/starter.sh), [the one for Windows](forge/cold-start/skills/forge-intake/scripts/starter.ps1). The starter sends your notes nowhere. What you type in a chat goes to Claude, as always.

## Where it works

| Where | Does it work? |
|---|---|
| Claude Code on a Mac | Yes. Tested from this page to undo, with made-up test people. |
| Claude Code on Windows | It should. The script is tested on a Windows machine, but not yet with Claude running it. If something goes wrong, please [open an issue](https://github.com/brandonmcpeak/forge-starter/issues). |
| ChatGPT Codex | Not yet. When tried, Codex downloads the folder, says that the starter is for Claude Code, and stops. |
| Claude on your phone, on the web, or in Cowork | No. It works only in the Code tab, on the computer where you set it up. |

## If you build things with Claude Code

The starter also carries the rest of Forge: skills for making your own skills, rules and hooks, and for testing them. Start with [forge/README.md](forge/README.md).

## Credits and license

MIT License. Forge began as a copy of [skill-forge](https://github.com/AgriciDaniel/skill-forge) by Daniel Agrici, and it uses ideas and parts from other open projects. They are all named in [forge/UPSTREAM.md](forge/UPSTREAM.md).
