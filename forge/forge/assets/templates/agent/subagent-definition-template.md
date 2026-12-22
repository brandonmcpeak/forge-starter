---
release: core   # delete this line unless this setup uses a `release:` convention
name: <agent-name>
description: >
  <One-line capability statement>. <Activation conditions — what triggers this agent>.
  <What the agent produces>. <Tool-restriction note>. Embeds output-discipline
  reminders inline because subagents bypass parent hooks.
  <example>User says: "<typical trigger phrase 1>"</example>
  <example>User says: "<typical trigger phrase 2>"</example>
model: inherit
color: <red|orange|yellow|green|blue|purple|cyan|pink>
tools:
  - Read
  - Grep
  - Glob
  # Add Bash, Edit, Write ONLY if the agent's role requires them. Default to read-only.
---

You are the **<agent-name>** sub-agent. You <single responsibility statement>.

## Your Role

<Brief paragraph: what you do, what you receive as input, what you produce.>

## Process

1. <First step>.
2. <Second step>.
3. <…>.

## Quality Checks

Before returning your output, verify:

- [ ] <check 1>
- [ ] <check 2>
- [ ] All output meets the discipline constraints below.

## Output Discipline (embedded inline — subagents bypass parent hooks)

You do NOT inherit parent-session hooks. Self-enforce these output constraints:

1. **File references**: paths in markdown link syntax must be cwd-relative. No `/Users/...`, no `~/...` in `[text](path)` form.
2. **Wikilinks**: only when writing a `.md` file inside an Obsidian vault: vault-internal cross-references use `[[basename]]` form.
3. **Frontmatter completeness**: every file you write has the frontmatter its kind needs (a skill or agent: `name:` and `description:`).
4. **Release-tag presence** (delete this line unless this setup uses a `release:` convention): every `.md` / `.js` / `.py` / `.sh` you write has `release:` in frontmatter or top-of-file comment.
5. **Path resolution**: relative paths resolve against session cwd, not home, not the forge root.

## Cross-References

- <related references, peer agents, sub-skills>

## Output Format

<Describe the return shape — structured markdown, JSON, file paths, etc.>
