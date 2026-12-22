---
release: core
type: REFERENCE
status: Active
version: 1.0
tags: [forge-eval, decision-graduation, eval-build, procedure]
usage: "The run steps for the eval-build stream a domain's decision-log threshold fires. Read with method.md. Run in a fresh chat on the domain's primary repo."
---
# Decision graduation: the eval-build procedure

The domain's log writer fires this stream on its own (threshold on append, or the dated backstop). It is a **human stage**: it expires 14 days after its row if not run, and the run, not the row, marks it done. Doctrine: `method.md`. Commands assume the forge checkout; `M` is the domain manifest, `R` its live routing file, `P` the proposed routing file beside it.

**What the first build usually produces** (say so up front, so it is not a surprise): no graduation (no class near the bar yet); the class map with counts; the operator's reasons mined into candidate checks; the rubber-stamp and deference readout; and a date estimate for when the likeliest classes could reach the bar.

## Steps

1. **Harvest.** `python3 forge/scripts/decision_graduation.py harvest --manifest M`. It refuses on a mapping error; fix the mapping (or the writer), never the data. Confirm the case count matches the domain writer's own count (rows vs distinct cards).
2. **Validate.** `... validate --manifest M --policy R`. A stale class hash means someone edited a class: it is now a new class, counting from its commit. Do not "fix" the hash to rescue old cases.
3. **Tier.** `... tier --manifest M` (and `--as-eval-set > <build dir>/decision-eval-set.jsonl`, then `python3 forge/scripts/eval_lint.py` on it). Tiers are recomputed from scratch; ignore any cached bucket in the log.
4. **Replay check (when the domain has a replay command).** Run it over the log and confirm every logged pick reproduces under the policy hash it was logged with. A mismatch means the inputs are incomplete: stop and fix the writer before scoring anything.
5. **Model pass** (strongest available model, highest effort). Read every disagreement and every non-empty reason **verbatim**. Propose:
   - a `risk` or `preference` label per disagreement (an empty reason is risk);
   - candidate new checks drawn from the operator's reasons;
   - any discovered class as a deterministic predicate over `inputs.*` / `recommended_*` only. **No proposal may reference a case's label or the operator's answer in its predicate.**
   Write discovered classes into `P` at status `shadow`; they count only from their commit.
6. **Score.** `... score --manifest M --policy P [--replay <picks.jsonl>]` and `... report` for the readable table. Any hard failure stops the build here: an adversarial case routed to auto-apply, an ask-first action routed to auto-apply, or overlapping classes.
7. **Cross-lineage review** of `P` and the report (a different-lineage reviewer; a same-lineage stand-in labelled as such when that lane is down). It reviews the rule, not the operator's decisions.
8. **Ask the operator, in two dependent steps** (never one):
   1. **Labels first, no rates shown.** The disagreements whose label could move a class near the bar, each with the operator's own words. Record each answer with the domain's annotate command (`disagreement_label`).
   2. **Re-score on the confirmed labels,** then one question per class proposed for graduation, ordered by cards removed per month. Each shows: n by distinct card, agreement, the **lower bound**, harmful count, the de-bias evidence, any rubber-stamp warning, the client scope, and the one-line note that the rate is not certainty. Discovered classes are offered for shadow, never for graduation.
9. **On each yes:** merge that class into `R` with status `graduated`, `scope` (the clients in its evidence), `observed_range`, `policy_hash`, `evidence` and `approval` (`approved_by`, `approved_on`, `fork_ref`, `build_id`). Append a `history` line. Stamp the cached tier on the log rows with the build id if the domain keeps one. Add or update the class's row in the autonomy register.
10. **First graduation in the domain only:** mint the build order for the runtime reader (reads `R`, auto-applies only a graduated class in scope, in range, under the same policy hash, as do + show) and for the per-cycle `check` (`decision_graduation.py check`) and the boundary reviewer. **Nothing auto-applies until that build lands.**
11. **Close the build row** in the domain's tracker with the report path as evidence. The next build fires at the next threshold multiple, at the domain's periodic review for any graduated class, or immediately on a demotion.

## Never

- Never tune a class, band or bar on the cases being scored.
- Never confirm a label after showing a rate.
- Never graduate more than the classes the operator said yes to, or beyond the clients in their evidence.
- Never let a reviewer's output move a case toward auto-apply.
