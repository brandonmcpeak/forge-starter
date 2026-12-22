#!/usr/bin/env python3
# release: core
"""
Purpose: Read an assessment-instrumented skill's run-log and decide promote / iterate / descope.
Input: Path to ~/.claude/logs/<skill>-runs.jsonl (one JSON object per line; envelope =
       forge/assets/run-log.schema.json).
Output: JSON verdict with the evidence summary.
Usage: python3 scripts/reassessment_check.py <runs.jsonl> [--min-runs N] [--by-date YYYY-MM-DD]
                                            [--today YYYY-MM-DD]

The re-assessment gate for assessment-instrumented skills. Fires when EITHER the
run count reaches --min-runs OR today >= --by-date. 'unset' verdicts are treated as no-signal
(never a failure); the answered/total ratio is reported so thin evidence is visible.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from typing import Any, Dict, List

VERDICTS = ("helped", "neutral", "worse", "unset")


def _parse_log(path: str) -> Dict[str, Any]:
    runs: List[Dict[str, Any]] = []
    malformed = 0
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for raw in fh:
                raw = raw.strip()
                if not raw:
                    continue
                try:
                    obj = json.loads(raw)
                except json.JSONDecodeError:
                    malformed += 1
                    continue
                if isinstance(obj, dict):
                    runs.append(obj)
                else:
                    malformed += 1
    except FileNotFoundError:
        return {"error": "log not found: " + path}
    return {"runs": runs, "malformed": malformed}


def _summarize(runs: List[Dict[str, Any]]) -> Dict[str, Any]:
    tally = {v: 0 for v in VERDICTS}
    incidents = 0
    deltas: List[float] = []
    for r in runs:
        v = r.get("operator_verdict", "unset")
        if v not in tally:
            v = "unset"
        tally[v] += 1
        inc = r.get("incident") or {}
        if isinstance(inc, dict) and inc.get("hit"):
            incidents += 1
        before = r.get("primary_metric_before")
        after = r.get("primary_metric_after")
        if isinstance(before, (int, float)) and isinstance(after, (int, float)):
            deltas.append(float(after) - float(before))
    total = len(runs)
    answered = total - tally["unset"]
    return {
        "total_runs": total,
        "answered": answered,
        "answered_ratio": round(answered / total, 3) if total else 0.0,
        "verdicts": tally,
        "incident_rate": round(incidents / total, 3) if total else 0.0,
        "metric_delta_avg": round(sum(deltas) / len(deltas), 3) if deltas else None,
    }


def _decide(summary: Dict[str, Any], trigger_fired: bool):
    if not trigger_fired:
        return "watching", "Trigger not yet reached; keep accumulating runs."
    total = summary["total_runs"]
    answered = summary["answered"]
    tally = summary["verdicts"]
    incident_rate = summary["incident_rate"]
    if total == 0:
        return "iterate", "No runs logged. Instrumentation may not be firing; verify the run-log write."
    if answered == 0:
        return "iterate", ("Runs logged but zero operator verdicts (all unset). Signal absent, "
                           "not negative; prompt for verdicts or simplify the verdict capture.")
    helped_rate = tally["helped"] / answered
    worse_rate = tally["worse"] / answered
    if worse_rate >= 0.4 or (helped_rate < 0.25 and answered >= 3):
        return "descope", ("helped_rate={:.2f}, worse_rate={:.2f} over {} answered runs — not "
                           "earning its keep; narrow or retire.").format(helped_rate, worse_rate, answered)
    if helped_rate >= 0.6 and worse_rate <= 0.1:
        if incident_rate >= 0.3:
            return "iterate", ("Value is clear (helped_rate={:.2f}) but incident_rate={:.2f} is high "
                               "— fix guardrail incidents before promoting.").format(helped_rate, incident_rate)
        return "promote", ("helped_rate={:.2f}, worse_rate={:.2f}, incident_rate={:.2f} — clear value; "
                           "graduate / lock in.").format(helped_rate, worse_rate, incident_rate)
    return "iterate", ("Mixed signal (helped_rate={:.2f}, worse_rate={:.2f}) — evolve via "
                       "/forge evolve and re-assess.").format(helped_rate, worse_rate)


def main(args: argparse.Namespace) -> Dict[str, Any]:
    parsed = _parse_log(args.logfile)
    if "error" in parsed:
        return {"error": parsed["error"], "recommendation": "iterate",
                "rationale": "Run-log missing — cannot assess; verify instrumentation."}
    summary = _summarize(parsed["runs"])
    summary["malformed_lines"] = parsed["malformed"]
    today = args.today or date.today().isoformat()
    count_fired = summary["total_runs"] >= args.min_runs
    by_date_fired = bool(args.by_date and today >= args.by_date)
    trigger_fired = count_fired or by_date_fired
    reason = []
    if count_fired:
        reason.append("run-count {} >= {}".format(summary["total_runs"], args.min_runs))
    if by_date_fired:
        reason.append("today {} >= by-date {}".format(today, args.by_date))
    if not trigger_fired:
        reason.append("neither {} runs nor by-date {} reached".format(args.min_runs, args.by_date or "(none)"))
    recommendation, rationale = _decide(summary, trigger_fired)
    return {
        "logfile": args.logfile,
        "trigger": {
            "min_runs": args.min_runs,
            "by_date": args.by_date,
            "today": today,
            "fired": trigger_fired,
            "reason": "; ".join(reason),
        },
        "summary": summary,
        "recommendation": recommendation,
        "rationale": rationale,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Re-assess an instrumented skill from its run-log.")
    parser.add_argument("logfile", help="Path to <skill>-runs.jsonl")
    parser.add_argument("--min-runs", type=int, default=5, help="Run-count trigger threshold (default 5)")
    parser.add_argument("--by-date", help="Date trigger YYYY-MM-DD (fires when today >= this)")
    parser.add_argument("--today", help="Override 'today' (YYYY-MM-DD) for testing")
    args = parser.parse_args()
    try:
        result = main(args)
        print(json.dumps(result, indent=2))
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)
