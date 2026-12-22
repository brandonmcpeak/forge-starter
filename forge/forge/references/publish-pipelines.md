---
release: core
---
# Publish Pipelines — Per-Layer Deployment Mechanics

## First path: share it with someone (no Git needed)

"Share this with my brother" means a zip file, not a repository. Put the skill folder in a zip with the computer's own tools,
check it, and give the person a short note to send with it. They send it themselves.

- Mac: `ditto -c -k --keepParent --norsrc "$HOME/.claude/skills/<name>" "$HOME/Desktop/<name>.zip"`
- Windows (PowerShell): `Compress-Archive -Path "$HOME\.claude\skills\<name>" -DestinationPath "$([Environment]::GetFolderPath('Desktop'))\<name>.zip"`

Read every file for passwords, names and private paths before zipping. Full steps and the note: `skills/forge-publish/SKILL.md`
"Start here". The rest of this file is for putting a component live on this computer (every layer), and for people who publish with
Git (the last section).

Consolidated reference for how each of the 6 layers gets from `staging/` to live. `forge-publish` delegates to per-layer references (`per-layer/publish-<layer>.md`); this file is the cross-layer overview.

## Why each layer has its own pipeline

Each harness layer has a distinct deployment surface, governance requirement, and verification step. There is no single deploy script that covers all 6.

| Layer | Deploy target | Governance gate | Session restart? |
|---|---|---|---|
| hook | `~/.claude/hooks/<name>.js` + `~/.claude/settings.json` (a prompt hook with no Node: `settings.json` only) | governance-pause marker fresh <30 min, where required | **YES** |
| rule | The rule home: "My rules" in the `AGENTS.md` of the person's My AI folder, or `~/.claude/rules/my-claude/<topic>.md` without one, or `~/.claude/rules-conditional/<topic>.md` + a trigger and plain-path pointer where a rule router exists | governance-pause marker, where required | Start a new chat (with a rule router: no, read at next prompt) |
| skill | `~/.claude/skills/<name>/`, or plugin manifest entry + plugin install | none | **YES** |
| agent | `~/.claude/agents/<name>.md` OR `<plugin>/agents/<name>.md` | governance-pause for user-level, where required | **YES** for user-level |
| mcp | wrapper skill (skill pipeline) + MCP server in `~/.claude.json` | show the person the server entry and what it runs; write it on their yes | **YES** (MCP servers restart) |
| memory | edit `AGENTS.md` / sibling under `MEMORY.md` | governance-pause for `~/.claude/AGENTS.md`, where required | No (loaded next session) |

## The governance-pause workflow (for ~/.claude/ tree writes)

**"Where required" means: `~/.claude/hooks/governance-protector.js` exists.** If it does not, there is no pause and no marker: show the
person the exact change, and write it on their yes. Read every "governance-pause" line in this file that way. Where it exists:

Many publish operations require writes to the `~/.claude/` tree. The `governance-protector.js` PreToolUse hook blocks these writes unless a fresh marker exists at `~/.claude/.governance-paused` (touched within the last 30 minutes).

Operator action required (cannot be done by Claude Code agents):

```bash
# Run this from a terminal OUTSIDE Claude Code:
touch ~/.claude/.governance-paused
```

The marker auto-expires after 30 minutes. If a publish step runs into governance-protector, surface the Operator action explicitly — don't try to bypass.

## Layer 1: Hook publish pipeline

```
staging/hooks/<name>.js
  │
  ├─ Validator pass (forge-review --layer hook)
  │   - kill-switch present
  │   - stdin/stdout JSON contract
  │   - timeout-conscious
  │   - governance-pause-aware (if hook writes to ~/.claude/)
  │
  ├─ Governance-pause marker check (fresh <30 min)
  │   - if absent: surface Operator action
  │
  ├─ deploy_hook.sh
  │   - copy staging/hooks/<name>.js → ~/.claude/hooks/<name>.js
  │   - register matcher in ~/.claude/settings.json
  │   - smoke test: synthetic stdin → script → verify JSON stdout
  │
  └─ Operator action: restart Claude Code session
      - new hook only loads at session start
```

Detailed steps in `per-layer/publish-hook.md`.

## Layer 2: Rule publish pipeline

```
staging/rules/<topic>.md
  │
  ├─ Validator pass (forge-review --layer rule)
  │   - BLUF + numbered hard rules
  │   - exemption clause
  │   - friction log path (rule router only)
  │
  ├─ Governance-pause marker check
  │
  ├─ Deploy
  │   - no rule router: write it under "My rules" in their My AI file (without one: ~/.claude/rules/my-claude/<topic>.md), and stop here
  │   - rule router: copy staging/rules/<topic>.md → ~/.claude/rules-conditional/<topic>.md
  │   - if globally applicable: add a trigger + plain-path pointer to ~/.claude/AGENTS.md
  │   - if subtree-scoped: add it to AGENTS.md at the right root
  │   - keep the sibling CLAUDE.md as exactly `@AGENTS.md`
  │
  └─ Create initial friction log file (rule router only)
      - ~/.claude/rules-audit/<rule-slug>-friction-log-YYYY-MM.md
      - empty header + format spec
```

Detailed steps in `per-layer/publish-rule.md`.

## Layer 3: Skill publish pipeline

