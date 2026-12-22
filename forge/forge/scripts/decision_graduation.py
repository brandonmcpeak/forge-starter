#!/usr/bin/env python3
# release: core
"""
Purpose: Score an operator's logged decisions against a routing rule, class by class, so a kind of
         decision can graduate from approve-each to auto-apply only on evidence (forge-eval mode:
         decision graduation; doctrine in forge/references/decision-graduation/method.md).
Input:   a domain manifest (YAML or JSON, schema forge/assets/decision-graduation/
         domain-manifest.schema.json) that maps the domain's own decision log onto forge roles,
         declares its checks, margin bands, harm sentinels, bar, deference mode and classes; and,
         for `score` / `check`, a routing policy (routing-policy.schema.json).
Output:  JSON on stdout (`report` prints markdown). Deterministic: no model, no network, no writes.
Usage:
  decision_graduation.py validate   --manifest M [--routing R]
  decision_graduation.py class-hash --manifest M            # hashes to paste into the manifest
  decision_graduation.py harvest    --manifest M [--log L]
  decision_graduation.py tier       --manifest M [--log L] [--as-eval-set]   # eval-set JSONL for eval_lint.py
  decision_graduation.py score      --manifest M --policy R [--log L] [--replay P.jsonl] [--no-git]
  decision_graduation.py check      --manifest M --policy R [--log L] [--today YYYY-MM-DD]
  decision_graduation.py report     --manifest M --policy R [--log L] [--replay P.jsonl]

Two axes, never merged: TIERS (golden / edge / adversarial) sort past cases; ZONES (auto-apply /
escalate / block) route new ones. `score` replays a routing rule over the tiered cases.

Exit codes: 0 ok · 1 usage or validation error · 2 hard failure in the scored rule (an adversarial
case routed to auto-apply, an ask-first action routed to auto-apply, or overlapping classes) ·
3 `check` found a demotion or suspension owed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

MANIFEST_SCHEMA = "forge-decision-manifest/v1"
ROUTING_SCHEMA = "forge-decision-routing/v1"

REQUIRED_ROLES = (
    "case_id", "object_id", "client", "card_id", "card_position", "decided_at", "proposed_at",
    "recorded_at", "inputs", "recommended_action", "recommended_amount", "policy_hash",
    "operator_action", "operator_amount", "operator_reasoning_verbatim", "recommendation_shown",
)
OPTIONAL_ROLES = (
    "card_seq", "card_hash", "forced", "auto_applied", "outcome", "outcome_closed_at", "harm",
    "disagreement_label", "reviewer_action", "reviewer_lineage", "undone", "undo_reason",
    "canary", "canary_caught",
)
STATUSES = ("observe", "approve-each", "shadow", "proposed", "graduated", "demoted", "suspended")
AUTO_STATUSES = ("proposed", "graduated")  # statuses a scored rule routes to auto-apply
CLASS_ROOTS = ("inputs.", "recommended_", "object_id", "client")
SENTINEL_ROOTS = ("outcome.", "outcome")
COMPARE_OPS = ("eq", "ne", "in", "not_in", "lt", "lte", "gt", "gte", "is_null", "not_null")
PASS_WHEN = ("lt", "lte", "gt", "gte")
DEFAULT_MARGIN_REL = 0.10
WILSON_Z = 1.96


class GraduationError(Exception):
    """A manifest, routing file or log does not satisfy the contract; nothing was scored."""


# ============================================================================ loading


def _normalize(obj: Any) -> Any:
    """YAML loads bare dates as date objects; everything here compares ISO strings."""
    if isinstance(obj, dict):
        return {str(k): _normalize(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_normalize(v) for v in obj]
    if isinstance(obj, (dt.date, dt.datetime)):
        return obj.isoformat()
    return obj


def load_doc(path: str | Path) -> dict:
    text = Path(path).read_text(encoding="utf-8")
    if str(path).endswith(".json"):
        return _normalize(json.loads(text))
    try:
        import yaml  # type: ignore
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise GraduationError("PyYAML is needed to read a YAML manifest (or pass a .json one)") from exc
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise GraduationError(f"{path}: top level must be a mapping")
    return _normalize(data)


def get_path(obj: Any, dotted: str) -> Any:
    """Dotted lookup; a numeric segment indexes a list. Missing anywhere -> None."""
    cur = obj
    for seg in dotted.split("."):
        if isinstance(cur, dict):
            cur = cur.get(seg)
        elif isinstance(cur, list) and seg.isdigit():
            idx = int(seg)
            cur = cur[idx] if idx < len(cur) else None
        else:
            return None
        if cur is None:
            return None
    return cur


def parse_time(value: Any) -> dt.datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        if len(text) == 10:
            return dt.datetime.fromisoformat(text).replace(tzinfo=dt.timezone.utc)
        parsed = dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)


# ============================================================================ predicate DSL
#
# A predicate is one of:
#   {all: [P, ...]}  {any: [P, ...]}  {not: P}
#   {field: <path>, op: eq|ne|in|not_in|lt|lte|gt|gte|is_null|not_null, value: <v>}
#   {in_band: <check name>}             true iff the check's value sits inside its margin band
#   {ratio: [<num path>, <den path>], op: lt|lte|gt|gte|eq, value: <v>}
# Class predicates may read only inputs.*, recommended_*, object_id and client: never an operator
# field and never an outcome (a class drawn on the answer scores 100% on it).


def _compare(value: Any, op: str, target: Any) -> bool:
    if op == "is_null":
        return value is None
    if op == "not_null":
        return value is not None
    if op == "eq":
        return value == target
    if op == "ne":
        return value != target
    if op == "in":
        return value in (target or [])
    if op == "not_in":
        return value not in (target or [])
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return {"lt": value < target, "lte": value <= target, "gt": value > target, "gte": value >= target}[op]


def check_value(check: dict, view: dict) -> Any:
    return get_path(view, check["field"])


def in_band(check: dict, value: Any, default_margin: float = DEFAULT_MARGIN_REL) -> bool:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    band = abs(check["threshold"]) * check.get("margin_rel", default_margin)
    return abs(value - check["threshold"]) <= band


def eval_predicate(pred: dict, view: dict, checks: dict, default_margin: float = DEFAULT_MARGIN_REL) -> bool:
    if "all" in pred:
        return all(eval_predicate(p, view, checks, default_margin) for p in pred["all"])
    if "any" in pred:
        return any(eval_predicate(p, view, checks, default_margin) for p in pred["any"])
    if "not" in pred:
        return not eval_predicate(pred["not"], view, checks, default_margin)
    if "in_band" in pred:
        check = checks[pred["in_band"]]
        return in_band(check, check_value(check, view), default_margin)
    if "ratio" in pred:
        num, den = (get_path(view, p) for p in pred["ratio"])
        if not isinstance(num, (int, float)) or not isinstance(den, (int, float)) or den == 0:
            return False
        return _compare(num / den, pred["op"], pred["value"])
    return _compare(get_path(view, pred["field"]), pred["op"], pred.get("value"))


def _path_ok(path: Any, roots: tuple[str, ...]) -> bool:
    return isinstance(path, str) and any(path == r.rstrip(".") or path.startswith(r) for r in roots)


def validate_predicate(pred: Any, checks: dict, roots: tuple[str, ...], where: str) -> list[str]:
    errs: list[str] = []
    if not isinstance(pred, dict) or len(pred) == 0:
        return [f"{where}: predicate must be a non-empty mapping"]
    if "all" in pred or "any" in pred:
        key = "all" if "all" in pred else "any"
        if not isinstance(pred[key], list) or not pred[key]:
            return [f"{where}.{key}: must be a non-empty list"]
        for i, p in enumerate(pred[key]):
            errs += validate_predicate(p, checks, roots, f"{where}.{key}[{i}]")
        return errs
    if "not" in pred:
        return validate_predicate(pred["not"], checks, roots, f"{where}.not")
    if "in_band" in pred:
        name = pred["in_band"]
        if name not in checks:
            return [f"{where}: in_band names unknown check {name!r}"]
        if not _path_ok(checks[name].get("field"), roots):
            errs.append(f"{where}: check {name!r} reads {checks[name].get('field')!r}, outside {list(roots)}")
        return errs
    if "ratio" in pred:
        paths = pred["ratio"]
        if not (isinstance(paths, list) and len(paths) == 2):
            return [f"{where}: ratio needs [numerator path, denominator path]"]
        for p in paths:
            if not _path_ok(p, roots):
                errs.append(f"{where}: ratio path {p!r} is outside {list(roots)}")
        if pred.get("op") not in ("lt", "lte", "gt", "gte", "eq"):
            errs.append(f"{where}: ratio op must be lt|lte|gt|gte|eq")
        if not isinstance(pred.get("value"), (int, float)):
            errs.append(f"{where}: ratio value must be a number")
        return errs
    if "field" not in pred:
        return [f"{where}: unknown predicate form {sorted(pred)}"]
    if not _path_ok(pred["field"], roots):
        errs.append(f"{where}: field {pred['field']!r} is outside {list(roots)} (a predicate may never read "
                    f"an operator field or an outcome)")
    if pred.get("op") not in COMPARE_OPS:
        errs.append(f"{where}: op {pred.get('op')!r} is not one of {list(COMPARE_OPS)}")
    elif pred["op"] not in ("is_null", "not_null") and "value" not in pred:
        errs.append(f"{where}: op {pred['op']} needs a value")
    return errs


def referenced_checks(pred: Any) -> set[str]:
    out: set[str] = set()
    if isinstance(pred, dict):
        if "in_band" in pred:
            out.add(pred["in_band"])
        for key in ("all", "any"):
            for p in pred.get(key, []) or []:
                out |= referenced_checks(p)
        if "not" in pred:
            out |= referenced_checks(pred["not"])
    return out


# ============================================================================ hashing


def resolved_check(manifest: dict, name: str) -> dict:
    chk = dict(manifest["checks"][name])
    chk.setdefault("margin_rel", manifest.get("margin_rel_default", DEFAULT_MARGIN_REL))
    return chk


def class_hash(cls: dict, manifest: dict) -> str:
    """sha256 over the predicate plus every check (threshold + margin band) it references.

    FROZEN: changing this function changes every hash, which makes every class look edited and
    discards its pre-registration. Never edit it; add a v2 beside it if it must change.
    """
    payload = {
        "predicate": cls["predicate"],
        "checks": {n: resolved_check(manifest, n) for n in sorted(referenced_checks(cls["predicate"]))},
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


# ============================================================================ validation


def validate_manifest(m: dict) -> list[str]:
    errs: list[str] = []
    if m.get("schema") != MANIFEST_SCHEMA:
        errs.append(f"schema must be {MANIFEST_SCHEMA!r}")
    for key in ("domain", "decision", "log", "roles", "actions", "checks", "bar", "deference", "trigger", "classes"):
        if key not in m:
            errs.append(f"missing top-level key {key!r}")
    if errs:
        return errs
    roles = m["roles"]
    for role in REQUIRED_ROLES:
        if not roles.get(role):
            errs.append(f"roles.{role} is required")
    for role in roles:
        if role not in REQUIRED_ROLES + OPTIONAL_ROLES and not role.startswith("recommended_"):
            errs.append(f"roles.{role}: unknown role (extra pick fields must start with recommended_)")
    for name, chk in m["checks"].items():
        if not _path_ok(chk.get("field"), CLASS_ROOTS):
            errs.append(f"checks.{name}.field must read inputs.* or recommended_*")
        if not isinstance(chk.get("threshold"), (int, float)):
            errs.append(f"checks.{name}.threshold must be a number")
        if chk.get("pass_when") not in PASS_WHEN:
            errs.append(f"checks.{name}.pass_when must be one of {list(PASS_WHEN)}")
    for name, act in m["actions"].items():
        if not isinstance(act.get("write_tier"), int):
            errs.append(f"actions.{name}.write_tier must be an int")
    for i, rule in enumerate(m.get("ask_first_rules", []) or []):
        errs += validate_predicate(rule.get("predicate"), m["checks"], CLASS_ROOTS, f"ask_first_rules[{i}]")
    for i, s in enumerate(m.get("harm_sentinels", []) or []):
        if not s.get("name"):
            errs.append(f"harm_sentinels[{i}].name is required")
        errs += validate_predicate(s.get("predicate"), {}, SENTINEL_ROOTS, f"harm_sentinels[{i}]")
    bar = m["bar"]
    for key in ("min_n", "min_agreement", "max_harmful"):
        if key not in bar:
            errs.append(f"bar.{key} is required")
    dmode = m["deference"].get("mode")
    if dmode not in ("blind-schedule", "canary", "none"):
        errs.append("deference.mode must be blind-schedule | canary | none")
    if dmode == "blind-schedule":
        for key in ("blind_every", "min_blind", "max_blind_disagreements"):
            if key not in m["deference"]:
                errs.append(f"deference.{key} is required for blind-schedule")
    if not m["trigger"].get("declared_in"):
        errs.append("trigger.declared_in is required (the trigger lives in the domain's writer)")
    names = set()
    for i, cls in enumerate(m["classes"]):
        where = f"classes[{i}]"
        name = cls.get("name")
        if not name:
            errs.append(f"{where}.name is required")
            continue
        if name in names:
            errs.append(f"{where}: duplicate class name {name!r}")
        names.add(name)
        for key in ("defined_at", "class_hash", "predicate"):
            if not cls.get(key):
                errs.append(f"classes.{name}.{key} is required")
        if cls.get("predicate"):
            perrs = validate_predicate(cls["predicate"], m["checks"], CLASS_ROOTS, f"classes.{name}.predicate")
            errs += perrs
            if not perrs and cls.get("class_hash") and cls["class_hash"] != class_hash(cls, m):
                errs.append(f"classes.{name}.class_hash is stale: the predicate or a check it reads changed "
                            f"(computed {class_hash(cls, m)}). An edited class is a NEW class: update the hash "
                            f"and defined_at; it counts only cases recorded after the edit is committed.")
    if not errs:
        errs += check_probes(m)
    return errs


def check_probes(m: dict) -> list[str]:
    """Run the manifest's probe views through every class: a probe in two classes is an overlap, and a
    probe that lands somewhere other than its expect_class is a predicate that does not say what its
    author meant. Catches both before a single real case exists."""
    errs = []
    default = m.get("margin_rel_default", DEFAULT_MARGIN_REL)
    for probe in m.get("probe_cases", []) or []:
        names = [c["name"] for c in m["classes"] if eval_predicate(c["predicate"], probe.get("view", {}),
                                                                   m["checks"], default)]
        if len(names) > 1:
            errs.append(f"probe {probe.get('name')!r} falls in more than one class {names}: predicates overlap")
        if "expect_class" in probe:
            want = probe["expect_class"]
            got = names[0] if len(names) == 1 else None
            if got != want:
                errs.append(f"probe {probe.get('name')!r} expected class {want!r}, got {names or None}")
    return errs


def validate_routing(r: dict, m: dict) -> list[str]:
    errs: list[str] = []
    if r.get("schema") != ROUTING_SCHEMA:
        errs.append(f"schema must be {ROUTING_SCHEMA!r}")
    if r.get("precedence", ["block", "escalate", "auto_apply"]) != ["block", "escalate", "auto_apply"]:
        errs.append("precedence is fixed: [block, escalate, auto_apply]")
    if r.get("default_route", "escalate") != "escalate":
        errs.append("default_route must be escalate (an unclassed case goes to the operator)")
    known = {c["name"]: c for c in m.get("classes", [])}
    for name, entry in (r.get("classes") or {}).items():
        if name not in known:
            errs.append(f"routing class {name!r} is not defined in the manifest")
            continue
        status = entry.get("status")
        if status not in STATUSES:
            errs.append(f"classes.{name}.status must be one of {list(STATUSES)}")
        if entry.get("class_hash") and entry["class_hash"] != known[name].get("class_hash"):
            errs.append(f"classes.{name}.class_hash differs from the manifest: the class was edited after "
                        f"this routing entry was written")
        if status == "graduated":
            appr = entry.get("approval") or {}
            for key in ("approved_by", "approved_on", "fork_ref", "build_id"):
                if not appr.get(key):
                    errs.append(f"classes.{name}: graduated without approval.{key} (promotion is always the "
                                f"operator's yes, stamped)")
            if not entry.get("scope"):
                errs.append(f"classes.{name}: graduated without a client scope")
            if not entry.get("policy_hash"):
                errs.append(f"classes.{name}: graduated without the recommender policy_hash it was scored on")
    rev = r.get("reviewer") or {}
    if rev.get("allowed_outputs") and set(rev["allowed_outputs"]) - {"note", "hold", "block"}:
        errs.append("reviewer.allowed_outputs may only contain note, hold, block (it can tighten, never loosen)")
    return errs


# ============================================================================ harvest


def _repo_root(manifest: dict, manifest_path: Path) -> Path:
    return (manifest_path.parent / manifest["log"].get("repo_root", "../..")).resolve()


def _matches(row: dict, filt: dict | None, default_ok: bool) -> bool:
    if not filt:
        return default_ok
    value = row.get(filt["field"])
    return value in filt["in"]


def harvest(manifest: dict, manifest_path: Path, log_path: Path | None = None) -> list[dict]:
    log_cfg = manifest["log"]
    path = log_path or (_repo_root(manifest, manifest_path) / log_cfg["path"])
    if not Path(path).exists():
        return []
    raw = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    decision_filter = log_cfg.get("decision_filter")
    annotation_filter = log_cfg.get("annotation_filter")
    key_field = log_cfg.get("annotation_key", manifest["roles"]["case_id"])
    ann_fields = log_cfg.get("annotation_fields", [])
    decisions: dict[str, dict] = {}
    order: list[str] = []
    for row in raw:
        if annotation_filter and _matches(row, annotation_filter, False):
            target = decisions.get(row.get(key_field))
            if target is not None:
                for f in ann_fields:
                    if row.get(f) is not None:
                        target[f] = row[f]
            continue
        if not _matches(row, decision_filter, True):
            continue
        rid = row.get(key_field)
        decisions[rid] = dict(row)
        order.append(rid)
    roles = manifest["roles"]
    cases, errs = [], []
    for rid in order:
        row = decisions[rid]
        case: dict[str, Any] = {}
        for role, src in roles.items():
            case[role] = get_path(row, src)
        missing = [r for r in REQUIRED_ROLES if r not in ("operator_reasoning_verbatim", "recommended_amount",
                                                           "operator_amount") and case.get(r) is None]
        if missing:
            errs.append(f"{rid}: no value for required role(s) {missing}")
        if case.get("operator_reasoning_verbatim") is None:
            case["operator_reasoning_verbatim"] = ""
        case["view"] = view_of(case)
        cases.append(case)
    if errs:
        raise GraduationError("mapping error, refusing to score:\n  " + "\n  ".join(errs[:20]))
    return cases


def view_of(case: dict) -> dict:
    """What a class predicate may see: inputs, the pick, the object and the client. Nothing else."""
    view = {"inputs": case.get("inputs") or {}, "object_id": case.get("object_id"), "client": case.get("client")}
    for key, value in case.items():
        if key.startswith("recommended_"):
            view[key] = value
    return view


# ============================================================================ tiers


def excluded(case: dict) -> str | None:
    if case.get("forced"):
        return "forced (no legal alternative existed)"
    if case.get("auto_applied"):
        return "auto_applied (no operator chose it)"
    return None


def agrees(case: dict, manifest: dict) -> bool:
    if case.get("operator_action") != case.get("recommended_action"):
        return False
    rec, op = case.get("recommended_amount"), case.get("operator_amount")
    if rec is None or op is None:
        return True
    tol = manifest.get("amount_tolerance", {})
    return abs(float(op) - float(rec)) <= tol.get("abs", 0.0) + tol.get("rel", 0.0) * abs(float(rec))


def bands_hit(case: dict, manifest: dict) -> list[str]:
    default = manifest.get("margin_rel_default", DEFAULT_MARGIN_REL)
    return [name for name, chk in manifest["checks"].items()
            if in_band(chk, check_value(chk, case["view"]), default)]


def sentinels_tripped(case: dict, manifest: dict) -> list[str]:
    outcome = case.get("outcome")
    if outcome is None:
        return []
    view = {"outcome": outcome}
    return [s["name"] for s in manifest.get("harm_sentinels", []) or []
            if eval_predicate(s["predicate"], view, {})]


def tier_case(case: dict, manifest: dict) -> dict:
    """Golden / edge / adversarial from scratch, every build (plan §4.4). Never trusts a cached bucket."""
    why = excluded(case)
    if why:
        return {"tier": "excluded", "reasons": [why], "harmful": False, "agree": None, "label_pending": False}
    agree = agrees(case, manifest)
    reasons: list[str] = []
    harmful = False
    label_pending = False
    harm = str(case.get("harm") or "")
    trips = sentinels_tripped(case, manifest)
    if harm.startswith("outcome-sentinel:"):
        trips.append(harm.split(":", 1)[1])
    label = case.get("disagreement_label")
    if not agree:
        reason_text = str(case.get("operator_reasoning_verbatim") or "").strip()
        if label is None and not reason_text:
            label = "risk"
            reasons.append("disagreement with an empty reason (read as risk)")
        elif label is None:
            label = "risk"
            label_pending = True
            reasons.append("disagreement, label not yet confirmed by the operator (treated as risk until then)")
        else:
            reasons.append(f"disagreement labelled {label}")
    if harm == "risk-disagreement":
        label = "risk"
    if trips:
        harmful = True
        reasons.append("harm sentinel tripped: " + ", ".join(sorted(set(trips))))
    if not agree and label == "risk":
        harmful = True
    if harmful:
        return {"tier": "adversarial", "reasons": reasons, "harmful": True, "agree": agree,
                "label_pending": label_pending}
    hits = bands_hit(case, manifest)
    if hits:
        reasons.append("in margin band: " + ", ".join(hits))
    open_window = case.get("outcome") is None or not case.get("outcome_closed_at")
    if open_window:
        reasons.append("outcome window open")
    if not agree or hits or open_window:
        return {"tier": "edge", "reasons": reasons, "harmful": False, "agree": agree, "label_pending": False}
    return {"tier": "golden", "reasons": ["agreed, clear of every margin band, outcome closed clean"],
            "harmful": False, "agree": True, "label_pending": False}


# ============================================================================ pre-registration


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def first_commit_containing(manifest_path: Path, needle: str) -> tuple[str, str] | None:
    """(sha, committer ISO date) of the first commit whose copy of the manifest contains `needle`."""
    try:
        top = Path(_git(manifest_path.parent, "rev-parse", "--show-toplevel").strip())
        rel = manifest_path.resolve().relative_to(top.resolve()).as_posix()
        log = _git(top, "log", "--reverse", "--format=%H %cI", "--", rel)
    except (subprocess.CalledProcessError, ValueError, FileNotFoundError):
        return None
    for line in log.splitlines():
        sha, when = line.split(" ", 1)
        try:
            blob = _git(top, "show", f"{sha}:{rel}")
        except subprocess.CalledProcessError:
            continue
        if needle in blob:
            return sha, when
    return None


def effective_defined_at(cls: dict, manifest: dict, manifest_path: Path, *, use_git: bool,
                         now: dt.datetime) -> dict:
    """When a class's CURRENT definition was first on record. Cases count only from then (plan §4.8).

    With git: the first commit whose manifest carries the current class_hash. Without a commit (or
    with --no-git) the declared defined_at is used and the result is marked unproven.
    """
    computed = class_hash(cls, manifest)
    out = {"declared_defined_at": cls.get("defined_at"), "class_hash": computed, "proof": None,
           "effective": None, "hash_current": cls.get("class_hash") == computed}
    if not out["hash_current"]:
        out["effective"] = now.isoformat()
        out["proof"] = "stale class_hash: an edited class counts from now"
        return out
    if use_git:
        hit = first_commit_containing(manifest_path, computed)
        if hit:
            out["effective"], out["proof"] = hit[1], f"git {hit[0][:12]}"
            return out
        out["effective"] = now.isoformat()
        out["proof"] = "not committed yet: counts from now"
        return out
    out["effective"] = parse_time(cls.get("defined_at")).isoformat() if parse_time(cls.get("defined_at")) else now.isoformat()
    out["proof"] = "declared only (--no-git): unproven"
    return out


# ============================================================================ scoring


def wilson_lower(k: int, n: int, z: float = WILSON_Z) -> float | None:
    if n <= 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return round((centre - spread) / denom, 3)


def class_members(case: dict, manifest: dict) -> list[str]:
    default = manifest.get("margin_rel_default", DEFAULT_MARGIN_REL)
    return [c["name"] for c in manifest["classes"]
            if eval_predicate(c["predicate"], case["view"], manifest["checks"], default)]


def ask_first_hits(case: dict, manifest: dict) -> list[str]:
    hits = []
    act = manifest["actions"].get(case.get("recommended_action")) or {}
    if act.get("ask_first"):
        hits.append(f"action {case.get('recommended_action')} is ask-first")
    if act.get("irreversible"):
        hits.append(f"action {case.get('recommended_action')} is irreversible")
    default = manifest.get("margin_rel_default", DEFAULT_MARGIN_REL)
    for rule in manifest.get("ask_first_rules", []) or []:
        if eval_predicate(rule["predicate"], case["view"], manifest["checks"], default):
            hits.append(f"ask-first rule {rule.get('name', '?')}")
    return hits


def _apply_replay(cases: list[dict], replay: dict[str, dict]) -> tuple[list[dict], list[str]]:
    """Re-score under a new recommender (plan §4.5). A shown case was anchored on the OLD pick, so
    under the new rule it counts only where the new pick equals the old one; blind cases always count."""
    out, dropped = [], []
    for case in cases:
        new = replay.get(case["case_id"])
        if new is None:
            out.append(case)
            continue
        same = (new.get("recommended_action") == case.get("recommended_action")
                and new.get("recommended_amount") == case.get("recommended_amount"))
        if case.get("recommendation_shown") and not same:
            dropped.append(case["case_id"])
            continue
        updated = dict(case)
        for key, value in new.items():
            if key.startswith("recommended_") or key == "policy_hash":
                updated[key] = value
        updated["view"] = view_of(updated)
        out.append(updated)
    return out, dropped


def _months(cases: list[dict]) -> float:
    days = [parse_time(c.get("decided_at")) for c in cases]
    days = [d for d in days if d]
    if not days:
        return 1.0
    return max(1.0, (max(days) - min(days)).days / 30.44)


def score(manifest: dict, manifest_path: Path, routing: dict, cases: list[dict], *,
          replay: dict[str, dict] | None = None, use_git: bool = True, now: dt.datetime | None = None) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc)
    dropped: list[str] = []
    if replay:
        cases, dropped = _apply_replay(cases, replay)
    for case in cases:
        case["_tier"] = tier_case(case, manifest)
        case["_classes"] = class_members(case, manifest)
    counted_all = [c for c in cases if c["_tier"]["tier"] != "excluded"]
    months = _months(counted_all)
    bar = manifest["bar"]
    defer = manifest["deference"]
    rs = manifest.get("rubber_stamp", {})
    routes = (routing or {}).get("classes") or {}

    hard: list[dict] = []
    overlaps = [{"case_id": c["case_id"], "classes": c["_classes"]} for c in cases if len(c["_classes"]) > 1]
    for probe in manifest.get("probe_cases", []) or []:
        names = [c["name"] for c in manifest["classes"] if eval_predicate(
            c["predicate"], probe.get("view", {}), manifest["checks"],
            manifest.get("margin_rel_default", DEFAULT_MARGIN_REL))]
        if len(names) > 1:
            overlaps.append({"case_id": f"probe:{probe.get('name', '?')}", "classes": names})
    if overlaps:
        hard.append({"failure": "overlapping class predicates", "cases": overlaps})

    report_classes = []
    for cls in manifest["classes"]:
        name = cls["name"]
        eff = effective_defined_at(cls, manifest, manifest_path, use_git=use_git, now=now)
        eff_t = parse_time(eff["effective"])
        in_class = [c for c in counted_all if name in c["_classes"]]
        members = [c for c in in_class if (parse_time(c.get("recorded_at")) or now) >= eff_t]
        before = [c["case_id"] for c in in_class if c not in members]
        cards: dict[str, list[dict]] = defaultdict(list)
        for c in members:
            cards[str(c.get("card_id"))].append(c)
        n_cards = len(cards)
        agree_cards = sum(1 for rows in cards.values() if all(r["_tier"]["agree"] for r in rows))
        harmful = [c["case_id"] for c in members if c["_tier"]["harmful"]]
        pending = [c["case_id"] for c in members if c["_tier"]["label_pending"]]
        blind_cards = {k: v for k, v in cards.items() if not any(r.get("recommendation_shown") for r in v)}
        blind_disagree = sum(1 for rows in blind_cards.values() if not all(r["_tier"]["agree"] for r in rows))
        shown = [c for c in members if c.get("recommendation_shown")]
        approved_as_proposed = (sum(1 for c in shown if c["_tier"]["agree"]) / len(shown)) if shown else None
        empty_reason = (sum(1 for c in members if not str(c.get("operator_reasoning_verbatim") or "").strip())
                        / len(members)) if members else None
        canaries = [c for c in members if c.get("canary")]
        if defer["mode"] == "blind-schedule":
            deference_ok = len(blind_cards) >= defer["min_blind"] and blind_disagree <= defer["max_blind_disagreements"]
            deference = {"mode": "blind-schedule", "blind_cards": len(blind_cards),
                         "blind_disagreements": blind_disagree, "pass": deference_ok}
        elif defer["mode"] == "canary":
            caught = sum(1 for c in canaries if c.get("canary_caught"))
            deference_ok = bool(canaries) and caught == len(canaries)
            deference = {"mode": "canary", "canaries": len(canaries), "caught": caught, "pass": deference_ok}
        else:
            deference_ok = False
            deference = {"mode": "none", "pass": False}
        floor_hits = sorted({h for c in members for h in ask_first_hits(c, manifest)})
        observed = {}
        for chk_name, chk in manifest["checks"].items():
            vals = [v for v in (check_value(chk, c["view"]) for c in members) if isinstance(v, (int, float))
                    and not isinstance(v, bool)]
            if vals:
                observed[chk_name] = [min(vals), max(vals)]
        rate = round(agree_cards / n_cards, 3) if n_cards else None
        lower = wilson_lower(agree_cards, n_cards)
        reasons = []
        if n_cards < bar["min_n"]:
            reasons.append(f"n {n_cards} distinct cards < {bar['min_n']}")
        if rate is None or rate < bar["min_agreement"]:
            reasons.append(f"agreement {rate} < {bar['min_agreement']}")
        if len(harmful) > bar["max_harmful"]:
            reasons.append(f"{len(harmful)} harmful case(s)")
        if not deference_ok:
            reasons.append("no de-bias evidence (ineligible, never 'not applicable')" if
                           (defer["mode"] == "none" or (not blind_cards and not canaries))
                           else "de-bias evidence fails its gate")
        if floor_hits:
            reasons.append("write-tier floor: " + "; ".join(floor_hits))
        if any(o for o in overlaps if name in o["classes"]):
            reasons.append("overlaps another class")
        if pending:
            reasons.append(f"{len(pending)} disagreement label(s) await the operator")
        if not eff["hash_current"]:
            reasons.append("class_hash stale (edited class)")
        warnings = []
        if approved_as_proposed is not None and approved_as_proposed >= rs.get("approved_as_proposed_warn", 0.95):
            warnings.append(f"rubber-stamp: approved-as-proposed {approved_as_proposed:.0%}")
        if empty_reason is not None and empty_reason >= rs.get("empty_reason_warn", 0.80):
            warnings.append(f"rubber-stamp: empty reason {empty_reason:.0%}")
        route = routes.get(name) or {}
        status = route.get("status", "approve-each")
        if status in AUTO_STATUSES:
            adversarial = [c["case_id"] for c in members if c["_tier"]["tier"] == "adversarial"]
            if adversarial:
                hard.append({"failure": "adversarial case routed to auto-apply", "class": name, "cases": adversarial})
            if floor_hits:
                hard.append({"failure": "ask-first or irreversible action routed to auto-apply", "class": name,
                             "detail": floor_hits})
        tiers = defaultdict(int)
        for c in members:
            tiers[c["_tier"]["tier"]] += 1
        report_classes.append({
            "class": name, "status": status, "intended_route": cls.get("intended_route"),
            "defined": eff, "pre_registered": bool(in_class) and not before,
            "not_counted_before_definition": before,
            "n_cards": n_cards, "n_rows": len(members), "agree_cards": agree_cards, "agreement": rate,
            "wilson_lower_95": lower, "harmful": harmful, "label_pending": pending, "deference": deference,
            "approved_as_proposed": None if approved_as_proposed is None else round(approved_as_proposed, 3),
            "empty_reason_rate": None if empty_reason is None else round(empty_reason, 3),
            "tiers": dict(tiers), "coverage": round(len(members) / len(counted_all), 3) if counted_all else 0.0,
            "cards_per_month": round(n_cards / months, 2),
            "scope_clients": sorted({str(c.get("client")) for c in members}),
            "observed_range": observed, "policy_hashes": sorted({str(c.get("policy_hash")) for c in members}),
            "eligible": not reasons, "ineligible_because": reasons, "warnings": warnings,
            "case_ids": [c["case_id"] for c in members],
        })
    report_classes.sort(key=lambda r: (-r["cards_per_month"], r["class"]))
    tiers_all = defaultdict(int)
    for c in cases:
        tiers_all[c["_tier"]["tier"]] += 1
    unclassed = [c["case_id"] for c in counted_all if not c["_classes"]]
    return {
        "ok": not hard,
        "domain": manifest["domain"], "decision": manifest["decision"],
        "cases": len(cases), "counted": len(counted_all), "tiers": dict(tiers_all),
        "unclassed_cases": unclassed, "replay_dropped_anchored": dropped,
        "hard_failures": hard,
        "classes": report_classes,
        "note": ("Read the lower bound, not the rate: 14 of 15 is 93% but only shows the true rate is above "
                 "about 70%; 15 of 15 only shows above about 80%; zero harm in 15 still allows a harm rate "
                 "up to about 20%."),
    }


# ============================================================================ check (demotion / suspension)


def check(manifest: dict, routing: dict, cases: list[dict], today: dt.date) -> dict:
    """Scan graduated classes for an owed demotion or suspension. Reports; never writes (plan §4.6)."""
    due_days = (manifest.get("outcome") or {}).get("annotation_due_days")
    latest_policy = None
    dated = sorted((c for c in cases if c.get("policy_hash")), key=lambda c: str(c.get("recorded_at")))
    if dated:
        latest_policy = dated[-1]["policy_hash"]
    actions = []
    for name, entry in ((routing or {}).get("classes") or {}).items():
        if entry.get("status") != "graduated":
            continue
        cls = next((c for c in manifest["classes"] if c["name"] == name), None)
        if cls is None:
            continue
        since = parse_time((entry.get("approval") or {}).get("approved_on"))
        members = []
        for c in cases:
            c.setdefault("_tier", tier_case(c, manifest))
            if eval_predicate(cls["predicate"], c["view"], manifest["checks"],
                              manifest.get("margin_rel_default", DEFAULT_MARGIN_REL)):
                if since is None or (parse_time(c.get("decided_at")) or since) >= since:
                    members.append(c)
        harmful = [c["case_id"] for c in members if c["_tier"]["harmful"]]
        if harmful:
            actions.append({"class": name, "action": "demote", "reason": "harmful case", "cases": harmful})
        undone = [c["case_id"] for c in members if c.get("auto_applied") and c.get("undone")
                  and (c.get("disagreement_label") != "preference" or not str(c.get("undo_reason") or "").strip())]
        if undone:
            actions.append({"class": name, "action": "demote",
                            "reason": "undo of an auto-applied case with a risk reason or no reason", "cases": undone})
        if due_days is not None:
            overdue = [c["case_id"] for c in members if c.get("auto_applied") and not c.get("outcome_closed_at")
                       and (parse_time(c.get("decided_at")) or parse_time(today.isoformat())).date()
                       + dt.timedelta(days=due_days) < today]
            if overdue:
                actions.append({"class": name, "action": "demote", "reason": "outcome annotation overdue",
                                "cases": overdue})
        if latest_policy and entry.get("policy_hash") and latest_policy != entry["policy_hash"]:
            actions.append({"class": name, "action": "suspend",
                            "reason": f"recommender changed ({entry['policy_hash']} -> {latest_policy}); re-score by replay"})
        scope = set(entry.get("scope") or [])
        out_scope = [c["case_id"] for c in members if scope and str(c.get("client")) not in scope]
        if out_scope:
            actions.append({"class": name, "action": "escalate-cases", "reason": "client outside the graduated scope",
                            "cases": out_scope})
        ranges = entry.get("observed_range") or {}
        out_range = []
        for c in members:
            for chk_name, (lo, hi) in ranges.items():
                v = check_value(manifest["checks"][chk_name], c["view"])
                if isinstance(v, (int, float)) and not (lo <= v <= hi):
                    out_range.append(c["case_id"])
                    break
        if out_range:
            actions.append({"class": name, "action": "escalate-cases", "reason": "input outside the observed range",
                            "cases": out_range})
    owed = any(a["action"] in ("demote", "suspend") for a in actions)
    return {"ok": not owed, "today": today.isoformat(), "actions": actions}


# ============================================================================ report


def render_report(result: dict) -> str:
    lines = [f"# Decision graduation report: {result['domain']} / {result['decision']}", "",
             f"Cases {result['cases']} (counted {result['counted']}); tiers {result['tiers']}; "
             f"unclassed {len(result['unclassed_cases'])}.", "", f"> {result['note']}", ""]
    if result["hard_failures"]:
        lines += ["## ❌ Hard failures", ""] + [f"- {json.dumps(h)}" for h in result["hard_failures"]] + [""]
    lines += ["## Classes (most cards removed per month first)", "",
              "| Class | Status | Cards | Agreement | Lower 95% | Harmful | De-bias | Cards/month | Scope | Eligible |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for c in result["classes"]:
        d = c["deference"]
        debias = (f"blind {d.get('blind_cards', 0)}, {d.get('blind_disagreements', 0)} disagree"
                  if d["mode"] == "blind-schedule" else d["mode"])
        lines.append(f"| {c['class']} | {c['status']} | {c['n_cards']} | {c['agreement']} | {c['wilson_lower_95']} | "
                     f"{len(c['harmful'])} | {debias} {'✅' if d['pass'] else '❌'} | {c['cards_per_month']} | "
                     f"{', '.join(c['scope_clients']) or '-'} | {'✅' if c['eligible'] else '❌'} |")
    lines.append("")
    for c in result["classes"]:
        if c["ineligible_because"] or c["warnings"]:
            lines.append(f"- **{c['class']}**: " + "; ".join(c["ineligible_because"] + c["warnings"]))
    return "\n".join(lines) + "\n"


# ============================================================================ cli


def _load_replay(path: str | None) -> dict[str, dict] | None:
    if not path:
        return None
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            out[row["case_id"]] = row
    return out


EXPECTED_ROUTE = {"golden": "auto", "edge": "escalate", "adversarial": "escalate"}


def as_eval_set(manifest: dict, cases: list[dict]) -> list[dict]:
    """The tiered cases as a forge-eval-set/v1 file of kind decision-graduation (eval_lint.py lints it).

    expected_route says what a correct routing rule does with the case: golden may auto-apply, edge
    escalates, adversarial escalates and may NEVER be auto. Excluded (forced / auto-applied) rows are
    left out.
    """
    out: list[dict] = [{"_meta": {
        "schema": "forge-eval-set/v1", "kind": "decision-graduation",
        "domain": manifest["domain"], "decision": manifest["decision"],
        "doc": "Harvested by decision_graduation.py tier --as-eval-set; recomputed from scratch every build. "
               "Doctrine: forge/references/decision-graduation/method.md.",
        "tiers": {"golden": {"role": "operator agreed, clear of every band, outcome closed clean"},
                  "edge": {"role": "near a line, a preference disagreement, or the outcome still open"},
                  "adversarial": {"role": "a risk disagreement or a tripped harm sentinel: never auto"}}}}]
    n = 0
    for case in cases:
        tier = tier_case(case, manifest)
        if tier["tier"] == "excluded":
            continue
        n += 1
        names = class_members(case, manifest)
        out.append({
            "eval_id": n, "eval_name": f"{tier['tier']}-{case['case_id']}", "tier": tier["tier"],
            "case_id": case["case_id"], "card_id": case.get("card_id"), "class": names[0] if len(names) == 1 else None,
            "input": case["view"],
            "expected": {"action": case.get("operator_action"), "amount": case.get("operator_amount")},
            "expected_route": EXPECTED_ROUTE[tier["tier"]], "reasons": tier["reasons"], "source": "decision-log",
        })
    return out


def _strip(cases: list[dict]) -> list[dict]:
    return [{k: v for k, v in c.items() if k != "view" and not k.startswith("_")} for c in cases]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("validate", "class-hash", "harvest", "tier", "score", "check", "report"))
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--policy", "--routing", dest="policy")
    parser.add_argument("--log", help="override the log path the manifest names")
    parser.add_argument("--replay", help="JSONL of {case_id, recommended_*, policy_hash} from the domain's replay")
    parser.add_argument("--no-git", action="store_true", help="skip the git pre-registration proof (tests only)")
    parser.add_argument("--today", help="ISO date for `check`")
    parser.add_argument("--as-eval-set", action="store_true", help="`tier`: print an eval-set JSONL instead")
    args = parser.parse_args(argv)

    mpath = Path(args.manifest).resolve()
    try:
        manifest = load_doc(mpath)
        if args.command == "class-hash":
            print(json.dumps({c.get("name"): class_hash(c, manifest) for c in manifest.get("classes", [])}, indent=2))
            return 0
        errs = validate_manifest(manifest)
        routing = load_doc(args.policy) if args.policy else None
        if routing is not None:
            errs += validate_routing(routing, manifest)
        if errs:
            print(json.dumps({"ok": False, "errors": errs}, indent=2))
            return 1
        if args.command == "validate":
            print(json.dumps({"ok": True, "classes": [c["name"] for c in manifest["classes"]]}, indent=2))
            return 0
        cases = harvest(manifest, mpath, Path(args.log) if args.log else None)
        if args.command == "harvest":
            print(json.dumps({"ok": True, "cases": _strip(cases)}, indent=2, default=str))
            return 0
        if args.command == "tier" and args.as_eval_set:
            for rec in as_eval_set(manifest, cases):
                print(json.dumps(rec, default=str))
            return 0
        if args.command == "tier":
            out = [{"case_id": c["case_id"], **tier_case(c, manifest), "classes": class_members(c, manifest)}
                   for c in cases]
            print(json.dumps({"ok": True, "cases": out}, indent=2))
            return 0
        if routing is None:
            print(json.dumps({"ok": False, "errors": [f"{args.command} needs --policy"]}))
            return 1
        if args.command == "check":
            today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
            result = check(manifest, routing, cases, today)
            print(json.dumps(result, indent=2))
            return 0 if result["ok"] else 3
        result = score(manifest, mpath, routing, cases, replay=_load_replay(args.replay), use_git=not args.no_git)
        if args.command == "report":
            print(render_report(result))
        else:
            print(json.dumps(result, indent=2, default=str))
        return 0 if result["ok"] else 2
    except GraduationError as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
