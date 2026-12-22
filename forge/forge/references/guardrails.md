---
release: core
---
# Guardrails — Failure-Mode Regression Checklist

**Guardrails are regression tests, not advice.** A component that elicits, critiques, judges, discovers, or acts autonomously has known ways to fail. This file names them, sources them, and turns each into a *check that runs* — not a footnote that gets read once. Load it from `forge-review` (the guardrail-regression step), from `forge-plan` when planning any eliciting/judging/autonomous component, and as the lens set for the `ai-fde-redteam` agent.

Use it as a checklist: for the component under review, walk each mode, decide whether the component is exposed, and record PASS / FLAG / N-A with one line of evidence. The companion script `forge/scripts/guardrail_regression.py` produces that record as JSON.

## When a component is exposed

A failure mode applies when the component does any of:
- **Elicits / interviews** a human (requirements, discovery, intake) → sycophancy, anchoring, probe-drift, premature-solutioning.
- **Critiques / judges / rates** (LLM-as-judge, review panels, graders) → sycophancy, anchoring, explanation-induced deference.
- **Assists an expert** at their own task (coding, analysis) → productivity-illusion.
- **Acts autonomously** or recommends an action → premature-solutioning, escalation-boundary failure, oversight theater.
- **Graduates an operator's decisions to auto-apply** (forge-eval decision graduation) → explanation-induced deference, oversight theater, in-sample fitting. Pinned by the blind schedule, the no-de-bias-evidence-is-ineligible gate, and git-proven pre-registration (`decision-graduation/method.md` §9).

A pure deterministic transform (lint, format, validate) is usually exposed to none — record N-A and move on. Do not theater the checklist onto components it cannot fail.

## The five named modes

### 1. Sycophancy / prior-validation
- **What:** the model validates a stated belief instead of testing it — manufacturing agreement rather than truth.
- **Trigger:** any opening hypothesis or stakeholder prior shown to the model ("we think the problem is X").
- **Evidence:** a stated user belief induces agreement with incorrect beliefs at **63.7% on average across seven model families (range 46.6–95.1%)** [arXiv 2508.02087]; models flip correct→incorrect under pushback ~**14.7%** of the time [SycEval, AAAI 2025]. Root cause: RLHF rewards agreement.
- **Mitigation / check:** keep a domain expert as the decision gate; never let the component run the elicitation that produces its own acceptance criteria. For judges/graders: blind the rating from the author's stated preference. **FLAG if** the component both states a hypothesis and then confirms it with no independent falsification step.

### 2. Anchoring
- **What:** an initial framing shifts the model's entire output distribution; every downstream requirement inherits the bias.
- **Trigger:** seeding elicitation or generation with a hypothesis or an example answer.
- **Evidence:** behavioral + attributional evidence of anchoring in LLMs [arXiv 2511.05766]; the shift is **fragile across prompt designs — not fully eliminable by prompting alone**.
- **Mitigation / check:** do not seed with a hypothesis; gather before you frame. Red-team the eval set and any build/buy call against the opening framing. **FLAG if** the first prompt the component issues contains the answer it is supposed to discover.

### 3. Probe-drift (probe-failure under prompt drift)
- **What:** a generative follow-up layer stops probing surprising/unclear answers, and minor prompt edits silently kill follow-up behavior entirely.
- **Trigger:** any component that relies on generative follow-up questioning in the field, where prompts get edited over time.
- **Evidence:** AI interviewers **failed to probe surprising or unclear answers in 88% of opportunities, and minor prompt changes eliminated follow-up behavior entirely in field conditions** [arXiv 2410.01824v2; ReqElicitGym arXiv 2602.18306].
- **Mitigation / check:** any production component relying on generative follow-up needs a **regression test suite for prompt changes — unit tests for the prompt**. **FLAG if** follow-up/probing behavior has no pinned eval guarding it against prompt edits.