```
staging/skills/<name>/
  │
  ├─ Validator pass (forge-review --layer skill, score >=80)
  │
  ├─ For the person's own use: copy to ~/.claude/skills/<name>/, start a new chat, done
  │
  ├─ For a plugin: plugin manifest registration
  │   - add entry to .claude-plugin/plugin.json
  │   - update version
  │
  ├─ install.sh
  │   - refresh plugin registration
  │
  ├─ Operator action: restart Claude Code session
  │   - skill registration cached at session start
  │
  └─ Verification
      - run a trigger prompt in fresh session
      - confirm activation
      - optional: produce Claude.ai variant via forge-convert --target claude-ai
```

Detailed steps in `per-layer/publish-skill.md`.

## Layer 4: Agent publish pipeline

```
staging/agents/<name>.md
  │
  ├─ Validator pass (forge-review --layer agent)
  │   - tool restriction is minimal
  │   - embedded discipline reminders present
  │   - single responsibility
  │
  ├─ Decide deploy target
  │   - user-level: ~/.claude/agents/<name>.md (governance-pause required)
  │   - plugin-bundled: <plugin>/agents/<name>.md (no governance-pause)
  │
  ├─ Deploy via copy
  │
  └─ Operator action (if user-level): restart Claude Code session
      - test with the expected dispatch prompt
```

Detailed steps in `per-layer/publish-agent.md`.

## Layer 5: MCP wrapper publish pipeline

```
staging/mcp-wrappers/<service>.md
  │
  ├─ Validator pass (forge-review --layer mcp)
  │   - verdict-not-data discipline
  │   - minimal allowed-tools
  │   - fallback behavior
  │
  ├─ Register MCP server in ~/.claude.json (if not present)
  │   - show the person the entry and what it runs; write it on their yes
  │   - verify server starts cleanly
  │
  ├─ Publish wrapper as a skill (Layer 3 pipeline)
  │
  ├─ Operator action: restart Claude Code session
  │
  └─ Verification
      - trigger the wrapper, confirm verdict output
      - stop the MCP server, trigger again, confirm graceful fallback
```

Detailed steps in `per-layer/publish-mcp.md`.

## Layer 6: Memory publish pipeline

```
staging/memory-configs/<scope>-<slug>.md
  │
  ├─ Validator pass (forge-review --layer memory)
  │   - scope correct
  │   - type per auto-memory taxonomy
  │   - Why: and How to apply: lines for feedback/project
  │   - absolute ISO 8601 dates
  │
  ├─ Apply by scope
  │   - global: edit ~/.claude/AGENTS.md (governance-pause required)
  │   - per-subtree: edit AGENTS.md at the right root
  │   - per-project: write sibling under ~/.claude/projects/<slug>/memory/ + add index entry to MEMORY.md
  │
  └─ Verification
      - re-open a fresh session
      - confirm the memory loads in the system-reminder block at session start
```

Detailed steps in `per-layer/publish-memory.md`.

## Cross-pipeline considerations

### Session restart timing

Hooks, skills, agents (user-level), and MCP wrappers ALL require a Claude Code session restart to take effect. Rules and memory configs load on next prompt / session-start, but no restart is strictly required.

Plan publishes that need restart in clusters — multiple sessions in one day amplifies session-restart friction.

### Plugin-bundled vs. user-level

Components living inside `<plugin>/` (the Forge plugin) don't require governance-pause and ship via plugin install. Components at `~/.claude/` are user-level and require governance-pause for any write.

The general rule: bundle for distribution, user-level for personal-fit overlays.

### Rollback

Each pipeline has a corresponding rollback:
- hook: remove from `~/.claude/settings.json`, archive the `.js` file
- rule: remove its pointer (if any), move the `.md` out of the rule home into an archive folder
- skill: remove plugin manifest entry, re-run install.sh
- agent: archive the `.md`
- mcp: remove from `~/.claude.json`, archive the wrapper skill
- memory: revert the file edit

Never delete; move it to an archive folder.

### On-disk placement of carve-out repos

Only for people who publish with Git. For carve-outs distributed via GitHub (Layer 3 skill, Layer 4 agent, Layer 5 MCP wrapper-as-skill), the on-disk parent directory follows the setup's map of repositories, where `~/.claude/AGENTS.md` points to one (usually an `ARCHITECTURE.md`). No map: any normal folder the person picks.

- **Default:** the folder the map uses for shared or published work
- **Allowlisted standalone:** only paths in global `AGENTS.md` "Canonical Paths"
- **Forbidden:** the root of the tree the map covers (`<root>/<carved-name>/`)

After carve-out creation, if you maintain a cross-repo repository map, human-ratify a new row for it. **Never auto-commit the map** — ratification is a human step by design. **If you do not keep a cross-repo map, skip this entirely.**

If the map has its own drift-check script, run that first.

See also: `forge-publish` SKILL.md Step 4 "For GitHub" → Carve-out target discipline block.

## See also

- [[6-layer-taxonomy]] — per-layer overview
- [[bucket-decision-tree]] — which bucket a new piece of logic belongs in
- [[defense-in-depth]] — when to ship multiple layers for one outcome
- `per-layer/publish-<layer>.md` — full per-layer steps
- Forge `forge-publish` sub-skill — orchestrator
