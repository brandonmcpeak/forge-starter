---
release: core
type: REFERENCE
status: Active
version: 1.0
tags: [forge-eval, decision-graduation, evals, trust-ladder, selective-automation, hitl]
usage: "Doctrine for forge-eval's decision-graduation mode: how an operator's logged decisions become golden / edge / adversarial cases, and how a routing rule earns auto-apply class by class. Read before writing a domain manifest or running an eval build."
---
# Decision graduation: method

**What it is.** A mode of `forge-eval` that reads a log of decisions an operator made, sorts them into golden / edge / adversarial cases, and tests a proposed routing rule ("auto-apply this kind of decision, escalate that kind, block the rest") against what the operator actually decided. A kind of decision graduates to auto-apply only on the operator's yes. One harmful case sends it back, automatically.

**What it is not.** Not a component eval (those replay prompts against a skill or hook; see `../eval-strategy.md`). Not a general autonomy framework: it graduates one operator's decisions in one domain, one class at a time, from that operator's own logged evidence. Nothing in it ever goes silent: the furthest it goes is "acts, and shows each act with its undo".

## 1. Two sets of three, never merged

| Set | The three | Describes | Meaning |
|---|---|---|---|
| **Tiers** (the eval set) | golden · edge · adversarial | past decisions, sorted | Golden: clear, right answer known. Edge: near a line, or a preference call, or the outcome still open. Adversarial: acting alone would have been wrong. |
| **Zones** (what the system does) | auto-apply · escalate · block | a new decision, routed | Auto-apply: do it and show it. Escalate: a reviewer looks, then the operator decides. Block: never automatic. |

Tiers sort past cases; zones route new ones; a routing rule is scored by **replaying it over the tiered cases**. A correct rule sends golden cases to auto-apply, edge cases to escalate, and **never** an adversarial case to auto-apply. "Auto-apply on the boundary" mixes the two sets; the boundary is exactly where a case escalates.

Industry names: **selective automation** (also abstention, confidence-gated routing). Two numbers carry the trade-off: **precision** (when it acts alone, how often it matches the expert) and **coverage** (how much work it takes off the expert). The usual ladder is human-in-the-loop (approve each) → human-on-the-loop (it acts, the human sees each act and can undo) → out of the loop. This method stops at on-the-loop.

## 2. The decision-log contract: roles, not field names

A domain keeps its own log. It writes a **domain manifest** (`<domain repo>/config/decision_graduation/<decision>.manifest.yaml`, schema `forge/assets/decision-graduation/domain-manifest.schema.json`, template beside it) that maps its fields onto roles. Nothing is renamed.

| Role | Why it is required |
|---|---|
| `case_id`, `object_id` | one case = one decision on one object |
| `card_id`, `card_position` | the sitting. Cases on one card are not independent (same sitting, shared checks, order-dependent budgets), so **counts use distinct cards** |
| `decided_at`, `proposed_at`, `recorded_at` | `recorded_at` is the write-time stamp the pre-registration proof compares against |
| `inputs` | every value the recommender reads, complete enough to **replay** it |
| `recommended_action`, `recommended_amount` | the system's pick, structured (never only a sentence) |
| `policy_hash` | hash of the recommender's source plus the constants it reads, taken from the working tree at proposal time (not a file's git revision: that moves on unrelated edits and misses uncommitted ones) |
| `operator_action`, `operator_amount` | what the operator chose, structured |
| `operator_reasoning_verbatim` | the operator's words. Never paraphrased: the paraphrase is what the evals would learn from. May be empty |
| `recommendation_shown` | whether the pick (and any pass/fail marks) was visible before the answer; always written |

Optional roles: `forced` (no legal alternative existed; excluded from scoring and from the trigger), `auto_applied` (excluded from the trigger and from agreement), `outcome`, `outcome_closed_at`, `harm`, `disagreement_label`, `undone`, `undo_reason`, `reviewer_action`, `reviewer_lineage`, and extra pick fields named `recommended_<x>`.

