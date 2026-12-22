---
release: core
type: workshop-agenda
title: "Forge - Guided Onboarding Session"
duration: "~2 hours"
arc: "Repair-loop showcase: the system that fixes itself"
---

# Forge: guided onboarding session

**Duration:** about 2 hours
**Arc:** repair-loop showcase, the system that fixes itself
**Precondition:** the adopter has cloned the `forge` repo and run `bash install.sh` before the session. (For someone
who never opens a terminal, skip this page: give them the starter and have them say "set me up".)

This is a reusable agenda for sitting with someone and folding Forge into their existing
Claude Code setup. It works best when the adopter brings a real pain: a skill that broke, an agent that
ignores a rule, a setup they want to make consistent. Swap the example component in Beat 3 for theirs.

---

## The spine of this session

Most adopters come in with a concrete pain (a skill broke on a typo, they want consistent operation,
they want a high-powered harness as their base). The agenda is sequenced to solve that pain in the most
visible way:

1. Protect their existing work first (git-first principle)
2. Show the "AI that designs AI tools" opener (30 seconds, no setup required)
3. Fix a broken skill live using the full repair loop (the climax, this IS the product)
4. Run the integrative wizard to fold Forge into their existing harness
5. Wire up the collaborative pull-request workflow
6. Stand up their AIOps queue

Beat 3 is the hinge. Everything before it builds credibility; everything after it extends value. Do
not cut or reorder it.

---

## Beat 1: version-control their `.claude` first

**Time-box:** 10 minutes

The integrative principle: Forge enhances an existing harness, it never overwrites one.
Before touching anything, make their work recoverable. This is also the first rule of the cold-start kit.

```bash
cd ~/.claude
git init                         # if it is not already a repo
git add -A
git commit -m "snapshot: baseline ~/.claude before forge integration"
```

If it is already a repo:

```bash
cd ~/.claude
git log --oneline -5             # confirm history exists
git status                       # confirm clean, or surface what is uncommitted
```

What they see: "Before we add anything, your existing setup is safe. Every change from here is one
`git revert` away." The `git log` output showing their own history makes the principle concrete.

---

## Beat 2: lead with `/forge triage` (the 30-second "AI that designs AI tools" moment)

**Time-box:** 20 minutes

They say "I want to add behavior X." Today they guess: a skill? a rule? a hook? The Harness-Advisor
answers in 6 buckets, backed by a scoring pass against the ecosystem index.

```
/forge triage "I want Claude to always check my staging branch before merging"
```

A second intent that lands in a different bucket (and previews Beat 6):

```
/forge triage "I want to capture AI behavior issues and track them over time"
```

What they see: the system classifies the intent, recommends the right layer (hook / rule / skill /
agent / mcp / memory), and surfaces the scaffold path, without them knowing the taxonomy in advance.

If time permits, show the scoring engine directly:

```bash
python3 forge/scripts/triage_intent.py "I want to capture AI behavior issues"
```

The JSON output makes the scoring transparent. It is not a black box.

---

## Beat 3: fix a broken skill live via the full repair loop (CLIMAX)

**Time-box:** 40 minutes

The highest-signal beat. Use a real broken component from the adopter's setup (the example below uses a
`review` skill that broke on a typo). The repair loop is the product: three tools in sequence, each
verifiable, each necessary.

### Step 3a: `validate_component.py` finds the defect

```bash
python3 forge/scripts/validate_component.py ~/.claude/skills/review/SKILL.md
```

The validator checks structure, frontmatter completeness, trigger coverage, description quality, and
tool-allowlist hygiene. The output is JSON: every finding is named, located, and actionable.

What they see: "Here is the exact defect. The typo in the trigger means Claude never sees this skill
when you invoke it. The validator found it in 2 seconds."

### Step 3b: `/forge evolve` fixes triggering and scope

```
/forge evolve ~/.claude/skills/review/SKILL.md
```

The evolve sub-skill reads the validator output, proposes fixes for the triggering language and scope,
and applies them on consent. It diffs and confirms; it does not overwrite.

What they see: the trigger list is repaired, and they approved the change explicitly.

### Step 3c: `optimize_description.py` eval-iterates the description

```bash
python3 forge/scripts/optimize_description.py ~/.claude/skills/review/SKILL.md
```

