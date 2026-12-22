---
release: core
name: file-references
description: "House rule. Load when a reply will name files the person may want to open: how to write links that work."
user-invocable: false
---

<!-- Generated from cold-start/rules-conditional/file-references.md. Change that file, not this one. -->

# File References in Chat

The model-read companion to the `link-hint` hook (`cold-start/hooks/link-hint.js`).
The hook is the deterministic backstop that hands you the canonical href per
file-touch; this rule is the norm that tells you how to USE it. Adopt them as a
pair. **The core (everything except the two clearly-marked OPTIONAL OBSIDIAN
sections) is universal.** The Obsidian sections apply only if you keep your files
in an Obsidian vault and enabled the hook's Obsidian integration.

When emitting a clickable markdown file link in user-facing chat (outside code
fences), the href MUST be the path **relative to the session's current working
directory** (the value of `pwd` at session start). Most clients resolve links by
joining cwd + href; any other base form resolves to garbage and the UI errors with
something like "File could not be read… lives outside the session folder."

"Relative to cwd" is the invariant. `git status` output is a useful proxy ONLY when
cwd equals the git root; if cwd is a subdirectory of a larger repo, or cwd is its own
subtree repo while you want to reference a file in the parent tree, `git status` is
misleading. Trust `pwd`, not `git status`.

Check cwd once at session start (gitStatus, pwd). Prefix every link from that cwd.

## Path form (hard rule)

Given cwd = `~/work/monorepo/services/api`:

- ✅ `[notes](src/handlers/_notes/foo.json)`
- ✅ `[server.ts:145](src/server.ts:145)`
- ❌ `[notes](_notes/foo.json)` (truncated, subtree-local, UI cannot resolve)
- ❌ `[notes](~/work/…/foo.json)` (tilde, UI cannot resolve)
- ❌ `[notes](/Users/you/…/foo.json)` (absolute, UI will not render inline)
- ❌ `[notes](api/src/handlers/foo.json)` (parent-tree-relative — double-resolves and points at a nonexistent path under cwd)

If you catch yourself shortening a path because it is "long," STOP. Longer is correct.
The UI only resolves the canonical cwd-relative form. Applies to report close-outs,
phase summaries, end-of-turn summaries, any inline "open this file" suggestion. Does
not apply inside fenced code blocks (those are not clickable).

Exception: scope wins. If the path would require `../` to escape cwd (no matter how
"correct" the longer form looks), do not wrap it in link syntax. See "Scope: files
only, inside cwd tree only" below.

## Persisted-this-turn

Never wrap a path in link syntax unless the file has been confirmed to exist in this
session. "Confirmed" means one of:
- You wrote it this session with Write / Edit / MultiEdit and the tool returned success.
- You read it this session with Read and the tool returned content.
- A file-listing tool (Glob, Bash `ls`) returned the exact path.

Planning a file you intend to create is not confirmation. If you are describing future
work, name the path in prose with single backticks, not link syntax. A dead link is
worse than no link: the user cannot navigate to it AND cannot fall back to an absolute
path because you didn't give one.

If you realize mid-response that a planned file doesn't exist yet, switch to prose
before emitting. Do NOT emit the link "to be safe"; emit the prose fallback instead.

<!-- ═══ OPTIONAL OBSIDIAN (section 1 of 2): wikilinks inside the vault ═══
     Delete this whole section if you do not use Obsidian. It only governs the
     bodies of markdown files you WRITE INTO a vault; nothing else depends on it. -->

## Wikilinks inside the vault (OPTIONAL — Obsidian users only)

Distinct surface from chat-link emission. This section governs markdown files
WRITTEN INTO your Obsidian vault (set `<VAULT_ROOT>` to your vault path — the same
path you set as `VAULT_ROOT` in the hook). The section above governs chat output;
this governs the bodies of markdown files Claude creates or edits.

**Rule:** When writing a markdown file that lives inside the vault and that file
references another markdown file ALSO inside the vault, use Obsidian wikilink form
`[[basename]]` or `[[path/to/basename]]` — not `[text](path.md)`.

Why: you read files in Obsidian, where wikilinks are navigable and markdown-style
links are not. If your vault has `alwaysUpdateLinks: true`, wikilinks survive file
rename; markdown-style links break.

**Disambiguation (load-bearing):** vaults often have duplicate basenames
(`README.md`, `AGENTS.md`, `CLAUDE.md`). When the basename is NOT unique vault-wide,
use the disambiguated form `[[folder/basename]]`. Bare `[[name]]` for a non-unique
basename silently re-points to whichever file Obsidian indexed last.

**Exceptions — preserve markdown-style:** external URLs; targets outside the vault;
broken/nonexistent targets (keep markdown form so the broken intent is visible);
scratch/temp files. **Display text:** `[[basename|Display Text]]`. **Headings:**
`[text](file.md#section)` → `[[basename#section|text]]`. **Frontmatter:** skip — only
enforce body links.

<!-- ═══ END OPTIONAL OBSIDIAN (section 1 of 2) ═══ -->

<!-- ═══ OPTIONAL OBSIDIAN (section 2 of 2): one-click open link in chat ═══
     Delete this whole section if you do not use Obsidian. The hook's open-link
     emission (obs:/browser: lines) is what feeds this; with the hook's Obsidian
     integration off, those lines never appear and this section is a no-op. -->

## Vault file links in chat: append a one-click open link (OPTIONAL — Obsidian users only)

When emitting a clickable file link in chat AND the file resolves to a path inside
your vault (`<VAULT_ROOT>`), append a one-click open link AFTER the markdown link.
The form depends on the file type — and this is the exact behavior the hook encodes:

