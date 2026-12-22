---
release: core
---
# Eval for skill components

## When this applies
Run prompt-replay against a skill to verify triggering accuracy, workflow correctness, and output quality.

## Inputs needed
- The skill path
- The eval set: `{prompt: <str>, should_trigger: <bool>, expected_steps: [<str>], expected_output_shape: <str>}`

## Step-by-step
1. Build the eval set covering: 5-10 trigger phrases, 3-5 should-NOT-trigger phrases, 3-5 edge cases.
2. Spawn `forge-executor` per entry to replay the prompt in a fresh context.
3. Spawn `forge-grader` to score against assertions.
4. Spawn `forge-analyzer` to surface patterns in failures.
5. Optionally `forge-comparator` for blind A/B against a prior version.
6. Emit eval_metadata.json + grading.json + feedback report.

## Pitfalls
- Eval sets that test only positive cases (should-trigger) — over-triggering is invisible without negatives.
- Eval sets with prompts the grader can't deterministically grade — assertions must be testable.
- Forgetting to bound the test surface — full-skill eval ≠ targeted regression eval.

## See also
- [[plan-skill]]
- [[review-skill]]
- [[benchmark-skill]]
