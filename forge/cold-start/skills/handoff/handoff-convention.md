# release: core
# Lite Handoff Convention

The minimal template a `HANDOFF_*.md` follows so a fresh chat can resume work cold. This is the lite
version: a template skeleton, not a heavy schema. Six sections, one kickoff prompt.

## When to write a handoff

- You are approaching a context length where quality starts to degrade and want to continue in a fresh
  chat from a clean stop point.
- The next phase of work belongs in its own session (a different model, a different focus).
- You are pausing and want the next session (yours or someone else's) to resume without re-deriving
  state.

## The template skeleton

```markdown
---
slug: <2-5-lowercase-hyphenated-words>
created: YYYY-MM-DD
status: <in-progress | blocked | ready-to-resume>
---

# HANDOFF - <task name>

## BLUF
<One or two sentences: what this is, and the single most important thing the next chat must know.>

## Status
<Where the work stands right now. What is done, what is not. One short paragraph or a few bullets.>

## Current State
<The concrete facts the next chat needs: file paths touched, the branch, decisions already made,
approaches already tried and rejected, anything load-bearing. Be specific - name files, not "the
code".>

## Next Step
<The single concrete next action. Not a roadmap - the one thing to do first.>

## Resumption Prompt
<The exact text the user pastes into the fresh chat to boot it. See format below.>

## Model/Effort Recommendation
<Which model + effort level the next chat should use, and one clause why.>
```

## Resumption Prompt format

The Resumption Prompt is the fenced block the user copies into a new chat. It must stand alone - the
fresh chat has no memory of this session.

````text
Continuing: <task name>. Read <repo-relative path/HANDOFF_slug_YYYY-MM-DD.md> first. <First concrete action>.
````

Rules:
- Name the handoff file explicitly (full filename). Never "this handoff" or "the handoff above".
- Repo-relative path, no leading slash, no `~`. Never an absolute path.
- Include the first concrete action so the receiving agent does not stop to ask.

## The two surfaces

A handoff has two surfaces, both needed:
1. **The file** - the cold-start context the next chat reads (the six sections above).
2. **The chat reply** - must contain the Resumption Prompt as a ```text block AND the Model/Effort
   line, so the user can copy them directly to launch the next session.

The final emit before closing a session must always include the Model/Effort line - the next chat has
no memory of any prior emission.
