# Repository structure (Forge)

<!-- release: core -->

**Status: CURRENT (canonical).** This file is the single source of truth for how this repository is laid out and why.

This document exists because the repository is unusually layered (it is a product, not just a skill) and a prior pass shipped a tree a sophisticated reader could not parse. Future structural changes are audited against this file. If you change the layout, change this file in the same commit.

---

## 1. Two products in one repository

Forge is two things that share a repo. Naming and separating them is the whole point of the layout:

- **The Builder** is a Claude Code plugin: an orchestrator skill plus verb sub-skills plus specialist agents that scaffold, review, and evolve any harness component (hook, rule, skill, agent, MCP wrapper, memory). You use it to *create* things. It lives in `forge/`, `skills/`, and `agents/`.
- **The Adopter Kit** is a guided cold start: rules, templates, working notes, a visual decision surface, a problem log with its fix step, and the setup that puts them in place, on consent. It sets up *your harness*, whether you start from nothing or already run one. It lives in `cold-start/`.

The README explains this in prose. This file makes it structural, so `ls` tells the same story the prose does.

---

## 2. The shipped tree (what an adopter clones)

```
forge/
  .claude-plugin/plugin.json     Plugin manifest. As a plugin (the starter), this is the wiring; as a clone, install.sh is
  README.md  CLAUDE.md           Front door + agent operating instructions
  CHANGELOG.md  CONTRIBUTING.md  CODE_OF_CONDUCT.md  SECURITY.md  LICENSE  UPSTREAM.md
  STRUCTURE.md                   This file (the layout source of truth)
  install.sh  uninstall.sh       Symlink installer + its uninstaller (glob-driven, target-guarded).
                                 Windows: use the starter (section 6), which needs no symlinks.

  forge/                         BUILDER: the orchestrator skill (the /forge entry point)
    SKILL.md                       Routing table + principles; frontmatter name: forge
    references/                    Cross-cutting docs (taxonomy, triage gates, publish pipelines, without-python)
      per-layer/                   45 <subcommand>-<layer> playbooks
    scripts/                       Engine scripts (.py/.sh): validate_component, coherence_check, ...
    assets/templates/              Scaffold templates, one bucket per layer:
      agent/ hook/ mcp/ memory/ rule/ skill/

  skills/                        BUILDER: the 11 verb sub-skills (flat, one SKILL.md each)
    forge-triage/ forge-plan/ forge-build/ forge-review/ forge-evolve/
    forge-eval/ forge-benchmark/ forge-publish/ forge-convert/ forge-upstream-eval/
    forge-track/

  agents/                        BUILDER: 19 specialist sub-agents (flat .md; 18 with the forge- prefix + ai-fde-redteam)
    forge-analyzer.md forge-architect.md forge-benchmarker.md forge-comparator.md
    forge-converter.md forge-executor.md forge-grader.md forge-validator.md
    forge-panel-design.md forge-panel-evolution.md forge-panel-script.md forge-panel-usability.md
    forge-skill-writer.md forge-hook-writer.md forge-rule-writer.md
    forge-agent-writer.md forge-mcp-writer.md forge-memory-writer.md
    ai-fde-redteam.md (the AI-FDE red-team seed)

  cold-start/                    ADOPTER KIT: mirrors the adopter's ~/.claude layout
    README.md  WORKSHOP_AGENDA.md
    skills/                        Full skills that land in ~/.claude/skills/
      forge-intake/                  Setup, undo and the tour (the entry point); starter.sh + starter.ps1 do the moving
      forge-aiops/                   The problem log (named to avoid the bare 'aiops' collision)
      fix-this/                      Turns a logged problem into a standing rule
      visual-decision-surface/       R0-R4 decision surface + graceful degradation
      handoff/                       Cross-chat handoff scaffolder
      plan-with-me/  look-it-up/  sound-like-me/  plan-my-week/  after-a-call/
                                     Five everyday jobs, one page each, no scripts
    rules-conditional/             The 8 house rules. The starter build turns each into an on-demand skill
    always-on/                     The short notes: one for Claude Code, one for other AI tools
    home-base/                     The pages a person's My AI folder starts with
    starter-folder/                START HERE.html + the instructions at the top of the starter
    memory/                        Working-notes template, how it fits Claude's own memory, optional recall hook
    templates/                     Fill-in scaffolds (CLAUDE.md, AGENTS.md, routing map, knowledge map)

  examples/                      markdown-link-checker (the acceptance-test fixture; demoed in the workshop)
```

**Why `cold-start/` mirrors `~/.claude/`.** Someone merging pieces by hand copies them from the kit into their home, so source path equals destination path. (Claude Code loads `~/.claude/rules/` by itself and never `~/.claude/rules-conditional/`; `templates/which-pieces-to-adopt.md` says which one a rule belongs in.) The old flat layout (full skills sitting next to resource directories) gave no signal which children were "invoke this" and which were "copy these files." Grouping by destination removes the guesswork.

