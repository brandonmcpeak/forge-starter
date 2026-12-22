---
release: core
---
# Eval for hook components

## When this applies
Run assertion-replay against a hook script using synthetic stdin payloads.

## Inputs needed
- The hook script path
- The eval set: each entry is `{stdin: <json>, expected_stdout: <json>, expected_exit: <int>}`
- The matcher to test against

## Step-by-step
1. Build the eval set covering: happy-path, edge cases, error cases, kill-switch path.
2. For each entry: pipe stdin → script, capture stdout + exit code.
3. Assert stdout matches expected (structural equality on the JSON).
4. Assert exit code matches expected.
5. Aggregate pass/fail; emit eval_metadata.json and grading.json.

## Pitfalls
- Eval sets that test only happy-path — kill-switch and error-handling paths matter.
- String-comparing stdout instead of JSON-structural — whitespace differences trip strict equality.
- Forgetting to test the no-op path — kill-switch must emit `{}` cleanly.

## See also
- [[plan-hook]]
- [[review-hook]]
- [[eval-skill]]