The manifest also declares: the checks with thresholds and **margin bands** (default: within 10% of the threshold, relative; a check whose healthy range sits close to its threshold gets a tighter band, stated with its reason), **harm sentinels** over the outcome, the **amount tolerance**, the **bar** (minimum distinct cards, minimum agreement, maximum harm), the **write-tier floor** per action and any ask-first rules, the deference mode, the classes, and where the trigger lives (`trigger.declared_in`; numbers are not restated, so there is one copy).

**Do these before the first decision is logged; none can be backfilled:** one row per object, the pick as structured fields, a policy hash, `recommendation_shown`, and forced holds kept out of the log.

## 3. Classes: pre-registered vs discovered

A **class** is a deterministic predicate over a case, evaluated by code, never by a model. It may read only `inputs.*`, `recommended_*`, `object_id` and the client: **never an operator field and never an outcome**, because a class drawn on the answer scores 100% on it. Every case falls in at most one class; overlap fails the whole rule (checked on every real case and on the manifest's `probe_cases` before any real case exists).

- **Pre-registered** classes are committed in the manifest **before the first real decision**. All their cases count. Each carries `class_hash` (its predicate plus every threshold and band it reads) and `defined_at`.
- **Discovered** classes are proposed by an eval build, most often from the operator's written reasons. They start in **shadow**: only cases recorded after their definition count, at the same bar.
- **An edited class is a new class.** Any change to its hash (a moved band, a new condition, the name kept) restarts its count.
- **Graduation is scoped to the clients in its evidence.** Evidence earned on one account does not travel to another; out-of-scope cases escalate until that client has its own count.

**The proof is git, not a promise.** At every build the scorer finds the first commit whose manifest carries the class's current hash and counts only cases recorded after it.

## 4. Tiers, recomputed every build

| Tier | Rule |
|---|---|
| golden | operator picked the recommended action within tolerance, no input in a margin band, outcome window closed and no harm sentinel tripped |
| edge | a preference disagreement, OR an input in a margin band, OR the outcome window still open |
| adversarial | a risk disagreement, OR a harm sentinel tripped, OR acting alone would have been wrong |
| excluded | forced and auto-applied rows |

A late outcome re-tiers: a golden case whose outcome later trips a sentinel becomes adversarial and harmful for its class (a demotion if the class is graduated). Any cached tier in the log is a cache; the scorer recomputes from scratch.

**Risk vs preference.** An eval build's model pass proposes a label from the operator's verbatim reason. **An empty reason is risk.** An unconfirmed label is treated as risk. The operator confirms labels in a separate question that comes **before any agreement rate is shown**, because confirming after seeing that "preference" would graduate a class rewards calling things preference.

## 5. Scoring: replay the rule over the log

`decision_graduation.py score` reports per class: distinct cards and rows, agreement (a card agrees only if every one of its rows in the class agrees), the **Wilson 95% lower bound**, harmful cases, the de-bias evidence, rubber-stamp signals, coverage, cards removed per month, client scope, observed input range, and the case ids behind each number.

**Hard failures for the whole rule:** an adversarial case in a class routed to auto-apply; an ask-first or irreversible action routed to auto-apply; overlapping classes.

**Read the lower bound, not the rate.** 14 of 15 is 93% but only shows the true rate is above about 70%; 15 of 15 only shows above about 80%; zero harm in 15 still allows a harm rate up to about 20% (the rule of three). A small bar is acceptable only when the automated act is small, reversible, shown with its undo, scoped to one client, and demoted on the first harm. Every report prints this.

**Replay under a new policy.** Because every case carries every input, any version of the recommender can be re-run over the whole log (the domain supplies the replay command). A shown case was anchored on the old pick, so under a new rule it counts only where the new pick equals the old one; blind cases always count. A policy change re-scores old cases instead of discarding them.

## 6. Promotion, demotion, suspension

```
observe ── approve-each ── proposed ──[operator yes]──► graduated (do + show)
               ▲                              │
               └──── demoted ◄─[harmful case]─┤   automatic
               suspended ◄─[recommender changed / input out of range / client out of scope]   automatic
```

- **Promotion is always the operator's yes, one class at a time,** through a Fork in the eval-build stream. The scorer writes `routing.proposed.yaml`; on the yes, the class is merged into `routing.yaml` with `approved_by`, `approved_on`, the fork reference and the build id. The domain's runtime reader refuses a graduated class without those stamps.
- **Eligible to propose** only when: n distinct cards ≥ the bar, agreement ≥ the bar, zero harm, de-bias evidence passes, no action in the class is ask-first or irreversible, no overlap, every disagreement label confirmed, and the class hash current.
- **Demotion is automatic** on one harmful case, one undo of an auto-applied case with a risk reason or no reason, or one auto-applied case whose outcome annotation is overdue. A preference undo counts against the rate at the next run.
- **Nothing fails silently.** Each auto-applied case gets a dated outcome annotation with an expiry; the domain's per-cycle `check` reads them and demotes on an overdue one.
- **Suspension is automatic** on a policy-hash change, an input outside the range the evidence covered, or a client outside scope. Suspended cases escalate; the class re-scores by replay.
- **Re-runs:** every further multiple of the domain's threshold, the domain's periodic review for any graduated class, and immediately on a demotion.

**The write tier is the floor.** Graduation only removes gates the operator added above the domain's own write-tier rules. A graduated act is "do + show", never silent; an action the domain marks ask-first can never join a graduated class.

## 7. The boundary pass ("higher reasoning")

- **Only after a first graduation.** While every case already goes to the operator, a reviewer adds cost and no protection.
- **Different lineage first,** a same-lineage reviewer (labelled as such) when that lane is down.
- **It may only tighten.** The router fixes the zone **before** the reviewer runs; the reviewer's output is parsed into `note`, `hold` or `block`, and anything else is dropped and logged. It can never turn an escalate into an auto-apply. Its note is phrased as risks, not a verdict, and escalated cards follow the same deference schedule.
- **Graduating the reviewer** is a separate yes, scored by the same method on its logged picks.

## 8. The trigger

Threshold on append plus a dated backstop, written by the domain's own log writer and surfaced through the domain's existing attention path (never a new surface per domain). The eval build is a human stage, so it **expires**: a build row not run within 14 days shows as overdue on the next cycle; the run, not the row, marks it done.

## 9. Guardrails (see `../guardrails.md`)

| Risk | What stops it |
|---|---|
| **Rubber-stamp** (the operator approves everything, so agreement measures nothing) | approved-as-proposed and empty-reason rates printed on every graduation question; **no de-bias evidence = ineligible, never "not applicable"** |
| **Explanation-induced deference** (the pick anchors the operator) | a **blind schedule**: every Nth card, fixed by its sequence number, shows raw values with thresholds named, no pass/fail marks (the pick follows mechanically from them), no pick and no recommended label; the pick is revealed and logged after the answer. Eligible only with enough blind cards and none disagreeing. Or canaries: a deliberately wrong pick that never executes, eligible only if every canary was caught |
| **In-sample fitting** (classes drawn around the answers) | pre-registration with `class_hash`, proven from git; discovered or edited classes count only after their definition |
| **Evidence that does not travel** | scope = clients in the evidence |
| **Drift after graduation** | suspension, replay re-score, re-runs, demotion on first harm or overdue outcome |
| **Graduating by "crosses a line" instead of work removed** | every proposal carries coverage and cards removed per month; classes are offered in that order |
| **Synthetic thresholds before real data** | scorer fixtures test arithmetic and gates only; no class, band or bar is tuned on them |

## 10. Files

- Run procedure: `eval-build-procedure.md`. Scorer: `forge/scripts/decision_graduation.py` (and its tests). Schemas and templates: `forge/assets/decision-graduation/`. Eval-set kind: `_meta.kind: decision-graduation`, linted by `forge/scripts/eval_lint.py`.
- Composes with `../assessment-instrumentation.md` (this is Mechanism C, built for operator decisions) and `../eval-strategy.md`.
