---
release: core
# ↑ template-file tag; remove the `release:` line when copying this template into a real memory entry.
name: <memory entry name>
description: <one-line description used for relevance matching in future conversations>
type: <user | feedback | project | reference>
---

<Body content.>

<For feedback or project types, structure as:>

<Rule or fact — lead with the actionable content.>

**Why**: <The reason / past incident / motivation. Required for feedback and project types.>

**How to apply**: <When and where this kicks in. Required for feedback and project types.>

<For user type: plain narrative about role, goals, knowledge.>

<For reference type: name the external resource + purpose + when to use it.>

<All dates: absolute ISO 8601 (e.g., "2026-05-15"), NEVER relative ("Thursday", "next week").>

<Index entry (add to MEMORY.md in the same memory/ folder):>

```
- [<Title>](<this-filename>.md) — <one-line hook for the index>
```
