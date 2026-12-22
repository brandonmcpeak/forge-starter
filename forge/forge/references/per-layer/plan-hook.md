---
release: core
---
# Plan for hook components

## When this applies
After triage routes to HOOK, plan the script: which event, which matcher, what decision shape, what kill-switch.

## Inputs needed
- The chosen hook event (one of 7)
- The matcher regex or tool name (e.g., `Edit|Write` for tool matchers)
- Decision shape: block / allow / annotate / inject
- Kill-switch env var name
- Timeout budget (default 5-10s) — a deadlock backstop, **not** a latency budget; see step 2 axis B
- **A declared cost line on both axes**, e.g. *"adds the 31st process to every `Write`
  (~+3 ms); own runtime measured at 38 ms; emits no `additionalContext`."* Read N from live
  `settings.json`, and **time the hook**, never estimate it:
  `time (echo '<payload>' | node ~/.claude/hooks/<name>.js)`

## Step-by-step
0. **Check for Node first** (`node --version`). Not there: plan a prompt hook, which needs no script (see `build-hook.md` "No Node"), and skip steps 3 and 4. Never tell the person to install Node.
1. Pick the event from the routing table in `forge/references/hooks-reference.md`.
   **Then pick the delivery channel, using "Who sees what" in the same file.** If the user must SEE or CLICK something in chat (a link, a corrected line), the model has to write it: use `additionalContext` (or a block), never `systemMessage`. Deciding this after the design is how a plan ships a channel that cannot do the job.
2. **Size the matcher against BOTH cost axes. They are different costs with different
   danger tools, and conflating them is how a hook gets waved through.**

   🔴 **First, the mechanism — a matcher cannot be "narrow."** A Claude Code matcher is a
   regex over the **tool name only**. There is no `file_path`, argument, or path predicate
   available in `settings.json`; the form does not exist. **Every path-scoped hook
   is therefore forced to match its tool broadly and filter inside its own body.** Do not
   write "design the matcher narrowly" into a plan — it is unfollowable. Declare the cost
   on each axis instead.

   🔴 **Axis A is the one that costs. Axis B is nearly free. Budget accordingly.**
   On a setup with about 30 hooks, the hooks can inject **~30,000 tokens per session** of
   `additionalContext`, while the same hooks cost ~90 ms per `Write`. The context is by far
   the more expensive resource. **Never justify a hook by "it's fast."**

   ### Axis A — context budget (injection size × fire frequency). THE cost.

   **Classify the hook before anything else. There are two kinds and only one is expensive:**

   | kind | emits | cost | examples (one live setup) |
   |---|---|---|---|
   | **Guard** | nothing, unless it blocks | **~free on both axes** | one that stops an edit to a settings file, one that stops an unasked send, one that stops a `git clean` |
   | **Advisor / hint** | `additionalContext` on every qualifying call | 🔴 **the entire measured cost** | `link-hint`, and any hook that adds a tip or a reminder after a tool call |

   **Most hooks on `Write` are guards and inject nothing.** A silent guard is cheap and you
   may add one freely. An advisor is where the budget goes: one that adds ~300 tokens on
   every write can cost more than 10,000 tokens in a long session, much of it **the same
   instruction paragraph injected again word for word**.

   🔴 **Hard rule for any hook that emits `additionalContext`:**
   1. **Emit on a FINDING, never as a standing reminder.** The condition must be *violated*,
      not merely *applicable*. `if (errors) emit(errors)` — never `emit(the rule)`. This is
      also the canonical upstream pattern: every `additionalContext` example in the Claude
      Code docs gates on a failure. A hook that fires on every write is telling the model
      something it was told on the previous write, and the one before that.
   2. **De-duplicate across the session.** The same text injected twice is a defect. Keep a
      session-scoped marker (`~/.claude/state/…-$SESSION_ID`) and emit once, or emit only
      on change.
   3. **Consider `PostToolBatch`** — its `additionalContext` is injected **once before the
      next model call** rather than once per tool call. For anything advisory rather than
      per-file, this is the correct event.
   4. **Budget the payload.** Under ~50 tokens for anything recurring. Emit the *finding*
      (a path, a flag, one line), never the rule that explains the finding; the rule belongs
      in a rule file the model already loads.

   **HIGH-CAUTION applies to any (event, matcher) whose injection × frequency is large — not
   to `Read` specifically.** `Read` is one instance of the pattern and is called out below
   because it fires so often; **`Write` and `Edit` can cost as much.** Run the
   AskUserQuestion gate below for *any* new unconditional injector on a frequently-called
   tool, and default to not injecting at all.

   **HIGH-CAUTION: `Read` in any PostToolUse / UserPromptSubmit matcher.** Read fires
   many times per session in any non-trivial work (file exploration is dense). Every
   PostToolUse invocation that emits `additionalContext` compounds per-turn and
   accelerates autocompact pressure — possibly to the point of autocompact-thrashing
   errors. Only include `Read` if BOTH (i) the per-read injection is genuinely
   unavoidable, AND (ii) the injection is tightly scoped (a few lines max). Default
   to `Write|Edit|MultiEdit` (write-class events are much rarer per session).
   **Surface the matcher decision via AskUserQuestion BEFORE including `Read`.**
   The prompt must name the hook, the justification for including Read, the
   estimated per-Read injection size, and offer "exclude Read from matcher
   (Recommended)" as the first option. Read lands in the matcher ONLY on explicit
   user confirmation. Why: hundreds of reads in one
   session, five added lines each, are enough to fill the context.

   **Axis B — wall-clock latency (spawn × contention). Danger: ONE SLOW HOOK, not many hooks.**
   🔴 **Matching hooks run in PARALLEL, so the cost of a fleet is `max()`, not `sum()`.**
   Typical numbers on a Mac:

   | | measured |
   |---|---|
   | bare `node -e ''` spawn | **36 ms** — this is ~100% of a typical hook's cost |
   | a normal hook, incl. on hot paths where guards engage | **36–41 ms** (no body time left to remove) |
   | `Write` / `Edit` full set (30 hooks) | **~90–120 ms** per call |
   | `Bash` full set (25 hooks) | **~110 ms** per call |
   | **one additional hook** | **~2–4 ms** |

   Consequences, in the order they change a plan:
   - **Adding the Nth hook is nearly free (~2–4 ms).** Do not block a hook on fleet count,
     and do not cite "there are already N hooks on Write" as a cost argument — it is worth
     single-digit milliseconds. Declare the number for honesty, not as a veto.
   - 🔴 **Budget the hook's OWN runtime hard: a hot-path hook must stay under ~50 ms.**
     Parallel execution means one slow hook becomes the critical path for every call of
     that tool. A whole set of 30 normal hooks has a critical path of **~39 ms**; a single
     900 ms hook costs **8× that whole set by itself.** This is the only latency failure
     mode that actually matters, and it is invisible if you are counting hooks.
   - **Never do I/O with an unbounded tail on a hot path** — no network, no unbounded tree
     walk, no `git` shell-out on `Write`/`Edit`/`Bash`. Read `settings.json`-adjacent state
     and return. If the check genuinely needs slow work, do it on `Stop` (once per turn),
     not per tool call.
   - **Making a hook body "exit faster" is not an optimisation.** The spawn is the cost; a
     faster no-op is still a 36 ms spawn. The only lever is *not registering it* or
     *merging it into a hook that already runs on that matcher.*
