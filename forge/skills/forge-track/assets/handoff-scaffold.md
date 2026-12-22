---
release: core
---
# Graduation handoff scaffold (template)

The `check` command fills this from the `evaluate_gate.py` verdict when the gate fires, and
writes it as `HANDOFF_<capability>-graduation_<YYYY-MM-DD>.md` next to the capability (or in
the run dir). It composes the `handoff` skill/convention — it does not replace it. Replace
every `{{...}}` slot.

```markdown
---
type: HANDOFF
title: Graduate {{CAPABILITY_ID}} — integrate learnings + flip the maturity flag
date: {{YYYY-MM-DD}}
from: forge-track graduation fire (deterministic gate met)
to: a fresh {{consolidation | forge-evolve}} chat
capability: {{CAPABILITY_ID}}
ledger: {{LEDGER_PATH}}
aiops_signal: {{TICKET_REF_OR_NONE}}
---

# HANDOFF — graduate {{CAPABILITY_ID}}

## BLUF

`{{CAPABILITY_ID}}` crossed its graduation threshold: **{{CLEAN_COUNT}}/{{MIN_CLEAN}} clean,
independently-attested runs, no new harness refinement**. This handoff runs the
integration/graduation pass: consolidate the run-record learnings, make the maturity change
(e.g. flip EXPERIMENTAL → default), and confirm the loop can close.

## The evidence (from the deterministic gate — not a self-report)

| run_id | terminal | refinement | attestation | verdict |
|--------|----------|------------|-------------|---------|
{{PER_RUN_TABLE_ROWS}}

- Gate: `{{GRADUATION_GATE_STRING}}` (machine: `clean_count >= {{MIN_CLEAN}}`)
- Ledger (single source of truth, pointer not copy): `{{LEDGER_PATH}}`
- Rejected/pending runs deliberately excluded from the count: {{EXCLUDED_SUMMARY}}

## Key decisions already made

1. Graduation is gated on **independently-attested** clean runs — self-report alone never
   counted (design law #2). Confirm the attestations still hold before flipping the flag.
2. This is a per-capability, lifecycle-bounded event that leaves a thin pointer in the
   ticket queue where one exists ({{TICKET_REF_OR_NONE}}) — do not copy the run history into it.

## Next step

1. Read the ledger + the capability's own learnings/design doc.
2. Do the maturity change (the flag flip / promotion the graduation implies).
3. Distil any Tier-2 harness-refinements the runs surfaced (the signal tier), if not already.
4. Verify the change; record a final attestation if the graduation itself needs sign-off.
5. **Close the loop (the confirmed commit — run ONLY now, after the change is made + verified):**
   ```bash
   python3 ~/.claude/skills/forge-track/scripts/emit_signal.py \
     --capability {{CAPABILITY_ID}} --run-ids {{CLEAN_RUN_IDS}} --what-changed "{{WHAT_CHANGED}}"
   ```
   This records the graduation (stops the gate re-firing) and leaves a thin pointer in the ticket queue, where one exists. It
   refuses if the gate isn't genuinely met — so if you decided NOT to graduate, simply don't run
   it; the gate stays armed for a future run.

## Resumption prompt

Integrate the graduation of `{{CAPABILITY_ID}}` per its forge-track ledger at
`{{LEDGER_PATH}}` and this handoff. The deterministic gate has already fired
({{CLEAN_COUNT}}/{{MIN_CLEAN}} clean attested runs). Make the maturity change it implies,
distil remaining Tier-2 learnings, verify, and confirm the graduation record landed.

🤖 Model: {{MODEL}} | Effort: {{EFFORT}} 🔧
```
