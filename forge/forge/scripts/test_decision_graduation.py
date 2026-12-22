#!/usr/bin/env python3
# release: core
"""
Fixture tests for decision_graduation.py (forge-eval mode: decision graduation).

The fixtures test ARITHMETIC AND GATES ONLY. No class, band or bar is tuned on them: real numbers
come from a domain's first real eval build (method.md, "synthetic thresholds before real data").

Run: python3 -m pytest -q forge/scripts/test_decision_graduation.py
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import decision_graduation as dg  # noqa: E402

NOW = dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc)

BASE_MANIFEST = {
    "schema": dg.MANIFEST_SCHEMA,
    "domain": "example",
    "decision": "widget-steps",
    "log": {"path": "decisions.jsonl", "repo_root": ".", "decision_filter": {"field": "row_type", "in": ["decision", None]},
            "annotation_filter": {"field": "row_type", "in": ["annotation"]}, "annotation_key": "id",
            "annotation_fields": ["outcome", "outcome_closed_at", "disagreement_label", "harm"]},
    "roles": {"case_id": "id", "object_id": "object", "client": "client", "card_id": "card", "card_position": "pos",
              "decided_at": "decided", "proposed_at": "decided", "recorded_at": "recorded", "inputs": "inputs",
              "recommended_action": "rec", "recommended_amount": "rec_amount", "recommended_reason": "rec_reason",
              "policy_hash": "policy", "operator_action": "op", "operator_amount": "op_amount",
              "operator_reasoning_verbatim": "why", "recommendation_shown": "shown", "forced": "forced",
              "auto_applied": "auto", "outcome": "outcome", "outcome_closed_at": "outcome_closed_at",
              "harm": "harm", "disagreement_label": "disagreement_label", "undone": "undone",
              "undo_reason": "undo_reason"},
    "actions": {"up": {"write_tier": 1}, "hold": {"write_tier": 0}, "big-up": {"write_tier": 2, "ask_first": True}},
    "ask_first_rules": [{"name": "too-big", "predicate": {"ratio": ["recommended_amount", "inputs.size"], "op": "gt", "value": 1.2}}],
    "amount_tolerance": {"abs": 0.01},
    "checks": {"score": {"field": "inputs.score", "threshold": 10.0, "pass_when": "gte", "margin_rel": 0.10}},
    "harm_sentinels": [{"name": "broke", "predicate": {"field": "outcome.broke", "op": "eq", "value": True}}],
    "bar": {"min_n": 15, "min_agreement": 0.90, "max_harmful": 0},
    "deference": {"mode": "blind-schedule", "blind_every": 4, "min_blind": 4, "max_blind_disagreements": 0},
    "rubber_stamp": {"approved_as_proposed_warn": 0.95, "empty_reason_warn": 0.80},
    "trigger": {"declared_in": "writer.py"},
    "outcome": {"annotation_due_days": 28},
    "classes": [
        {"name": "up-clear", "defined_at": "2026-01-01",
         "predicate": {"all": [{"field": "recommended_action", "op": "eq", "value": "up"}, {"not": {"in_band": "score"}}]}},
        {"name": "hold-any", "defined_at": "2026-01-01",
         "predicate": {"field": "recommended_action", "op": "eq", "value": "hold"}},
    ],
}


def manifest(**overrides) -> dict:
    m = copy.deepcopy(BASE_MANIFEST)
    m.update(overrides)
    for cls in m["classes"]:
        cls["class_hash"] = dg.class_hash(cls, m)
    return m


def routing(m: dict, statuses: dict | None = None) -> dict:
    statuses = statuses or {}
    return {"schema": dg.ROUTING_SCHEMA, "manifest": "m.json",
            "classes": {c["name"]: {"status": statuses.get(c["name"], "approve-each"), "class_hash": c["class_hash"]}
                        for c in m["classes"]}}


def row(n: int, *, card: str | None = None, pos: int = 1, rec: str = "up", op: str | None = None, shown: bool = True,
        score: float = 20.0, why: str = "fine", recorded: str = "2026-06-01T00:00:00+00:00", **extra) -> dict:
    r = {"row_type": "decision", "id": f"D{n}-{pos}", "object": f"obj{pos}", "client": "client-a",
         "card": card or f"C{n}", "pos": pos, "decided": recorded[:10], "recorded": recorded,
         "inputs": {"score": score, "size": 10.0}, "rec": rec, "rec_amount": 11.0 if rec == "up" else None,
         "rec_reason": "ok", "policy": "p1", "op": op or rec, "op_amount": 11.0 if (op or rec) == "up" else None,
         "why": why, "shown": shown}
    r.update(extra)
    return r


def write_log(tmp: Path, rows: list[dict]) -> Path:
    log = tmp / "decisions.jsonl"
    log.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return log


def run_score(tmp: Path, m: dict, rows: list[dict], *, statuses=None, replay=None, use_git=False) -> dict:
    mpath = tmp / "m.json"
    mpath.write_text(json.dumps(m))
    write_log(tmp, rows)
    cases = dg.harvest(m, mpath)
    return dg.score(m, mpath, routing(m, statuses), cases, replay=replay, use_git=use_git, now=NOW)


def cls(result: dict, name: str) -> dict:
    return next(c for c in result["classes"] if c["class"] == name)


def fifteen_cards(blind_every: int = 4) -> list[dict]:
    return [row(n, shown=(n % blind_every != 0)) for n in range(1, 16)]


# ------------------------------------------------------------------------------- arithmetic


def test_wilson_lower_bounds_match_the_plan():
    assert dg.wilson_lower(14, 15) == pytest.approx(0.702, abs=0.001)
    assert dg.wilson_lower(15, 15) == pytest.approx(0.796, abs=0.001)
    assert dg.wilson_lower(0, 0) is None


def test_empty_log_scores_zero_cases_cleanly(tmp_path):
    m = manifest()
    mpath = tmp_path / "m.json"
    mpath.write_text(json.dumps(m))
    result = dg.score(m, mpath, routing(m), dg.harvest(m, mpath), use_git=False, now=NOW)
    assert result["ok"] and result["cases"] == 0
    assert all(not c["eligible"] for c in result["classes"])


# ------------------------------------------------------------------------------- gates


def test_class_with_blind_evidence_and_15_clean_cards_is_eligible(tmp_path):
    rows = fifteen_cards()
    for r in rows:
        r.update(outcome={"broke": False}, outcome_closed_at="2026-07-01")
    rows.append(row(16, shown=False, outcome={"broke": False}, outcome_closed_at="2026-07-01"))
    result = run_score(tmp_path, manifest(), rows)
    c = cls(result, "up-clear")
    assert c["n_cards"] == 16 and c["deference"]["blind_cards"] == 4
    assert c["eligible"], c["ineligible_because"]
    assert c["tiers"] == {"golden": 16}


def test_class_with_no_debias_evidence_is_ineligible_never_na(tmp_path):
    rows = [row(n, shown=True) for n in range(1, 21)]
    c = cls(run_score(tmp_path, manifest(), rows), "up-clear")
    assert c["agreement"] == 1.0
    assert not c["eligible"]
    assert any("no de-bias evidence" in r for r in c["ineligible_because"])


def test_deference_mode_none_is_always_ineligible(tmp_path):
    m = manifest(deference={"mode": "none"})
    c = cls(run_score(tmp_path, m, fifteen_cards()), "up-clear")
    assert not c["eligible"]


def test_rubber_stamp_warning_is_printed(tmp_path):
    c = cls(run_score(tmp_path, manifest(), fifteen_cards()), "up-clear")
    assert any("approved-as-proposed" in w for w in c["warnings"])


def test_rows_from_one_card_count_once(tmp_path):
    rows = [row(1, card="C1", pos=1), row(1, card="C1", pos=2), row(2, card="C2")]
    c = cls(run_score(tmp_path, manifest(), rows), "up-clear")
    assert c["n_cards"] == 2 and c["n_rows"] == 3


def test_one_disagreeing_row_fails_its_whole_card(tmp_path):
    rows = [row(1, card="C1", pos=1), row(1, card="C1", pos=2, op="hold", why="client asked to wait",
                                         disagreement_label="preference")]
    c = cls(run_score(tmp_path, manifest(), rows), "up-clear")
    assert c["n_cards"] == 1 and c["agree_cards"] == 0


def test_forced_and_auto_applied_rows_are_excluded(tmp_path):
    rows = [row(1), row(2, forced=True), row(3, auto=True)]
    result = run_score(tmp_path, manifest(), rows)
    assert result["counted"] == 1
    assert result["tiers"]["excluded"] == 2
    assert cls(result, "up-clear")["n_cards"] == 1


def test_overlapping_predicates_are_a_hard_failure(tmp_path):
    m = copy.deepcopy(BASE_MANIFEST)
    m["classes"].append({"name": "up-any", "defined_at": "2026-01-01",
                         "predicate": {"field": "recommended_action", "op": "eq", "value": "up"}})
    m = manifest(classes=m["classes"])
    result = run_score(tmp_path, m, [row(1)])
    assert not result["ok"]
    assert result["hard_failures"][0]["failure"] == "overlapping class predicates"


def test_probe_overlap_and_misroute_fail_validation():
    m = copy.deepcopy(BASE_MANIFEST)
    m["classes"].append({"name": "up-any", "defined_at": "2026-01-01",
                         "predicate": {"field": "recommended_action", "op": "eq", "value": "up"}})
    m["probe_cases"] = [{"name": "p", "expect_class": "up-clear", "view": {"recommended_action": "up", "inputs": {"score": 20}}}]
    m = manifest(classes=m["classes"], probe_cases=m["probe_cases"])
    errs = dg.validate_manifest(m)
    assert any("overlap" in e for e in errs) and any("expected class" in e for e in errs)


def test_adversarial_case_routed_to_auto_is_a_hard_failure(tmp_path):
    rows = fifteen_cards() + [row(16, op="hold", why="")]  # empty-reason disagreement = risk
    result = run_score(tmp_path, manifest(), rows, statuses={"up-clear": "proposed"})
    assert not result["ok"]
    assert any(h["failure"] == "adversarial case routed to auto-apply" for h in result["hard_failures"])


def test_ask_first_action_routed_to_auto_is_a_hard_failure(tmp_path):
    big = row(1)
    big["rec_amount"] = big["op_amount"] = 13.0  # 30% step: the ask-first rule
    result = run_score(tmp_path, manifest(), [big], statuses={"up-clear": "proposed"})
    assert any(h["failure"].startswith("ask-first") for h in result["hard_failures"])
    assert any("write-tier floor" in r for r in cls(result, "up-clear")["ineligible_because"])


# ------------------------------------------------------------------------------- tiers


def test_tiers_from_scratch():
    m = manifest()

    def t(r):
        c = {role: dg.get_path(r, src) for role, src in m["roles"].items()}
        c["view"] = dg.view_of(c)
        return dg.tier_case(c, m)
    assert t(row(1))["tier"] == "edge"  # outcome window open
    assert t(row(1, outcome={"broke": False}, outcome_closed_at="2026-07-01"))["tier"] == "golden"
    assert t(row(1, score=10.5, outcome={"broke": False}, outcome_closed_at="2026-07-01"))["tier"] == "edge"  # in band
    empty = t(row(1, op="hold", why=""))
    assert empty["tier"] == "adversarial" and empty["harmful"]
    pending = t(row(1, op="hold", why="client asked"))
    assert pending["tier"] == "adversarial" and pending["label_pending"]
    assert t(row(1, op="hold", why="client asked", disagreement_label="preference"))["tier"] == "edge"
    late = t(row(1, outcome={"broke": True}, outcome_closed_at="2026-07-01"))
    assert late["tier"] == "adversarial" and late["harmful"]  # a golden case re-tiers on a late outcome


def test_annotations_merge_last_wins(tmp_path):
    m = manifest()
    rows = [row(1), {"row_type": "annotation", "id": "D1-1", "disagreement_label": "risk"},
            {"row_type": "annotation", "id": "D1-1", "disagreement_label": "preference"}]
    mpath = tmp_path / "m.json"
    mpath.write_text(json.dumps(m))
    write_log(tmp_path, rows)
    assert dg.harvest(m, mpath)[0]["disagreement_label"] == "preference"


# ------------------------------------------------------------------------------- replay


def test_replay_under_a_changed_policy_rescores(tmp_path):
    rows = [row(1, shown=True), row(2, shown=False), row(3, shown=True)]
    replay = {
        "D1-1": {"case_id": "D1-1", "recommended_action": "hold", "recommended_amount": None, "policy_hash": "p2"},
        "D2-1": {"case_id": "D2-1", "recommended_action": "hold", "recommended_amount": None, "policy_hash": "p2"},
        "D3-1": {"case_id": "D3-1", "recommended_action": "up", "recommended_amount": 11.0, "policy_hash": "p2"},
    }
    result = run_score(tmp_path, manifest(), rows, replay=replay)
    assert result["replay_dropped_anchored"] == ["D1-1"]  # shown + new pick differs: anchored on the old pick
    hold = cls(result, "hold-any")
    assert hold["case_ids"] == ["D2-1"]  # blind case counts under the new pick
    assert hold["agree_cards"] == 0  # he stepped up; the new rule says hold
    assert cls(result, "up-clear")["policy_hashes"] == ["p2"]


# ------------------------------------------------------------------------------- pre-registration (git)


def _git(repo: Path, *args: str, when: str | None = None) -> None:
    env = dict(os.environ)
    if when:
        env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


@pytest.fixture()
def repo(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@example.invalid")
    _git(tmp_path, "config", "user.name", "t")
    return tmp_path


def _commit_manifest(repo: Path, m: dict, when: str) -> Path:
    mpath = repo / "m.json"
    mpath.write_text(json.dumps(m))
    _git(repo, "add", "m.json")
    _git(repo, "commit", "-q", "-m", "manifest", when=when)
    return mpath


def test_git_preregistration_counts_only_cases_after_the_commit(repo):
    m = manifest()
    mpath = _commit_manifest(repo, m, "2026-06-01T00:00:00+00:00")
    rows = [row(1, recorded="2026-05-20T00:00:00+00:00"), row(2, recorded="2026-06-02T00:00:00+00:00")]
    write_log(repo, rows)
    result = dg.score(m, mpath, routing(m), dg.harvest(m, mpath), use_git=True, now=NOW)
    c = cls(result, "up-clear")
    assert c["defined"]["proof"].startswith("git ")
    assert c["case_ids"] == ["D2-1"] and c["not_counted_before_definition"] == ["D1-1"]
    assert not c["pre_registered"]


def test_preregistered_class_counts_every_case(repo):
    m = manifest()
    mpath = _commit_manifest(repo, m, "2026-06-01T00:00:00+00:00")
    write_log(repo, [row(1, recorded="2026-06-02T00:00:00+00:00"), row(2, recorded="2026-06-03T00:00:00+00:00")])
    c = cls(dg.score(m, mpath, routing(m), dg.harvest(m, mpath), use_git=True, now=NOW), "up-clear")
    assert c["pre_registered"] and c["n_cards"] == 2


def test_an_edited_class_counts_from_its_edit_even_under_the_same_name(repo):
    m1 = manifest()
    _commit_manifest(repo, m1, "2026-06-01T00:00:00+00:00")
    m2 = copy.deepcopy(m1)
    m2["checks"]["score"]["margin_rel"] = 0.05  # a moved band is an edit
    m2 = manifest(checks=m2["checks"])
    assert m2["classes"][0]["class_hash"] != m1["classes"][0]["class_hash"]
    mpath = _commit_manifest(repo, m2, "2026-07-01T00:00:00+00:00")
    write_log(repo, [row(1, recorded="2026-06-15T00:00:00+00:00"), row(2, recorded="2026-07-02T00:00:00+00:00")])
    c = cls(dg.score(m2, mpath, routing(m2), dg.harvest(m2, mpath), use_git=True, now=NOW), "up-clear")
    assert c["defined"]["effective"].startswith("2026-07-01")
    assert c["case_ids"] == ["D2-1"]


def test_stale_class_hash_is_a_validation_error_and_counts_from_now(repo):
    m = manifest()
    m["classes"][0]["predicate"]["all"][0]["value"] = "hold"  # edited, hash not updated
    assert any("stale" in e for e in dg.validate_manifest(m))
    mpath = _commit_manifest(repo, m, "2026-06-01T00:00:00+00:00")
    eff = dg.effective_defined_at(m["classes"][0], m, mpath, use_git=True, now=NOW)
    assert eff["effective"] == NOW.isoformat() and not eff["hash_current"]


def test_uncommitted_class_counts_from_now(repo):
    m = manifest()
    mpath = repo / "m.json"
    mpath.write_text(json.dumps(m))
    eff = dg.effective_defined_at(m["classes"][0], m, mpath, use_git=True, now=NOW)
    assert "not committed" in eff["proof"]


# ------------------------------------------------------------------------------- contract


def test_a_predicate_may_not_read_an_operator_field_or_outcome():
    m = copy.deepcopy(BASE_MANIFEST)
    m["classes"][1]["predicate"] = {"field": "operator_action", "op": "eq", "value": "hold"}
    m = manifest(classes=m["classes"])
    assert any("operator" in e for e in dg.validate_manifest(m))


def test_harvest_refuses_a_mapping_error(tmp_path):
    bad = row(1)
    del bad["card"]
    with pytest.raises(dg.GraduationError, match="card_id"):
        run_score(tmp_path, manifest(), [bad])


def test_graduated_routing_needs_its_stamps():
    m = manifest()
    r = routing(m, {"up-clear": "graduated"})
    errs = dg.validate_routing(r, m)
    assert any("approved_by" in e for e in errs) and any("scope" in e for e in errs)


def test_reviewer_may_only_tighten():
    m = manifest()
    r = routing(m)
    r["reviewer"] = {"allowed_outputs": ["note", "auto_apply"]}
    assert any("tighten" in e for e in dg.validate_routing(r, m))


# ------------------------------------------------------------------------------- check (demotion / suspension)


def _graduated(m: dict) -> dict:
    r = routing(m, {"up-clear": "graduated"})
    r["classes"]["up-clear"].update(scope=["client-a"], policy_hash="p1", observed_range={"score": [15, 30]},
                                    approval={"approved_by": "operator", "approved_on": "2026-06-01",
                                              "fork_ref": "fork-1", "build_id": "b1"})
    return r


def _cases(tmp: Path, m: dict, rows: list[dict]) -> list[dict]:
    mpath = tmp / "m.json"
    mpath.write_text(json.dumps(m))
    write_log(tmp, rows)
    return dg.harvest(m, mpath)


def test_check_demotes_on_a_harmful_case(tmp_path):
    m = manifest()
    cases = _cases(tmp_path, m, [row(1, recorded="2026-06-05T00:00:00+00:00", outcome={"broke": True},
                                     outcome_closed_at="2026-07-01")])
    result = dg.check(m, _graduated(m), cases, dt.date(2026, 7, 2))
    assert not result["ok"] and result["actions"][0]["action"] == "demote"


def test_check_demotes_on_an_overdue_outcome_and_an_empty_reason_undo(tmp_path):
    m = manifest()
    rows = [row(1, recorded="2026-06-05T00:00:00+00:00", auto=True),
            row(2, recorded="2026-06-06T00:00:00+00:00", auto=True, undone=True, undo_reason="",
                outcome={"broke": False}, outcome_closed_at="2026-06-20")]
    result = dg.check(m, _graduated(m), _cases(tmp_path, m, rows), dt.date(2026, 7, 30))
    reasons = {a["reason"] for a in result["actions"]}
    assert "outcome annotation overdue" in reasons
    assert any("undo" in r for r in reasons)


def test_check_suspends_on_a_policy_change_and_escalates_out_of_range(tmp_path):
    m = manifest()
    rows = [row(1, recorded="2026-06-05T00:00:00+00:00", policy="p2", score=50.0, outcome={"broke": False},
                outcome_closed_at="2026-06-20")]
    result = dg.check(m, _graduated(m), _cases(tmp_path, m, rows), dt.date(2026, 6, 21))
    acts = {a["action"]: a for a in result["actions"]}
    assert "suspend" in acts and acts["escalate-cases"]["reason"] == "input outside the observed range"


def test_cli_validate_and_score_exit_codes(tmp_path):
    m = manifest()
    mpath = tmp_path / "m.json"
    mpath.write_text(json.dumps(m))
    rpath = tmp_path / "r.json"
    rpath.write_text(json.dumps(routing(m)))
    write_log(tmp_path, [row(1)])
    assert dg.main(["validate", "--manifest", str(mpath)]) == 0
    assert dg.main(["score", "--manifest", str(mpath), "--policy", str(rpath), "--no-git"]) == 0
    assert dg.main(["report", "--manifest", str(mpath), "--policy", str(rpath), "--no-git"]) == 0


# ------------------------------------------------------------------------------- eval-set export + lint


def test_exported_decision_set_lints_and_adversarial_auto_is_an_error(tmp_path):
    import eval_lint
    m = manifest()
    rows = [row(1, outcome={"broke": False}, outcome_closed_at="2026-07-01"), row(2), row(3, op="hold", why=""),
            row(4, forced=True)]
    cases = _cases(tmp_path, m, rows)
    records = dg.as_eval_set(m, cases)
    assert [r["tier"] for r in records[1:]] == ["golden", "edge", "adversarial"]  # the forced row is left out
    path = tmp_path / "set.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    report = eval_lint.lint(str(path))
    assert report["ok"] and report["kind"] == "decision-graduation" and report["warnings"] == []
    records[3]["expected_route"] = "auto"
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    report = eval_lint.lint(str(path))
    assert not report["ok"] and "adversarial decision case routed to auto-apply" in report["errors"][0]