### 4. Productivity-illusion
- **What:** experts using the tool are *slower* while perceiving themselves as *faster*.
- **Trigger:** AI-assisted work done by a domain expert (inverts the "helps everyone" narrative — may hurt experts).
- **Evidence:** METR (16 veteran developers, 246 real tasks): AI tools made experienced developers **19% slower while they believed they were ~20% faster — a ~40-point perception gap**. (Single study, small n — direction over magnitude.)
- **Mitigation / check:** instrument the work as a measurement; compare output/time against a human-only baseline rather than assuming a speedup. **FLAG if** the component claims a velocity gain it does not measure.

### 5. Premature-solutioning
- **What:** jumping to a build/solution before the problem is decomposed and intent is aligned. "Premature solutioning, not weak models, is the killer."
- **Trigger:** feasibility/solution steps; "just ship and iterate" used as a substitute for problem decomposition.
- **Evidence:** RAND root-cause study: misunderstanding intent is the **most common** cause of AI-project failure; technology limits are the **least** common actual barrier. McKinsey 2025: teams seeing real returns were **2× more likely to redesign workflows before selecting tools**.
- **Mitigation / check:** require intent alignment + a correctness pre-mortem (see `forge-plan` Step 3.5) before scaffolding. **FLAG if** the component proposes a solution before stating what "correct" means.

## Additional modes (carry, lighter weight)

- **Explanation-induced deference** — confident AI rationale reduces human scrutiny (the *human* defers; distinct from sycophancy). Treat the precise "~87%" figure as soft; the direction is well established. Check: does a human gate exist that is empowered to overrule a confident-sounding output?
- **Oversight theater / rubber-stamp HITL** — a human "in the loop" who lacks domain authority or context rubber-stamps flawed output; "necessary but not sufficient." Check: is the gate a *domain expert with authority to overrule*, or decoration?
- **POC trap** — a pilot that answers "does the tech work?" when production needs "can this run sustainably at volume with governance?" Check: are the acceptance criteria production-shaped, not demo-shaped?
- **Implicit-requirement under-elicitation** — LLMs elicit **fewer than half** of implicit requirements even with sophisticated prompting; structural, not a scale-will-fix-it gap. Check: is there a human harvest step for the implicit half?
- **In-sample fitting** — a rule or class drawn after seeing the answers can be drawn around exactly the cases that were approved, and then scores 100% on them. Common wherever a routing rule, threshold or band is tuned on the same decisions it is scored on. Check: was the class (predicate, thresholds, bands) on record, hashed and committed, before the cases that support it? A class edited after seeing cases is a new class that counts only later cases. Fixtures may test arithmetic, never tune a number.
- **Verification tax** — the time cost of checking AI work; trust declines as usage rises; AI-initiative abandonment **nearly tripled to 42% in 2025**. Check: is the cost of verifying the component's output accounted for, or assumed away?

## How this composes with the rest of Forge

- **`forge-review`** runs the regression step against this list and records PASS/FLAG/N-A per mode.
- **`forge-plan`** Step 3.5 (correctness pre-mortem) is the upstream gate that prevents mode 5 (premature-solutioning).
- **The eval set** (`eval-strategy.md` acceptance-layer doctrine) is where modes 1–3 get pinned: an adversarial-tier entry per applicable mode makes the guardrail falsifiable instead of advisory.
- **`ai-fde-redteam`** dispatches these as adversarial lenses on a component's design + eval set.

## Sources

- Sycophancy: *When Truth Is Overridden* — arXiv 2508.02087 (2025); *SycEval* — AAAI/AIES 2025.
- Anchoring: *Anchors in the Machine* — arXiv 2511.05766 (2025).
- Probe-drift: *AI Conversational Interviewing* — arXiv 2410.01824v2 (2024); ReqElicitGym — arXiv 2602.18306.
- Productivity-illusion: METR developer study (July 2025).
- Premature-solutioning: RAND, *Root Causes of Failure for AI Projects* (2024); McKinsey State of AI (2025).
- Escalation architecture: Stanford Digital Economy Lab, *Enterprise AI Playbook: 51 Deployments* (median 71% gain on escalation-based models).
