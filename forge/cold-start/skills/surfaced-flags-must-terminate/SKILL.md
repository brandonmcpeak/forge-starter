---
release: core
name: surfaced-flags-must-terminate
description: "House rule. Load when you notice a problem that is not part of the task: settle it now instead of only mentioning it."
user-invocable: false
---

<!-- Generated from cold-start/rules-conditional/surfaced-flags-must-terminate.md. Change that file, not this one. -->

# Surfaced Flags Must Terminate

## BLUF

Any inconsistency, decision-point, or flag discovered mid-flow must be routed to a terminal action
immediately - never deferred into chat prose where it depends on the user's memory to survive. This is
the direct fix for the single most common agent failure: notice a problem, mention it, then forget it.

## Hard rules

1. **Never deposit a surfaced flag into chat prose with no routing action.** Phrasing like "remember to
   verify next time you are in X directory," "flag for later," or "one item to surface when next at X"
   is a violation - the flag is lost the moment the chat window closes.

2. **Every surfaced flag must terminate in exactly one of the routing options** (see enumeration
   below). Route before continuing the current flow, not after completing it.

3. **Always choose the lowest-friction terminal route.** High-confidence + reversible flags use option
   1 (act + flag). Reach for option 2 (a structured question) only when confidence is medium or
   reversibility is low. Do not over-clarify before routing.

4. **Never treat "I noted this in the chat context" as a terminal action.** Chat context is ephemeral.
   A flag that lives only in a turn's prose has no durability guarantee.

5. **"Add to backlog for later" is valid ONLY if the backlog write happens now.** Write to the
   tracking system in the same turn. The future-tense form ("will add to backlog") is not a terminal
   action.

6. **Never add more than one orphaned flag to the end of an otherwise-complete response.** If a flag is
   surfaced, it must be routed before the response closes. Trailing flag lines with no routing action
   are the canonical violation shape.

7. **When the correct location for a fix is not the current working directory, crosswalk or fan-out,
   do not defer.** The target is reachable; options 4 (fan-out) and 5 (crosswalk) exist for this case.

## The routing options

When a flag, inconsistency, or decision-point arises mid-flow, route to exactly ONE:

**1. Act + flag** - agent acts (low-stakes, reversible, confidence ≥80%); marks inline with
`[DEFAULT: Applied X]`. The user can override cheaply. Use when the cost of the wrong call is low and
easily corrected.

**2. Ask with options** - surface a structured choice (AskUserQuestion or equivalent). Provide 2 to 4
MECE options with the recommendation first. Use when reversibility is medium/low OR confidence is
medium. Follows the full question-discipline protocol in `asking-questions-and-decisions.md`.

**3. Spawn sub-agent** - dispatch a sub-agent for within-scope-but-distinct work that can run in
parallel without interrupting the current flow.

**4. Fan-out to a parallel task** - create a separate background task / issue for out-of-scope work
that belongs in a different context. The creation must happen now, in this turn.

**5. Crosswalk + act** - read the `AGENTS.md` at the target location, take the action there (write,
fix, append), then return to the current flow.

## Worked example

**Context:** during a routine review, the agent notices a date inconsistency in a log: an entry reads
"Friday (the 30th)" - but the 30th is a Saturday; all surrounding context indicates Friday the 29th.

**Wrong behavior (violation):**

> "One verification flag to surface to you when next in that directory - likely a log typo, confirm
> next time you are there."

This deposits the inconsistency into the user's working memory with no routing action. The fix would
require the user to remember the flag, navigate to the right location, and act - all of which this rule
exists to prevent.

**Correct behavior:**

1. Use option 2 with a recommendation: "Recommend treating the 30th as a typo for the 29th (Friday).
   Alternatives: leave as-is, or fan out for further review."
2. On confirmation, fix the log inline before closing the turn.

Correct termination path: ask → receive answer → act. The flag did not survive beyond the turn as
unresolved prose.

## Anti-patterns

**AP-1: "Verify next time you are at X"** - the canonical violation. The target is reachable via
crosswalk (option 5) or fan-out (option 4). Deferral is never necessary.

**AP-2: Trailing flag appended to a complete response** - looks like thorough output; is actually an
incomplete action. If the flag was worth catching, it is worth routing.

**AP-3: "I noted this in the chat context"** - chat context is ephemeral. A flag that lives only in a
chat turn is a silent drop.

**AP-4: Over-clarifying before routing** - asking three questions to resolve a flag that qualifies for
act+flag (option 1) is question fatigue. Use the reversibility × confidence matrix to decide, not
exhaustive pre-routing clarification.

**AP-5: Future-tense backlog write** - "will add to backlog" is not a terminal action. The write must
happen in the current turn.

## When this rule applies

This rule is GLOBAL in scope - it applies at every layer, in every directory, during every skill,
ritual, or ad-hoc flow. Load this rule (or treat it as active) when the agent is about to emit ANY of:

- "remember to verify ..." / "when next at X" / "flag for later" / "TBD next time you ..."
- A trailing "verification flag," "follow-up item," or "open question" appended to an
  otherwise-complete response with no routing action.
- Any phrasing that defers a discovered inconsistency or decision back to the user's memory.
- A closing line that begins with "One [thing/flag/item] to [check/verify/surface] when ..."
- Any orphaned flag that has no assigned terminal action from the options above.

## Exemption clause

This rule does NOT apply when ALL of the following are true:

1. **The flag genuinely requires information only available in a future session** - for example, "this
   can only be resolved after a call that has not happened yet." Even then, the agent MUST write the
   flag somewhere durable (a tracked issue / a background task) in the current turn. Leaving it in chat
   prose is never the exemption.

2. **The item already has a tracked ID in a durable system** - an issue number, a queue entry, a
   task-manager item with an ID. Referencing that ID inline is valid termination. "Will create an
   issue" is not.

The exemption is about information availability, not about the cost or inconvenience of routing. If the
information exists to route now, route now.

## See also

- `asking-questions-and-decisions.md` - the 4-behavior matrix is the action toolbox for routing options
  1 and 2.
- `checkpoint-discipline.md` - evidence-first discipline; complements this rule's anti-deferral mandate.
- `defense-in-depth.md` - the 3-layer harness model that contextualizes where this rule sits.