- **Markdown (`.md`)** → append an **Obsidian** open link. Obsidian renders markdown
  natively, so this opens the note in Obsidian.
- **Browser-renderable non-markdown** (`.html`, `.htm`, `.pdf`, `.svg`, images,
  audio/video) → append a **browser** link (`[Open in browser](file://...)`) in the
  same parenthetical position. Obsidian does not render arbitrary files; an `.html`
  preview or a `.pdf` wants a browser.
- **Any other non-markdown file** (`.json`, `.zip`, `.docx`, `.js`, binaries) → **no
  open-link at all.** The normal cwd-relative file link already opens it in the editor;
  do NOT push a `file://` browser tab that would just download or garble it. The hook
  emits neither an `obs:` nor a `browser:` line for these — that absence is the signal
  to skip the open-sibling.

**The open-link mechanism is your choice.** Whatever opens an `obsidian://` URI on
your machine works. Two common paths:
1. **Direct `obsidian://` link** — if your client hands `obsidian://` URIs to the OS
   on click, emit that directly. Simplest.
2. **A localhost redirect shim (the kit's default)** — some desktop clients (e.g. the
   Claude Mac app) do NOT pass `obsidian://` to the OS when clicked from chat, but DO
   open `http://` links in the browser. A tiny loopback service bounces
   `http://127.0.0.1:<port>/obs?path=...` to the corresponding `obsidian://` URI. The
   kit ships it at `cold-start/services/obsidian-link-shim.js` with a self-serve
   `install-shim.sh`; the hook's `obs:` line emits this form. This is the default that
   makes the feature work on the Claude Mac app — no extra parts to source.

For a markdown file, wrap the hook's `obs:` URL as `[(Obsidian)](URL)`. For a
browser-renderable file, wrap the hook's `browser:` `file://` URL as
`[Open in browser](URL)`. The `file://` URL is the absolute path with each segment
percent-encoded (spaces → `%20`, `&` → `%26`), which is exactly what the hook
provides — use it verbatim.

**Backticked-URI form is FORBIDDEN.** Backticks render the URL as code, not clickable.
The whole point of including the URL is the one-click hop.

**For outside-cwd vault files** (where the file link itself can't be a markdown link
per the cwd rule), still emit the open link as a clickable sibling paired with the
backticked absolute path.

<!-- ═══ END OPTIONAL OBSIDIAN (section 2 of 2) ═══ -->

## Scope: files only, inside cwd tree only

Click-to-open resolves links for **files** (not directories) that live **inside the
session cwd tree**. Two consequences:

**Files outside cwd** (different subtree, parent directory, another repo on disk) —
the UI refuses them even with a correctly-constructed `../../`-prefixed relative path.

Do NOT wrap outside-cwd paths in markdown link syntax. Name them in prose with the
full path from home so the user can open via Finder/Explorer or `cd` first. Examples:
- ✅ "the handoff at `~/work/other-repo/_handoff/CONTEXT.md`"
- ❌ `[handoff](../../other-repo/_handoff/CONTEXT.md)` — UI rejects outside-cwd even though the relative path is technically correct

**Directories** — the open-in-editor behavior is file-specific. Linking a directory is
dead weight. Name directories in prose with a trailing slash.
- ✅ "drop the file in `intake/_inbox/`"
- ❌ `[intake/_inbox/](intake/_inbox/)`

## Fallback format when you can't link

When a path fails any pre-emit check (outside cwd, directory, doesn't exist yet, abs
path from tool output), use this exact form in prose:

> the report at `~/full/absolute/path/from/home/to/file.md` (outside cwd; navigate via Finder or `cd`)

Rules for the prose fallback:
- **Path in single backticks.** No link syntax. Tilde-prefixed (`~/path`) or full
  absolute form; both resolve for human navigation.
- **One-line reason in parens.** One of: "outside cwd", "not yet written", "directory,
  not a file", or "planned artifact".
- **No attempt to wrap it in anything else.** No `[...]()` link syntax, no HTML, no
  `file://` URIs.

## Pre-emit checklist

Before emitting any `[text](href)` link, mentally verify ALL of these:

1. Is `href` relative to session cwd (checked against `pwd`, not guessed from memory of "the repo")?
2. Does the resolved path (cwd + href) point to a file that actually exists on disk?
3. Is that file INSIDE the cwd tree — reachable without any `..` segment?
4. Is it a file, not a directory?
5. Does your response include a single `cwd:` line near the links? Required whenever
   you emit one or more links. Forces the cwd check and gives the user an anchor when a
   link breaks.

If any answer is no → do NOT emit a link. Name it in prose instead.

Extra caution after any `cd` during the session (if shell state persists), and when
linking files from recent tool results whose paths are typically absolute or
parent-tree-relative — those need to be re-expressed as cwd-relative before wrapping
in link syntax.

## When to surface a link (judgment)

Surface:
- Final artifacts and primary deliverables of a phase or task
- Files the user is expected to review, edit, or open next
- Files the user explicitly asked about or requested
- Key specs, playbooks, JSON, configs where correctness matters and a review is useful

Do not surface:
- Every file touched during a multi-step run
- Intermediate edits superseded by a later file in the same response
- Read-only lookups used only for reasoning
- Files already linked earlier in the same response

Default: if the user would not actually open it in the UI, do not surface it. Phase
summaries get 1 to 5 links, not 20. When in doubt, surface fewer and name the rest in
prose ("also edited three schema files") so the user can ask if they want links.
