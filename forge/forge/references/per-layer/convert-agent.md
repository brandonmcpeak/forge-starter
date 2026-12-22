---
release: core
---
# Convert for agent components

## When this applies
Convert a sub-agent definition to a target platform's equivalent.

## Inputs needed
- Source agent .md
- Target platform

## Step-by-step
1. Map `allowed-tools` to the target platform's tool scheme.
2. Map model + effort to the target's model catalog.
3. Re-emit system prompt with platform-specific output discipline (if different).
4. Produce compatibility report.

## Pitfalls
- Tool mapping that grants more access than the source — adds risk.
- Skipping the embedded discipline rewrite — each platform has different drift surfaces.
- Forgetting to adapt examples block — examples drive activation.

## See also
- [[review-agent]]
- [[publish-agent]]
