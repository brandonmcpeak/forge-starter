---
release: core
---
# Template: skill run-log section

Injected into a target skill's `SKILL.md` by `forge/scripts/instrument_skill.py`. The block
between the INJECT markers is copied verbatim, with `{{SKILL}}` replaced by the skill slug.
The markers and this header are NOT copied. Envelope: `forge/assets/run-log.schema.json`.

<!-- INJECT-START -->
## Run-log (the assessment substrate)

This skill is instrumented. After every invocation, append ONE JSONL line to
`~/.claude/logs/{{SKILL}}-runs.jsonl` and capture `operator_verdict` with one lightweight
end-of-run prompt ("Did this run help / neutral / make it worse?"). `unset` is fine — a
skipped verdict still logs and never blocks the re-assessment.

```bash
mkdir -p ~/.claude/logs
python3 - <<'PY'
import json, os, datetime
line = {
  "ts": datetime.datetime.now().isoformat(timespec="seconds"),
  "skill": "{{SKILL}}",
  "mode": None,                     # set if the skill is multi-mode
  "primary_metric_before": None,    # the skill's headline metric, pre-run
  "primary_metric_after": None,     # post-run
  "incident": {"hit": False, "note": ""},
  "operator_verdict": "unset",      # helped | neutral | worse | unset
  "skill_ext": {},                  # skill-specific fields
}
p = os.path.expanduser("~/.claude/logs/{{SKILL}}-runs.jsonl")
open(p, "a").write(json.dumps(line) + "\n")
print("logged ->", p)
PY
```

A paired re-assessment entry fires on `N runs OR T elapsed` and runs
`forge/scripts/reassessment_check.py` to decide promote / iterate / descope.
<!-- INJECT-END -->
