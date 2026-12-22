---
release: core
name: markdown-link-checker
description: >
  Checks Markdown files for broken links (dead URLs, missing local file references,
  and malformed link syntax). Reports all broken links with file location, line number,
  and suggested fix. Use when user says "check links", "find broken links",
  "validate links in markdown", "link checker", or "are there any broken links".
target: claude-code
target-envs:
  - claude-code
  - claude-ai
variants:
  claude-ai:
    flatten: true
    strip:
      - allowed-tools
      - hooks
    inline-references: false
    max-tokens: 4000
allowed-tools:
  - Read
  - Glob
  - Grep
  - Bash
metadata:
  author: forge
  version: 1.0.0
  last_verified: 2026-04-10
  note: "Forge v0.1 acceptance-test skill. Tier 2."
---

# Markdown Link Checker

Scans one or more Markdown files for broken links and reports them with enough
context to fix each issue immediately.

## What Counts as a Broken Link

1. **Dead URLs** — `http://` or `https://` links that return 4xx/5xx or time out
2. **Missing local file refs** — `[text](./path/to/file.md)` where the file doesn't exist
3. **Malformed link syntax** — `[text](` without closing `)`, or empty href `[text]()`
4. **Broken anchor refs** — `#section-name` that doesn't match any heading in the target file

## Process

### Step 1: Identify Scope

Accept input as:
- A specific file path: `README.md`
- A directory: `docs/` (scan all `.md` files recursively)
- A glob pattern: `**/*.md`
- No argument: scan current directory recursively

### Step 2: Extract Links

For each `.md` file in scope:
```bash
# Find all markdown links [text](href) in the file
grep -n '\[.\+\](.\+)' <file>
```

Parse extracted links into:
- URL links (`http://`, `https://`)
- Local file links (`./`, `../`, relative paths)
- Anchor links (`#section`)
- Mixed links (`./file.md#section`)

### Step 3: Validate Links

**Local file links:**
Check whether the resolved path exists:
```bash
# Resolve relative to the file's location and check
[ -f "<resolved-path>" ] && echo "ok" || echo "missing"
```

**Malformed syntax:**
Flag any link where:
- Href is empty: `[text]()`
- Missing closing paren: `[text](`
- Missing opening bracket or paren (regex mismatch)

**URL links (optional — skip if network unavailable):**
```bash
curl -s -o /dev/null -w "%{http_code}" --max-time 5 "<url>"
```
Skip URL validation if the `--local-only` flag was provided or network is unavailable.

**Anchor links:**
For `#section` refs, check that the target file has a heading matching the slug:
- Convert heading text to slug (lowercase, replace spaces with `-`, strip special chars)
- Compare against `#anchor` value

### Step 4: Report Results

Format the report as:

```
## Broken Links Report
File: <path>
Checked: <N> links

### Broken Links Found (<count>)

| File | Line | Link | Issue | Suggested Fix |
|------|------|------|-------|---------------|
| README.md | 12 | `[docs](./docs/guide.md)` | File not found | Check path — did you mean `./docs/guides.md`? |
| README.md | 45 | `[website](https://example.com/404)` | HTTP 404 | Update or remove link |
| intro.md | 8 | `[section](#missing-section)` | Anchor not found | Available anchors: #overview, #usage |

### Clean Files (<count>)
<list of files with 0 broken links>

### Skipped (<count>)
<list of files skipped due to permissions or encoding>
```

If no broken links found:
```
✅ All links valid. Checked <N> links across <M> files.
```

## Error Handling

- **File not found** (input path): report error, do not proceed
- **Binary or non-UTF8 file**: skip with note in Skipped section
- **Network timeout on URL**: report as "timeout" not "broken" — note unreachable
- **Zero `.md` files found in scope**: report "No Markdown files found in <path>"

## Flags

| Flag | Behavior |
|---|---|
| `--local-only` | Skip URL validation (only check local file and anchor refs) |
| `--strict` | Treat anchor mismatches as broken (default: warn only) |
| `--no-anchors` | Skip anchor validation |
