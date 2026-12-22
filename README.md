# Forge starter

**Teach your AI how you like things, in about 30 minutes, by answering a few questions.**

At the end, your AI knows who you are, how you like your answers, and what it must always ask you first. After that, when it gets something wrong, say "fix it". It writes a rule, and you approve it. From then on, new chats follow that rule.

It also comes with a few jobs it already knows how to do, such as planning your week, looking something up, or writing a message that sounds like you.

What it learns about you is plain text, in a folder called My AI. The text is yours, and no app owns it, so the AI you use at home and the one you use at work can follow the same words.

You don't need to know any code.

## Start

This is the message to paste into your AI. First look below for your app: it says where to paste it.

```text
Set up the Forge starter for me. Read this page and follow it:
https://raw.githubusercontent.com/brandonmcpeak/forge-starter/main/Forge-Starter.md
Before you set anything up, tell me what will happen.
I don't use a terminal, so please do every step for me.
```

It first tells you what will happen, then asks its questions. You can skip any of them.

**If your AI can't open links,** download [this one file](https://github.com/brandonmcpeak/forge-starter/releases/latest/download/Forge-Starter.md), drop it into a chat, and type "set me up".

### In the Claude app

The Claude app can do the most, because it can work with the files on your computer. You need the [app](https://claude.com/download) on a Mac or a Windows PC (not the website), and a paid plan.

1. Click **Code** at the top.
2. Look at the buttons by the box where you type. If one lets you choose where Claude works, choose **Local**. Then click the folder button and pick your **Downloads** folder. The starter gets unzipped there.
3. One of the buttons under that box should say **Manual**, so that Claude asks you before each step. If it says something else, click it and choose Manual.
4. Paste the message above.
5. Click **Allow** when a box asks for permission. It asks 10 to 25 times in all: to download the starter from this page, to run the setup helper, and to save your notes. On Windows, a box may show the word Bypass. That lets this one helper run, and changes no Windows setting.

If you stop halfway, open the same folder again later and say "finish setup".

### In ChatGPT's Codex, or Google Antigravity

These work with the files on your computer too. Pick your **Downloads** folder as the folder they work in, paste the message in a new chat, and say yes when they ask for permission.

### In Microsoft Copilot, or in a normal chat with Claude, ChatGPT or Gemini

Open a new chat and paste the message. Nothing gets installed. Your AI asks the same questions, writes the My AI text with you, and tells you where to paste it in the app's settings.

Copilot Cowork can also keep [this one file](https://github.com/brandonmcpeak/forge-starter/releases/latest/download/Forge-Starter.md) as a skill, and Claude can keep [this zip](https://github.com/brandonmcpeak/forge-starter/releases/latest/download/Forge-Starter-Claude-skill.zip), without unzipping it. Then "fix it" works in every new chat. Your AI tells you where to add it. In the other apps, drop the file into a chat when you want to use those words.

If it is your work account, leave private things out, and follow your company's rules for AI.

## What you can say afterwards

| Say | You get |
|---|---|
| "Log that" | The mistake is written down, so it is not lost |
| "Fix it" | A rule that new chats follow |
| "Leave a note for next time" | The next chat starts where this one stopped |
| "Make me a skill that..." | A job you explain again and again becomes something you only have to name |
| "Plan this with me" | One question at a time, then a plan on one page |
| "Make it sound like me" | It learns how you write from a few of your own messages, and drafts like that. You send it yourself |
| "Look it up" | An answer with a link for each fact, and what it could not find |
| "Plan my week" | What has to happen, what can wait, and a small first step |
| "I just had a call" | What was decided, who does what, and a follow-up message |
| "I use another AI too" | That one gets the same words and rules |

"Make me a skill" is what Forge was built for.

## Where it works

| Where | Does it work? |
|---|---|
| The Claude app's Code button (Claude Code), on a Mac | Yes. Tested from this page to undo, with made-up test people. The tests ran Claude Code itself, not the app's own screens. |
| ChatGPT Codex and Google Antigravity, on a Mac | Yes. Tested from this page to undo, with their command-line tools and a made-up person who gave all the answers at once. |
| Any of these on Windows | It should. The scripts passed their tests on a Windows machine. No AI has run them there yet. |
| Cursor | It should. You also paste a few lines into its settings. Not tried yet. |
| Microsoft Copilot, Claude in a chat or in Cowork, ChatGPT in a browser, Gemini | It should. The setup talk is tested with an AI that can't touch the computer, but not inside these apps. |

The everyday jobs, such as "plan my week", are the newest part. Each one was tried with Claude Code and with Codex, and with an AI that can't touch the computer.

If something goes wrong, please [open an issue](https://github.com/brandonmcpeak/forge-starter/issues).

## Changed your mind?

Say **"undo Forge"**. It removes the starter and keeps everything you wrote. Your AI asks whether your AI tools should keep following your words. If not, it takes its lines out too. It then tells you where your notes are, so you can drag them to the Trash yourself if you want them gone too. Where nothing was installed, it tells you which text to take out of the settings.

## What it puts on your computer

| Where | What |
|---|---|
| `My AI`, in your Documents folder | Your own words and rules, your notes, and a list of the problems you asked to fix |
| `.claude/skills/forge-starter`, in your home folder | The starter itself. It goes there also when you use another tool |
| `.claude/rules/forge-starter.md` | A short note that tells Claude the starter is there |
| `.claude/rules/my-claude/my-ai.md` | A few lines that point Claude to your My AI file |
| `.codex/AGENTS.md` and `.gemini/AGENTS.md` | The same few lines for Codex and Antigravity, only if you say you use them |
| `.claude/forge-starter` | A small record of how things were before, for the undo |

If you already have a `.codex/AGENTS.md` or `.gemini/AGENTS.md`, your own text in it stays as it is. The starter leaves your own `CLAUDE.md`, `settings.json`, skills and rules alone. It turns on nothing that runs by itself.

Two small scripts put these in and take them out again. They do not use the internet. You can read them first: for a Mac, [starter.sh](forge/cold-start/skills/forge-intake/scripts/starter.sh) and [connect.sh](forge/cold-start/skills/forge-intake/scripts/connect.sh); for Windows, [starter.ps1](forge/cold-start/skills/forge-intake/scripts/starter.ps1) and [connect.ps1](forge/cold-start/skills/forge-intake/scripts/connect.ps1). The starter sends your notes nowhere. What you type in a chat goes to the AI you type it in, as always.

**Would you rather download it yourself?** Get [the zip](https://github.com/brandonmcpeak/forge-starter/releases/latest/download/Forge-Starter.zip), unzip it, and open `START HERE.html`.

## If you build things

The starter carries the rest of Forge: skills for making your own skills, rules and hooks, and for testing them. Start with [forge/README.md](forge/README.md).

## Credits and license

MIT License. Forge began as a copy of [skill-forge](https://github.com/AgriciDaniel/skill-forge) by Daniel Agrici, and it uses ideas and parts from other open projects. They are all named in [forge/UPSTREAM.md](forge/UPSTREAM.md).
