---
release: core
name: handoff
description: Saves where a chat stopped, so the next one can pick it up. Use when they say "leave a note for next time", "save where we are", "pick up where we left off", "write a handoff", or run /handoff. Writes a HANDOFF note following the lite handoff convention, with a line to paste into the next chat.
triggers: ["/handoff", "leave a note for next time", "save where we are", "pick up where we left off", "write a handoff", "prepare handoff", "create handoff", "/forge handoff"]
---

# /handoff Skill

Scaffold a `HANDOFF_*.md` following `handoff-convention.md` (the lite convention shipped alongside this
skill). A handoff is how you move work to a fresh chat at a clean stop point - before context gets too
long for quality to hold, or when the next phase belongs in its own session.

## For someone who just wants to pick up later

When the Forge starter note is loaded, or the person works in a My Claude folder, do this instead of the steps below:

1. Write the note, with no questions, to the `Handoffs` folder in their My Claude folder (the starter note says where
   that is). Name it `YYYY-MM-DD Short plain title.md`. Same day, same subject: update that note instead.
2. Use four plain headings: **What this is about**, **Where it stands**, **What to do next** (one thing), and **Good to
   know** (what was decided, what did not work, and the full path of each file involved). Skip a heading with nothing under it.
3. Say it is saved, then give one line to paste into the next chat, in its own box:
   `Pick up from my note "<file name>".` In a chat opened in the My Claude folder, "pick up where we left off" is enough.

**Picking up:** read the newest note there (or the one they name), say in two sentences where things stand, and start on
"What to do next".

## Execution steps

1. **Assess** what the next chat will work on. Infer from context if possible. If not, ask one
   question: "What is the next task, and is it: trivial, standard coding, architecture / planning, a
   long autonomous run, or a frontier / stuck problem?"

2. **Select model/effort.** Quick guidance: a capable execution model at max effort for most coding;
   the strongest reasoning model for design / architecture / open-judgment work; the cheaper/faster
   model for trivial or mechanical passes. Pick the cheapest model that clears the task's bar and note
   it on the kickoff.

3. **Populate the template** from `handoff-convention.md` using current session context. Required
   sections: BLUF, Status, Current State, Next Step, Resumption Prompt, Model/Effort Recommendation.
   If you keep a repo map, point the next chat to it; if you do not, omit it.

4. **Write the file** to `_workspace/HANDOFF_<slug>_YYYY-MM-DD.md`, or
   `planning/handoffs/HANDOFF_<slug>_YYYY-MM-DD.md` if that structure exists in the repo.

5. **Surface the dual-surface chat output.** The handoff file is the cold-start context the next chat
   reads. The chat reply must ALSO contain (a) the Resumption Prompt as a fenced ```text block, and
   (b) the Model/Effort Recommendation line. The user copies both from the chat reply to launch the
   next session.

   Chat-surface (minimum):

   ```text
   Continuing: [task name]. Read [path/HANDOFF_slug_YYYY-MM-DD.md] first. [First action].
   ```

   Model: [model] | Effort: [effort]

   Path-naming hard rules for the prompt body:
   - **Name the handoff file explicitly** (full filename). Never "this handoff" or "the handoff above"
     - those resolve to nothing in a fresh chat.
   - **Repo-relative, no leading slash.** Use `_workspace/HANDOFF_...` or
     `planning/handoffs/HANDOFF_...`. Never an absolute path or a `~`-rooted path.
   - **First concrete action included** so the receiving agent does not stop to ask.

   **Terminal-emit rule (unconditional):** the final handoff emit before closing a session must always
   include the `Model: [model] | Effort: [effort]` line - the next chat has no memory of prior
   emissions, so skipping it is a silent miss.

## Naming

`HANDOFF_<slug>_YYYY-MM-DD.md` - slug is 2 to 5 lowercase hyphenated words describing the task.
