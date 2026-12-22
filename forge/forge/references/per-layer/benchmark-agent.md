---
release: core
---
# Benchmark for agent components

## When this applies
Run N-trial variance analysis on sub-agent dispatch pass rate, latency, and cost.

## Inputs needed
- The agent .md path
- The eval set
- N (trial count)

## Step-by-step
1. Spawn N parallel dispatches per entry.
2. Capture pass/fail, dispatch wall-time, token consumption.
3. Compute mean + stddev + cost-per-task.
4. Compare against alternative model/effort settings if relevant.
5. Flag for re-architecture if cost-per-task exceeds budget.

## Pitfalls
- Benchmarking with a model that's too heavy for the task — measures the wrong thing.
- Skipping cost-per-task — Opus dispatches add up fast in long sessions.
- Single-trial — variance hides regression risk.

## See also
- [[eval-agent]]
- [[review-agent]]