---

## 3. The build-only tree (source repository only, never shipped)

These directories exist only to produce the shipped tree. They are excluded from the cut by the source repo's publish tooling (a path-exclusion list in a script that does not ship). They are listed here so a maintainer can tell ship from no-ship at a glance.

| directory | role |
|---|---|
| `staging/` | Safe build area for components before they go live |
| `dist/forge-public/` | Publish output (gitignored); the staged cut before it is synced to the public repo |
| `upstream-eval/` | Donor-repo checkouts + the two-version update engine |
| `plans/` | Planning docs (PLAN_/HANDOFF_/AUDIT_/INDEX) |
| `iteration-logs/` | Build/eval history |
| `_workspace/` | Session scratch |
| `archive/` | Retired artifacts |
| `.github/` | Community-health + CI for the source repo |

---

## 4. Naming conventions (the anti-drift rules)

1. **One brand in the tree.** Everything user-facing and on-disk is `forge` / `forge-*`. The product name lives in docs, `plugin.json`, and the README title, not in directory or file slugs. No dead-brand slugs (the project's pre-rename codenames) anywhere in the shipped tree (enforced by the coherence gate, section 5).
2. **Orchestrator is `forge/`; verbs are `skills/forge-<verb>/`; agents are `agents/forge-<name>.md`.** The orchestrator directory name is distinct from the repo and from the verb slugs, so the parent-child relationship is not ambiguous.
3. **Agents are uniform.** Every agent file carries the `forge-` prefix and a `name:` frontmatter field. No mixed conventions, no missing `name:` fields.
4. **A skill directory name equals its `SKILL.md` `name:` field.** No directory-versus-name divergence.
5. **Skills are flat single-file** unless they genuinely need `references/`/`scripts/`/`assets/`. The orchestrator (`forge/`) is the one deep skill, because it carries the routing table and the template library.
6. **`assets/templates/` is partitioned by the six layers** (`agent/ hook/ mcp/ memory/ rule/ skill/`). The `skill/` bucket holds skill-tier scaffold templates; it is not a self-reference to the orchestrator.
7. **No README.md inside a skill folder.** Resource directories may carry a README.
8. **Every shippable file carries `release: core`** (any other tag keeps a file out of the cut). Structural files (README, LICENSE, install.sh, plugin.json, this file, ...) ship via an allowlist in the source repo's publish tooling. So do the pages a person reads as their own (`cold-start/always-on/`, `home-base/`, `starter-folder/`), which carry no tag.

---

## 5. The coherence gate (how this file stays true)

Parity with the source tree is not the right invariant: a faithful copy reproduces every unfinished thing. The right invariant is **cold-clone coherence**: a script (`forge/scripts/coherence_check.sh`) runs against the cut alone and asserts the properties a stranger depends on. It is the acceptance gate for any structural change and the pre-publish gate before a push.

It asserts:
1. **Zero dead-brand strings.** None of the project's pre-rename codename slugs appear anywhere in the cut.
2. **Every shipped `SKILL.md` has an install path.** Each skill is either symlinked by `install.sh` or adopted by the wizard or documented as an example; none ship orphaned.
3. **Every `install.sh` promise resolves.** A component the installer or its comments advertise actually exists and is wired.
4. **No doc references an absent path.** No shipped doc points at a directory excluded from the cut (for example `UPSTREAM.md` must not reference `upstream-eval/`).
5. **Layout matches this file.** The shipped top-level directories are exactly those in section 2.
6. **Counts match the disk.** Every documented number of commands and agents is the number that ships.

The starter build adds its own checks on top (section 6).

If you add a component, you make the gate pass. If the gate and this file disagree, one of them is wrong; fix both in the same commit.

---

## 6. The starter (the same tree, for someone who never opens a terminal)

The starter is generated, never edited by hand: a build script in the source repository takes the cut from section 2, runs the coherence gate and a private-details scan on it, and adds what only a generated copy can have:

```
Forge Starter/
  START HERE.html                Five steps, for a person
  AGENTS.md  CLAUDE.md           What Claude does when they open the folder and say "set me up"
  forge/                         The cut from section 2, as a plugin, plus:
    cold-start/skills/<rule>/      Each of the 8 house rules as a skill that loads when its moment comes
```

Setup copies `forge/` to `~/.claude/skills/forge-starter/`, where Claude Code loads it as a plugin in every new chat. There is no marketplace, no symlink and no settings change. In that copy each skill's description is short and in plain words, so all of them fit in the space Claude Code allows for the list.

**Three kinds of files, never mixed:** the starter's own (replaced by an update, removed by an undo), the person's (`~/.claude/rules/my-claude/`, their My Claude folder, and Claude's memory of it), and everything else (never touched).
