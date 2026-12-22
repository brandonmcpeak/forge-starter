<!-- release: core -->
<!--
  A single long-term memory entry: ONE durable fact per file.

  In Claude Code this goes in its own memory folder, ~/.claude/projects/<project>/memory/. Fill it, and add a one-line
  pointer to the MEMORY.md there. Pick the type:
    user      - who the person is (role, context, durable facts about them)
    feedback  - a correction or preference they gave
    project   - a decision or state with cross-session weight
    reference - a pointer to an external resource or a system gotcha

  feedback and project entries MUST carry the Why and How-to-apply lines (that is what makes a memory
  usable, not just true). user and reference entries can drop them. Link related entries with
  [[other-slug]]. Before creating this, check MEMORY.md for an existing entry to update instead.
  Delete this comment block in the real entry.
-->
---
name: {{kebab-case-slug}}
description: {{one line, used to decide relevance in a future conversation}}
type: {{user | feedback | project | reference}}
---

{{The fact, stated first and plainly. Lead with the actionable content, not the backstory.}}

**Why:** {{The reason, the past incident, or the motivation. Required for feedback and project.}}

**How to apply:** {{When and where this kicks in for a future session. Required for feedback and project.}}
