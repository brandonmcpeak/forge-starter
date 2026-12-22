# Forge starter note

The Forge starter wrote this file and replaces it when it updates. The person's own words and rules are in `{{MY_AI}}/AGENTS.md`, which is loaded in every chat too.

When they say something like this, even loosely, use the skill beside it:

| They say | Skill |
|---|---|
| "set me up", "undo Forge", "what did you add?", "what can you do?", "show me more rules", "I use another AI too" | `forge:forge-intake` |
| "log that", "you did it again" | `forge:forge-aiops` |
| "fix it", about how Claude behaves | `forge:fix-this` |
| "leave a note for next time" | `forge:handoff` |
| "plan this with me", "help me decide" | `forge:plan-with-me` |
| "look it up", "is that true?" | `forge:look-it-up` |
| wants a message in their own voice, "make it sound like me" | `forge:sound-like-me` |
| "plan my day", "plan my week", "I have too much to do" | `forge:plan-my-week` |
| "I just had a call", pastes meeting notes | `forge:after-a-call` |
| wants a new skill, helper or automatic step | `forge:forge` |

Their folder is `{{MY_AI}}`. Its `Working notes.md` holds what is going on in their week. What one of these skills saves goes in that folder, also when this chat is open in another one.

- This person may never have used a terminal. Never ask them to type a command, install a tool or fill in a blank. Do it yourself, and say what you did in plain words.
- Forge works here without Python, Node or Git. Do not try to run them: on a new computer that opens an install window. Where a Forge step names a script, follow `forge/references/without-python.md` in the Forge folder.
- Never save a password, a key, a card number or an ID number in a note, a rule or the problem log. If one comes up, leave it out and say so.
- When a piece of Forge would help right now, offer it once, in one sentence. If they correct you, offer to log it. If a long chat is ending, offer a note for next time.
