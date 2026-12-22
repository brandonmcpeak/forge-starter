# release: core
# Visual surface - graceful degradation

The full medium-pick logic for surfacing a decision across hosts that do or do not support a visual
MCP. The behavior must work everywhere; the surface adapts.

## The pick table

| Decision shape | `show_widget` present | `show_widget` absent, browser OK | nothing fancy |
|---|---|---|---|
| Simple closed fork (1 to 3 options, no body) | R1 `AskUserQuestion` chip | R1 `AskUserQuestion` chip | numbered prose ask |
| Rich decision (multiple toggles, free-text channel, must show a body) | R3 `show_widget` panel inline | R4 standalone HTML panel file | `AskUserQuestion` multi-select per cluster |
| Lived-with across the session, persistence/paste-back | R4 panel via `show_widget` saved as a file | R4 standalone HTML panel file | sequence of `AskUserQuestion` calls |
| Pure status/report (no decision) | R3 `show_widget` render | markdown in chat (or an HTML file if it is large) | markdown in chat |

## The resolution order (the wizard and any caller follow this)

1. **Determine `show_widget` availability.** The cleanest signal is the host: in Claude Code (and other
   MCP-Apps hosts) `show_widget` is available. A caller can confirm by attempting it; if the tool is
   not present, treat it as absent and fall through.
2. **Determine decision richness.** A rich decision has multiple interacting choices, needs a
   free-text "anything else" channel, or has a body the user must read holistically. A simple fork is
   1 to 3 standalone options.
3. **Apply the table.** Pick the cell. Never block on the richest surface - degrade.

## Worked examples

**Example A - adopt-list, widget present.** Phase 4 of the intake wizard. Many toggles (one per Forge
piece), defaults pre-set to the recommendation tier, a free-text channel, a compile step. Rich +
`show_widget` present → **R3 widget inline**: a card per piece with a recommended-default radio, a
notes field, a "compile my picks" button that calls `sendPrompt()` with the selected set.

**Example B - adopt-list, no widget.** Same decision, host has no `show_widget`. Rich + widget absent
→ **R4 standalone HTML panel file** written to `~/.claude/.forge-intake/adopt-panel.html`. The file
carries its own radios + a compile-to-text button (see `html-panel-fallback.md`). The user opens it,
picks, clicks compile, and pastes the block back. The wizard parses the pasted block.

**Example C - single routing fork.** "Your `~/.claude` has uncommitted changes - commit them first,
or proceed on the dirty tree?" Simple closed fork → **R1 `AskUserQuestion`** with two options
(Recommended: commit first) regardless of widget availability.

**Example D - no AskUserQuestion either.** A minimal host with neither `show_widget` nor
`AskUserQuestion` → **numbered prose ask**: state the fork, number the options, put the recommendation
first, ask the user to reply with a number.

## The honesty caveat

Generated UI is preferred most of the time but takes longer to author and can be slightly inaccurate.
That is exactly why the skip-the-widget gate (SKILL §2) and the simple-fork → chip rule earn their
keep: do not reach for a panel when a chip or a line of prose carries the decision.
