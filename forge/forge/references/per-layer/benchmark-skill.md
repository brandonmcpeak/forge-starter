---
release: core
---
# Benchmark for skill components

## When this applies
Run N-trial variance analysis on skill pass rate, latency, and token consumption.

## Inputs needed
- The skill path
- The eval set (reuse from eval-skill)
- N (trial count, default 5-10)

## Step-by-step
1. Spawn N parallel executors per eval entry.
2. Capture pass/fail, wall-time, token consumption per trial.
3. Compute mean + stddev + outliers per eval entry.
4. Emit benchmark.json with per-entry stats + aggregate.
5. Flag noisy skills (high stddev) for re-design.

## Pitfalls
- Single-trial benchmarks — variance is invisible.
- Running benchmarks with non-deterministic external inputs (live data) — noise dominates.
- Token-counting that excludes system prompt / hook context — under-counts real cost.

## See also
- [[eval-skill]]
- [[review-skill]]
