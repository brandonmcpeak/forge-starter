---
release: core
---
# Thinking Lenses

Eleven analytical perspectives applied during skill design and review. These lenses
prevent common design failures by forcing a structured examination of each skill from
different angles before committing to an approach.

The lenses are NOT a sequential checklist — they are a toolkit. Apply the most relevant
2–4 lenses for the skill at hand. All 11 are applied during synthesis panel review.

---

## 1. Inversion

**Ask:** What would make this skill fail? What would make it harmful?

Work backwards from the worst outcome to identify unstated requirements.

- What user action would cause the skill to produce garbage?
- What input would trigger a false activation?
- What instruction, if followed exactly, would do the wrong thing?

*High-value for:* destructive operations, skills with broad trigger phrases, any skill
that modifies files or executes shell commands.

---

## 2. Regression Questioning

**Ask:** What does this skill replace? Could it regress vs. the old approach?

Any new skill should be strictly better than whatever the user was doing before.
If there's no clear answer, the skill's scope may be wrong.

- What did the user do before this skill existed?
- In what scenario does the old approach produce better output?
- What's the minimum bar this skill must clear to justify its existence?

*High-value for:* skills that overlap with existing ones, evolutionary improvements,
automation of manual workflows.

---

## 3. Persona Lens

**Ask:** Who is actually going to use this? What do they know? What do they not know?

The skill's instructions are written for Claude, but they must produce output appropriate
for the persona who will consume that output.

- Beginner: avoids jargon, explains decisions, asks clarifying questions
- Expert: dense, terse, assumes domain knowledge, respects autonomy
- Operator: actionable, risk-aware, compliance-sensitive

*High-value for:* any skill with output formatting, explanation skills, skills that
interact directly with end-users rather than developers.

---

## 4. Second-Order Effects

**Ask:** What happens after the skill runs? What does the skill change that it isn't
aware of?

Skills don't exist in isolation. A skill that generates code changes the codebase;
a skill that sends messages changes relationships; a skill that deletes files changes
the world irreversibly.

- What does the skill modify that it doesn't track?
- Who else is affected by the skill's output?
- What's the recovery path if the skill produces wrong output?

*High-value for:* skills that write files, execute commands, send messages, or interact
with external APIs.

---

## 5. Activation Boundary

**Ask:** Where does this skill start and stop? What is NOT this skill's job?

Every skill should have a crisp activation boundary. If the skill tries to handle
everything related to a domain, it will conflict with other skills and fail to activate
cleanly.

- What is the minimal scope that solves the user's core problem?
- What should the skill explicitly refuse to do?
- What adjacent tasks belong to a different skill?

*High-value for:* broad domain skills, Tier 3–4 orchestrators, any skill where COMPOSE
was considered before CREATE.

---

## 6. Error Path

**Ask:** What does this skill do when something goes wrong?

Good skills fail gracefully. A skill that silently produces wrong output is worse than
one that fails loudly.

- What happens if the input is malformed or missing?
- What happens if an external API is unavailable?
- Does the skill surface errors in a way the user can act on?
- Does the skill know when to stop and ask vs. when to proceed?

*High-value for:* scripts and automation skills, skills with external dependencies,
any skill that processes user-provided content.

---

## 7. Prompt-Pattern Fragility

**Ask:** Does this skill rely on a prompt pattern that may not survive model improvement?

Model improvements can change behavior in ways that break clever prompt patterns.
Skills should be robust to model updates, not dependent on specific quirks.

Red flags:
- Explicit "do X unless you feel the urge to do Y"
- Very specific reasoning scaffolds ("think step by step, then list, then summarize")
- Reliance on a specific output format that the model might stop producing
- Instructions that work around a known model limit that may be fixed

*High-value for:* prompt-heavy skills, reasoning scaffolding, output-format enforcement.
Maps directly to the Evolution agent's **prompt-pattern coupling** timelessness axis.

---

## 8. Minimum Footprint

**Ask:** Is this skill asking for more than it needs?

Skills should request only the tools, access, and scope required for their job.
Broad permissions create security surface and reduce trust.

- Does the skill request `allowed-tools` beyond what it actually uses?
- Does the skill read files it doesn't need?
- Is the skill's output scoped to what the user asked for, or does it sprawl?
- Could a Tier 1 skill do this just as well as the proposed Tier 3 design?

*High-value for:* security review, skills with `allowed-tools` lists, any skill
that has elevated permissions.

---

## 9. Composability

**Ask:** Should this be a skill or a step in another skill?

Not everything needs to be a top-level skill. A capability that's only useful as
part of a larger workflow may be better as a sub-skill or a section of an existing skill.

- Is this capability called independently, or always in sequence with something else?
- Does the user ever invoke this alone?
- Would it be cleaner to extend an existing skill than to add a new one?

*High-value for:* triage COMPOSE candidates, narrow-scope utilities, skills that always
require a preceding or following step.

---

## 10. Signal-to-Noise

**Ask:** Is every instruction necessary? What can be removed?

Longer SKILL.md files are not better. Instructions that don't change Claude's behavior
add noise and reduce reliability. The most common quality failure is over-instruction.

- Remove any instruction that Claude would follow by default anyway
- Remove examples that restate the obvious
- Remove guidelines that don't prevent a real failure mode
- Remove formatting requirements that the user doesn't actually care about

Target: if you removed an instruction and Claude's output wouldn't change, the instruction
is noise.

*High-value for:* all skill review passes, skills that have grown through iteration,
any skill whose SKILL.md exceeds 400 lines.

---

## 11. Spec Authority Alignment

**Ask:** Does this skill comply with the official Agent Skills spec?

The anthropics/skills repo at github.com/anthropics/skills is the spec authority.
Any divergence from the official SKILL.md format, required fields, or frontmatter spec
is a defect — not a deliberate Forge extension.

Required checks:
- `name`, `description` in frontmatter (required)
- Description follows "Use when user says / asks / wants..." pattern
- `allowed-tools` uses valid tool names per current spec
- No fields invented by Forge (like `target`, `target-envs`) are treated as spec
  requirements — they are Forge-only extensions that must not conflict with the spec

The upstream-eval `anthropics-skills` pin exists to surface spec divergence early.
Run `/forge upstream-eval report --slug anthropics-skills` to check current alignment.

*High-value for:* all new skill builds, after any upstream-eval report from anthropics/skills,
before publish.

---

## Applying the Lenses in Practice

**During forge-plan:**
Apply lenses 5 (Activation Boundary), 9 (Composability), and 10 (Signal-to-Noise)
before committing to a design. These prevent the most common waste: building the
wrong scope.

**During forge-build:**
Apply lenses 4 (Second-Order Effects), 6 (Error Path), and 8 (Minimum Footprint)
while writing instructions.

**During forge-review (manual):**
Apply all 11. Spend the most time on whichever lens the skill type most needs.

**During synthesis panel (automated):**
Each panel agent applies its primary lenses:
- Design agent: 5, 9, 1
- Usability agent: 3, 2, 10
- Evolution agent: 7, 11 (timelessness), 4
- Script agent: 6, 8, 1