3. Design the stdin parsing block + emit() helper. Use the template at `forge/assets/templates/hook/<event>-template.js`.
4. Name the kill-switch as `CCD_<NAME>=off` with a short-circuit at top (e.g. `CCD_GIT_CLEAN_GUARD`), or the family the setup's other hooks already use.
5. Where `~/.claude/hooks/governance-protector.js` exists, document the governance-pause-marker requirement if the hook does any write to the ~/.claude/ tree.
6. Only for a setup that also runs Cursor. Dual-harness: measure Cursor Output → Hooks before dual-naming a matcher. Import already remaps Bash → Shell. MCP in Cursor is `MCP:<tool>` not `mcp__*`. AskQuestion does not fire pre/postToolUse. Cursor-only events (`beforeShellExecution`, `beforeMCPExecution`) belong in `~/.cursor/hooks.json` (`version: 1`, `failClosed: true` on safety hooks); scripts stay in `~/.claude/hooks/`.

## Pitfalls
- No kill-switch — a broken hook with no off-switch blocks the entire session.
- Blocking when annotation suffices — prefer additionalContext (PostToolUse) over decision: block.
- 🔴 **Budgeting a hot-path hook at "< 1s".** That is **25× looser than what a normal
  hook needs** (36–41 ms). Because matching
  hooks run in parallel, a 900 ms hook that "passes" a 1 s budget single-handedly costs 8× the
  entire 30-hook fleet. **Hot-path budget is ~50 ms.** The `timeout` key is a deadlock backstop,
  not a budget.
- **Counting hooks instead of timing them.** Fleet size is worth ~2–4 ms per entry; the slowest
  single hook sets the cost. A plan that argues from "there are already N hooks on Write" is
  measuring the axis that is nearly free.
- Mutating state inside the hook beyond emit() — hooks should be near-pure functions.

## See also
- [[build-hook]] — once planned, scaffold
- [[hooks-reference]]
- [[publish-hook]] — deployment
