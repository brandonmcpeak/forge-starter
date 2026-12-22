# release: core
# Which pieces to adopt - a guided checklist

For someone who already runs a Claude setup of their own, is at home in a terminal, and would rather read than run setup.
Everyone else: say "set me up" and skip this page. Same arc as `../skills/forge-intake/references/existing-setup.md`:
**safety copy → audit → recommend → consent → enhance.** Work top to bottom; adopt what fits, skip what you already have a
good version of. Nothing here overwrites your files - every piece is additive.

**Installed the Forge starter?** Every piece below is already in it and works. The copy steps are for a setup that links or
copies pieces by hand.

## Before anything: make it undoable

If `~/.claude` is already in Git, commit what is pending, so every change below is one `git diff` away from undone. If it is
not, copy each file somewhere safe before you change it.

## Audit what you already run

Before adopting, glance at what you have so you do not duplicate it:

- `cat ~/.claude/AGENTS.md` - do you have a precedence ladder? a canonical-paths section?
- `cat ~/.claude/CLAUDE.md` - is its complete body exactly `@AGENTS.md`?
- `ls ~/.claude/rules/ ~/.claude/rules-conditional/` - which topics do you already cover?
- `ls ~/.claude/skills/` - do you already run a handoff or decision-surface skill?

Adopt the pieces you LACK. Skip (or just compare) the ones you already have a solid version of.

## The pieces

Check each box you decide to adopt. The "adopt when" text is the recommendation, to weigh against your audit.

### Rules - two homes, and only one loads by itself

Claude Code loads `~/.claude/rules/**/*.md` in every chat. It never loads `~/.claude/rules-conditional/`: that folder only
works when something of yours that always loads, such as your `AGENTS.md`, says when to read each file in it. The eight rules
come to about 9,000 words, too many for every chat, so use one of these:

- **Short version, always on:** write the part you want, under 150 words, under "My rules" in the `AGENTS.md` of your My AI folder, or into
  `~/.claude/rules/my-claude/<name>.md` if you have no such folder.
- **Full version, on demand:** copy the file to `~/.claude/rules-conditional/`, and add a trigger plus a plain-path pointer
  for it in the "Operating rules" section of your `AGENTS.md`.

The rules:

- [ ] **git-commit-policy** (`../rules-conditional/git-commit-policy.md`) - **adopt this first if your agent
  auto-commits things you did not want committed.** The lifecycle-stage gate (pre-live → full auto,
  live → ceremony at one declared boundary) is the direct fix. Adopt unless you already run a
  commit-policy rule you are happy with.
- [ ] **defense-in-depth** (`../rules-conditional/defense-in-depth.md`) - the 3-layer frame (Hooks > Skills >
  Rules) + the precedence ladder. Adopt unless you already encode this frame.
- [ ] **asking-questions-and-decisions** (`../rules-conditional/asking-questions-and-decisions.md`) - when to ask
  vs. act, and how to surface a decision. Pairs with the visual-decision-surface skill. Adopt unless
  you already run a strong asking rule.
- [ ] **surfaced-flags-must-terminate** (`../rules-conditional/surfaced-flags-must-terminate.md`) - the fix for
  "notice a problem, mention it, forget it." High value, near-universal. Adopt.
- [ ] **provable-done** (`../rules-conditional/provable-done.md`) - "done" means externally verified, not
  self-asserted. Adopt.
- [ ] **checkpoint-discipline** (`../rules-conditional/checkpoint-discipline.md`) - evidence-first reporting at
  stop-points in multi-step work. Adopt if you do phased/plan work.
- [ ] **claude-md-as-glue** (`../rules-conditional/claude-md-as-glue.md`) - keep instructions in `AGENTS.md`; make
  sibling `CLAUDE.md` files one-line import shims. Highest value if you have many repos/subtrees; lower value for a
  single-repo setup.
- [ ] **file-references** (`../rules-conditional/file-references.md`) - clickable, cwd-relative file links in
  chat that never dead-link. **This is the model-read PAIR to the `link-hint` hook below - adopt the two
  together** (the hook deterministically hands you the href; this rule says how to use it). The core is
  universal; the two `OPTIONAL OBSIDIAN` sections mirror the hook's fenced blocks - keep them only if you
  enabled the hook's Obsidian integration, delete them otherwise.

Copy a full version:

```bash
cp <forge>/cold-start/rules-conditional/<name>.md ~/.claude/rules-conditional/<name>.md
# If a same-named file exists, do NOT overwrite - compare and merge by hand.
```

### Skills - copy the dir into `~/.claude/skills/`

- [ ] **handoff** (`../skills/handoff/`) - scaffold a cross-chat handoff at a clean stop point. Includes the
  lite handoff-convention. Adopt unless you already run a handoff skill.
- [ ] **visual-decision-surface** (`../skills/visual-decision-surface/`) - pick the R0 through R4 surface rung, decide
  for-AI vs for-human output, degrade gracefully when no visual MCP is present. The asking rule pairs
  with this. Adopt unless you already run a decision-panel skill.
- [ ] **plan-with-me, look-it-up, sound-like-me, plan-my-week, after-a-call** (`../skills/`) - five everyday jobs, one page each.
  Adopt the ones you have no skill for yet.
- [ ] **forge-aiops** and **fix-this** (`../skills/forge-aiops/`, `../skills/fix-this/`) - the problem log, and the step
  that turns a logged problem into a rule. Adopt the two together. If you already run an issue queue, the log reads and
  matches it.