The optimizer scores the description against the activation-accuracy model, proposes an improved
version, and shows the delta. The description is what Claude reads to decide whether to load the skill,
so getting it right is the difference between a skill that fires reliably and one that fires on
coincidence.

### Re-run the validator to close the loop

```bash
python3 forge/scripts/validate_component.py ~/.claude/skills/review/SKILL.md
```

Output should be clean. "Zero findings. The loop is closed." After this beat the adopter has run the
core product loop (validate, fix, optimize) on their own broken skill, producing a real fix they keep.

---

## Beat 4: run the guided integrative intake wizard

**Time-box:** 25 minutes

```
/forge-intake
```

Say "merge Forge into my setup". The wizard runs a five-step intake on their existing `~/.claude`:

1. Confirms every change can be undone (Beat 1 covered this, so it skips cleanly).
2. Reads their existing `AGENTS.md`, verifies the one-line `CLAUDE.md` import shim, then audits rules, skills, and agents.
3. Surfaces strong recommendations per Forge component (the rules they lack, the working
   notes, the handoff skill, the visual decision-surface).
4. Applies each component on explicit consent, no silent overwrites.
5. Confirms the final state and shows them what changed.

What they see: "The wizard read what you already have before recommending anything. It enhanced your
harness; it did not replace it." The contrast with conventional dotfile installers (which overwrite) is
the point.

---

## Beat 5: set up the shared-repo / PR path for collaborative skill dev

**Time-box:** 15 minutes

```bash
cd ~/forge            # or wherever they cloned it
git switch -c skill/my-new-component
/forge build --layer skill --name my-new-component
python3 forge/scripts/validate_component.py skills/my-new-component/SKILL.md
git add skills/my-new-component/
git commit -m "feat(skill): add my-new-component"
git push -u origin skill/my-new-component
gh pr create --title "feat(skill): my-new-component" --body "Validated. Zero findings."
```

What they see: "The same validate, fix, optimize loop you just ran is now the PR gate. Any component
that enters this shared repo has passed the validator. That is the quality floor for collaboration."

---

## Beat 6: stand up their AIOps queue

**Time-box:** 10 minutes

```bash
mkdir -p ~/.claude/aiops/queue/archive
cp -r cold-start/skills/forge-aiops cold-start/skills/fix-this ~/.claude/skills/
# The skill finds the log by itself. New skills appear in a new chat.
/forge-aiops log                  # log their first entry, then say "fix it" to prove the loop works
```

Test the index generator:

```bash
node ~/.claude/skills/forge-aiops/scripts/generate-index.js --queue ~/.claude/aiops/queue --check
```

What they see: "Every time something goes wrong (a skill misfires, Claude ignores a rule, an idea
surfaces mid-session) you capture it here in seconds. The queue becomes a living record of your
harness's evolution."

---

## Session close

**Time-box:** 5 minutes

```bash
cd ~/.claude && git status        # show all new files from the session
git add -A && git commit -m "session: forge integration + aiops setup"
git log --oneline -5              # the arc: baseline to integration
```

"You walked in with a broken skill and no systematic way to track AI behavior. You leave with a
self-repairing harness, a 6-layer design advisor, a collaborative workflow, and an ops queue. The git
history shows the whole arc."

---

## Time budget

| Beat | Topic | Time |
|------|-------|------|
| 1 | Version-control their `.claude` | 10 min |
| 2 | `/forge triage`: the "AI that designs AI tools" moment | 20 min |
| 3 | Fix a broken skill via the full repair loop (CLIMAX) | 40 min |
| 4 | Integrative intake wizard | 25 min |
| 5 | Shared-repo / PR workflow | 15 min |
| 6 | Stand up AIOps | 10 min |
| Close | Git snapshot + wrap | 5 min |
| **Total** | | **about 2h 05m** |

Trim to 2 hours by shortening Beat 5 (the PR mechanics are self-explanatory after Beat 3) or by running
Beat 4 faster if their existing setup is minimal.

## If a beat runs long (contingency)

- The floor is Beats 1 through 3: self-contained, and they deliver the core value without 4 through 6.
- The repair loop (Beat 3) is the one beat that cannot slip. Everything else is additive.
