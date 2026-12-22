---
release: core
---
# The 6-Layer Harness Taxonomy

Forge models the Claude Code agent harness as 6 distinct layers, each with its own characteristic surface, enforcement model, and lifecycle. The Harness-Advisor (`forge-triage`) classifies any new piece of logic into one of these 6 buckets; the rest of the toolkit operates per-layer.

## The 6 Layers

| Layer | Where it lives | Enforcement model | Activation |
|---|---|---|---|
| **hook** | `~/.claude/hooks/<event>.js` | **Deterministic** — the host runs the hook on every matching event | Event-driven (host invokes) |
| **rule** | The rule home: "My rules" in the `AGENTS.md` of the person's My AI folder, or `~/.claude/rules/my-claude/<topic>.md` without one, or `~/.claude/rules-conditional/<topic>.md` where a rule router exists (see `forge/references/per-layer/build-rule.md`) | **Declarative** — the agent reads the rule and (mostly) applies it | Loaded in every new chat, or only with matching files (`paths:`), or through the router's index |
| **skill** | `~/.claude/skills/<name>/SKILL.md` (or plugin-bundled) | **Procedural** — multi-step workflow with progressive disclosure | Intent activation (description match) or `/<command>` |
| **agent** | `~/.claude/agents/<name>.md` (or plugin-bundled) | **Specialist** — restricted-tool sub-agent with focused context | Spawned by parent agent for context isolation or parallel work |
| **mcp** | wrapper skill in `~/.claude/skills/` + MCP server in `~/.claude.json` | **Tool-mediated** — wrapper invokes MCP tools; verdict-not-data discipline | Via the wrapper skill's activation |
| **memory** | `~/.claude/AGENTS.md` (global; `~/.claude/CLAUDE.md` where there is no `AGENTS.md`), `<subtree>/AGENTS.md`, `~/.claude/projects/<slug>/memory/MEMORY.md` | **Contextual** — content injected into the agent's context at session start; Claude loads an `AGENTS.md` through its sibling one-line `CLAUDE.md` shim (`@AGENTS.md`) | Session start / per-prompt context build |

## Layer-by-layer characteristics

### Hook layer

**Strengths.** Deterministic — the host fires the hook on every matching event. No "hopefully the agent reads this" probability. Ideal for safety-critical / destructive-action-blocking logic, context injection, and post-hoc validation.