```bash
cp -R <forge>/cold-start/skills/handoff ~/.claude/skills/handoff
cp -R <forge>/cold-start/skills/visual-decision-surface ~/.claude/skills/visual-decision-surface
cp -R <forge>/cold-start/skills/forge-aiops ~/.claude/skills/forge-aiops
cp -R <forge>/cold-start/skills/fix-this ~/.claude/skills/fix-this
```

### Hooks - copy into `~/.claude/hooks/` (needs Node)

- [ ] **link-hint** (`../hooks/link-hint.js`) - a PostToolUse hook (matcher `Write|Edit|MultiEdit|Read`)
  that, after each file-touching tool call, hands the agent the canonical cwd-relative href for the file
  and a hard verdict on whether it is safe to wrap in a clickable chat link. This is the deterministic
  backstop for "clickable file links in replies that do not dead-link." **The file-link enforcement is
  the core and is universal - adopt it as-is.** The Obsidian-open integration (a one-click "open in
  Obsidian" link for markdown, plus a browser `file://` link for browser-renderable previews like
  `.html`, `.pdf`, and images - non-renderable files get no open-link, by design) is **optional and
  off by default**: the three blocks marked `OPTIONAL OBSIDIAN` are fenced so non-Obsidian users can
  either leave `ENABLE_OBSIDIAN = false` or delete those blocks outright - the core enforcement keeps
  working untouched.

```bash
mkdir -p ~/.claude/hooks
cp <forge>/cold-start/hooks/link-hint.js ~/.claude/hooks/link-hint.js
# Obsidian users: set ENABLE_OBSIDIAN = true and VAULT_ROOT in the CONFIG block.
# Non-Obsidian users: leave it off, or delete the three OPTIONAL OBSIDIAN blocks.
# Then register it in ~/.claude/settings.json under hooks.PostToolUse:
#   matcher "Write|Edit|MultiEdit|Read" -> command "node ~/.claude/hooks/link-hint.js"
```

### Services - the Obsidian open-link shim (Obsidian users only, needs Node)

- [ ] **obsidian-link-shim** (`../services/obsidian-link-shim.js` + `../services/install-shim.sh`) - the
  **batteries-included default** that makes the hook's "open in Obsidian" links actually work on clients
  that won't route `obsidian://` directly (the Claude Mac app is the common case). Skip it only if (a) you
  don't use Obsidian, (b) your client routes `obsidian://` on click, or (c) you already run your own
  Obsidian opener. Self-serve install:

```bash
bash <forge>/cold-start/services/install-shim.sh   # macOS: launchd at login. Other OSes: prints guidance.
# custom port: OBSIDIAN_SHIM_PORT=12345 bash ... (then set the same port in the hook)
```

  See `../services/README.md` for the three open-mechanism options. `/forge-intake` (or `/forge`) can walk
  you through which fits your setup - you are not on your own here.

### Memory

- [ ] **working notes** (`../memory/`) - a short-term `WORKING-CONTEXT.md` in the root of each project, read at the start of a
  chat. Adopt if your sessions lose context between runs (most do). Read `../memory/README.md` first.

The long-term half is already there: Claude Code keeps its own memory for each project and loads its index by itself. Do not
add a second `memory/` folder.

```bash
# In the root of a project you work in. Never in ~/.claude/memory/, where no work happens.
cp <forge>/cold-start/memory/WORKING-CONTEXT.md.template <your-project>/WORKING-CONTEXT.md
# Then add one line to that project's AGENTS.md: "Read WORKING-CONTEXT.md at the start of every chat."
# Optional, needs Node: adapt session-recall-hook.template.js to load it automatically.
```

### Templates - fill, do not copy verbatim

- [ ] **starter global hierarchy** (`AGENTS.md.template` + `CLAUDE.md.template`) - if you have NO
  `~/.claude/AGENTS.md`, fill the `AGENTS.md` starter and use it. If you HAVE one, merge in only the
  sections you lack (most commonly the precedence ladder, a canonical-paths section, and the memory
  pointer). The complete sibling `~/.claude/CLAUDE.md` body must be the one-line `@AGENTS.md` shim;
  preserve any unique instructions in `AGENTS.md` before replacing stale shim content.
- [ ] **routing map** (`routing-map.template.md` + `how-to-derive-routing-map.md`) - fill with your own
  repos. High value if you work across several repos. Point your `AGENTS.md` at it and state when to
  load it.
- [ ] **local governance** (`AGENTS.md.template` + `wiring-local-governance.md`) - for per-project or
  monorepo rules: an AGENTS.md skeleton plus how to wire it so Claude Code actually loads it (the
  `@AGENTS.md` pairing). Adopt if you work across more than one repo or a monorepo.
- [ ] **knowledge map** (`knowledge-map.template.md`) - optional companion to the routing map for
  organizing research and docs per area. Add it when you accumulate enough that the agent guesses wrong.

## After adopting: record it

Write down what you added, so you can take it out again. If `~/.claude` is in Git, commit by explicit path (not
`git add -A`), and your way back is one `git revert <SHA>`. New skills and rules appear in a new chat, not in an open one.

## If anything here would overwrite an existing file

Stop. The default on any collision is skip-and-compare, never replace. Adopt the new piece under a
different name, or merge by hand. You are enhancing your harness, not replacing it.