**Constraints.** Limited execution time budget (must complete in seconds). Cannot interact with the user beyond stdout/stderr and `additionalContext`. Subagents bypass parent hooks (anthropics/claude-code#43772).

**Lifecycle.**
1. Author hook in staging (`staging/hooks/`).
2. Test with synthetic stdin payload.
3. Deploy: where `~/.claude/hooks/governance-protector.js` exists, via `deploy_hook.sh` (requires governance-pause marker fresh <30 min); otherwise show the person the change and write it on their yes. No Node: use a prompt hook, which needs no script (see `per-layer/build-hook.md`).
4. Restart Claude Code session to load.

**Failure modes.**
- Throws on bad input → kills downstream hooks.
- No kill-switch → broken hook blocks the entire session.
- Broad matcher → fires on every tool call, slowing the session.

### Rule layer

**Strengths.** Plain markdown — easy to author, review, and version. Reads as a contract you can audit. Friction log surfaces violation patterns over time.

**Constraints.** Adherence-based, not enforcement-based. The agent CAN ignore a rule under context pressure. A verbose instruction body still documents behavior; it does not enforce it.

**Lifecycle.**
1. Author rule in staging (`staging/rules/`).
2. Deploy to the rule home (see `forge/references/per-layer/build-rule.md`). Without a rule router, that is the last step: steps 3 and 4 are for a rule router only.
3. Wire conditional loading with a trigger plus a plain-path pointer in the applicable `AGENTS.md`. Keep every sibling `CLAUDE.md` as the one-line `@AGENTS.md` import shim.
4. Create initial friction log file at `~/.claude/rules-audit/<rule-slug>-friction-log-YYYY-MM.md`.

**Failure modes.**
- No exemption clause → rule violated in legitimate edge cases.
- No friction log or `/forge track` record → can't tell if the rule is working.
- Multi-step procedure body → that's a SKILL, not a rule.

### Skill layer

**Strengths.** Activation by natural-language intent (description matching). Progressive disclosure: SKILL.md (orchestration) + references/ (depth) + scripts/ (execution). Works across the catalog — one skill can compose with others.

**Constraints.** Description specificity matters — vague descriptions create ambient-fire across 5+ skills. Skill body bloat (>500 lines) hurts comprehension. Skills don't persist between sessions (use MEMORY for that).

**Lifecycle.**
1. Architect via `forge-architect` (tier, sub-skills, references).
2. Write via `forge-skill-writer`.
3. Validate via `forge-validator`.
4. Register in plugin manifest + install via `install.sh`.
5. Restart Claude Code session.

**Failure modes.**
- Ambient-fire failure mode — 5+ skills fire on the same prompt due to vague descriptions.
- Body bloat — refactor content into references.
- Premature tier escalation — start Tier 1, evolve up as needed.

### Agent (sub-agent) layer

**Strengths.** Context isolation — sub-agents have their own context window, so heavy work doesn't pollute the parent. Parallel dispatch enables N-way independent work. Restricted tools force focus.

**Constraints.** Sub-agents **bypass parent hooks** (anthropics/claude-code#43772) — output discipline must be embedded inline in the system prompt. Cannot communicate with the user mid-task; only the final result returns to the parent.

**Lifecycle.**
1. Architect: single responsibility, minimum tool list, model + effort.
2. Write via `forge-agent-writer` (embeds discipline reminders inline).
3. Validate via `forge-validator` (post-writer, hooks active, catches violations).
4. Deploy to `~/.claude/agents/<name>.md` or plugin-bundled.

**Failure modes.**
- Broad tool list — defeats the focused-context advantage.
- Missing embedded discipline — output drifts (file paths wrong, frontmatter incomplete).
- Single agent doing 2+ jobs — split into specialists.

### MCP layer (wrapper skills)

**Strengths.** Bridges Claude Code to any external service (Sanity, Stripe, Context7, Cloudflare, etc.) via the MCP protocol. Wrapper-skill pattern adds verdict-not-data discipline on top of the raw API.

**Constraints.** Requires the underlying MCP server to be registered separately in `~/.claude.json`. MCP server outages break the wrapper completely without a fallback path.

**Lifecycle.**
1. Verify the MCP server exists for the target service.
2. Author wrapper skill in `staging/mcp-wrappers/`.
3. Register the underlying MCP server in `~/.claude.json`.
4. Publish the wrapper skill via plugin manifest.

**Failure modes.**
- Listing all server tools in `allowed-tools` — defeats the wrapper purpose.
- Dumping raw JSON to the user — violates verdict-not-data discipline.
- No fallback — outage breaks the wrapper completely.

### Memory layer

**Strengths.** Cross-session persistence. Three surfaces (global / per-subtree / per-project) cover most use cases. Auto-memory taxonomy (user / feedback / project / reference) gives entries the right shape.

**Constraints.** Memory pollutes future sessions if mis-scoped. Project-type entries decay fast (90+ days = likely stale). MEMORY.md is an index file, not an entry container — bodies go in sibling files.

**Lifecycle.**
1. Identify scope (global / subtree / per-project).
2. Identify type per auto-memory taxonomy.
3. Author entry; for feedback/project include **Why:** and **How to apply:** lines.
4. Deploy: edit the applicable `AGENTS.md`, or write a sibling memory file and add its `MEMORY.md` index entry.

**Failure modes.**
- Conversation-only state saved as memory — pollutes future sessions.
- Content in MEMORY.md directly — bodies belong in sibling files.
- Relative dates ("Thursday", "next week") — must convert to ISO 8601.
- Stale project-type entries — review monthly, decay aggressively.

## Precedence when buckets overlap

When two buckets could apply, prefer **HOOK > SKILL > RULE**:

- Safety-critical behavior → HOOK (deterministic enforcement beats probabilistic adherence)
- Multi-step procedural workflow → SKILL (composition + activation by intent)
- Declarative constraint with no enforcement need → RULE

Memory is orthogonal — anything cross-session-persistent is MEMORY regardless of the other classification. MCP wrappers are technically SKILL-shaped components; the distinction is the verdict-not-data discipline.

## Loops: a composite, not a seventh layer (2026-10-02)

A **loop** is logic that runs, repeats or advances a stage without a prompt per step. It is a composition: a trigger (a launchd job, a scheduled task, a ritual-fired card, or an explicit `/goal` / `/loop`), a runner, a prompt, usually a skill, a heartbeat and its reader, and a path back to the operator. Its parts live in several layers plus the repo that owns the work, so it has no single home and no single template. Forge treats it as a **frame**: triage asks the loop question first, then each part goes through the six layers.

Forge's verbs for a loop are `triage`, `plan` (writes a loop spec), `build` (the glue only: prompt file, plist, registry row, and a close-out gated on `loop_receipt.py`) and `review` (audits a live loop). Forge does not generate a loop's runner; the owning repo or the shared loop runner does. Start at `per-layer/triage-loop.md`; the doctrine lives in `forge/references/loop-design/`.

## Defense-in-Depth: layering for one outcome

A single behavioral outcome can be defended at multiple layers. The strongest discipline pattern uses three:

- **HOOK** — deterministic enforcement (catches the actual violation in real time)
- **SKILL** — procedural reminder during the relevant workflow
- **RULE** — declarative documentation for adherence + audit trail

Example: a file-references discipline (no broken file links in chat) combines:
- A `file-references.md` rule in the rule home (declarative)
- A `link-hint.js` PostToolUse hook (deterministic annotation)
- Future: a Stop-hook link validator (deterministic enforcement)

See [[defense-in-depth]] for the full operating frame.

## Cross-references

- [[bucket-decision-tree]] — Harness-Advisor logic deep-reference (Phase-0 routing)
- [[defense-in-depth]] — when to layer enforcement across multiple buckets
- [[anatomy]] — skill-layer file structure
- [[hooks-reference]] — hook-layer event catalog
- [[publish-pipelines]] — per-layer deployment mechanics
- [[eval-strategy]] — per-layer eval approach
