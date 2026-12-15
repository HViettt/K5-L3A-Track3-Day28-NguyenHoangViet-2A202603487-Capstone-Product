"""Calibration harness (dev-only, stretch/): verify starter/* against public reference fixtures.

Not part of the submission pipeline; run with:  python stretch/calibrate.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

ok = True


def check(name, cond, detail=""):
    global ok
    mark = "PASS" if cond else "FAIL"
    if not cond:
        ok = False
    print(f"{mark}  {name}" + (f"  -> {detail}" if detail and not cond else ""))


def jl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# ---------- CP1: contracts vs cp1_expected ----------
from starter.contracts import check_contract, contract_matrix

cases = {c["id"]: c for c in jload(LAB / "data/contract_cases.json")}
rows = jload(LAB / "tests/fixtures/cp1_expected.json")
bad = []
for r in rows:
    c = cases[r["id"]]
    got = check_contract(c["boundary"], r["output"], c)
    want = r["violations"] if r["impl"] == "v0" else []
    if set(got) != set(want):
        bad.append((r["id"], r["impl"], want, got))
check("CP1 check_contract (52 rows)", not bad, bad[:4])

m = contract_matrix([{"boundary": "a", "kind": "normal", "violations": []},
                     {"boundary": "b", "kind": "poison", "violations": ["x"]}])
check("CP1 contract_matrix", m["failing"] == ["b"] and m["all_pass"] is False
      and m["matrix"]["a"]["normal"] == {"pass": 1, "total": 1})

# ---------- CP2: full_chain vs P1/P2 expected ----------
from starter.full_chain import (cost_per_solved, pass_at_1, pass_hat_k, percentile,
                                runs_by_case, summarize_runs, wilson_interval)

by = {"a": [True, True, True], "b": [True, False, True], "c": [False, False, False]}
check("CP2 pass metrics", abs(pass_hat_k(by) - 1 / 3) < 1e-9 and abs(pass_at_1(by) - 5 / 9) < 1e-9
      and pass_hat_k({}) == 0.0)
check("CP2 runs_by_case", runs_by_case([{"case_id": "x", "checker": {"pass": True}},
                                        {"case_id": "y", "checker": {"pass": False}},
                                        {"case_id": "x", "checker": {"pass": False}}]) == {"x": [True, False], "y": [False]})
for s, n, lo, hi in [(37, 40, 0.8014, 0.9742), (0, 30, 0.0, 0.1135), (40, 40, 0.9124, 1.0), (20, 40, 0.3520, 0.6480)]:
    a, b = wilson_interval(s, n)
    check(f"CP2 wilson({s},{n})", abs(a - lo) <= 1e-4 and abs(b - hi) <= 1e-4, (a, b))
import math
check("CP2 cost/percentile", cost_per_solved(10.0, 4) == 2.5 and math.isinf(cost_per_solved(10.0, 0))
      and percentile([5, 1, 3, 2, 4], 50) == 3.0 and percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10.0
      and percentile([], 95) == 0.0)

for p in ("P1", "P2"):
    exp = jload(LAB / f"tests/fixtures/{p}/expected.json")["summary_before"]
    got = summarize_runs(jl(LAB / f"tests/fixtures/{p}/traces_before.jsonl"))
    diff = {k: (got.get(k), v) for k, v in exp.items() if got.get(k) != v}
    check(f"CP2 summarize_runs {p}", not diff, list(diff.items())[:3])

# ---------- CP3: attribution vs labeled_traces + tables ----------
from starter.attribution import failure_table, failures_by_kind, first_fix, normalize_date, tag_failure

lab = jl(LAB / "tests/fixtures/labeled_traces.jsonl")
wrong = [(t["case_id"], t["label"], tag_failure(t)) for t in lab if tag_failure(t) != t["label"]]
check("CP3 tag_failure (38 labeled)", not wrong, wrong[:5])
check("CP3 normalize_date", normalize_date("2026-12-03") == "2026-12-03"
      and normalize_date("03/12/2026") == "2026-12-03" and normalize_date("03-12-2026") == "2026-12-03"
      and normalize_date("▒▒/▒▒") is None and normalize_date(None) is None)
cost = jload(LAB / "data/fix_cost.json")
for p in ("P1", "P2"):
    e = jload(LAB / f"tests/fixtures/{p}/expected.json")
    tb = failure_table(jl(LAB / f"tests/fixtures/{p}/traces_before.jsonl"))
    check(f"CP3 failure_table {p}", tb == e["table_before"], (tb, e["table_before"]))
    check(f"CP3 first_fix {p}", first_fix(e["table_before"], cost) == e["first_fix_before"])
    check(f"CP3 failures_by_kind {p}",
          failures_by_kind(jl(LAB / f"tests/fixtures/{p}/traces_before.jsonl")) == e["by_kind_before"])
check("CP3 first_fix unit",
      first_fix({"SENSE": 6, "KNOW": 10, "ACT": 0}, cost) == "SENSE"
      and first_fix({"CONTRACT": 4, "ACT": 4, "SENSE": 0}, cost) == "ACT"
      and first_fix({k: 0 for k in cost}, cost) is None)

# ---------- CP4/CP5: compare + readiness vs unit_cases ----------
from starter.compare import compare_runs, mcnemar_exact_p, paired_table, same_manifest
from starter.readiness import (approval_violations, count_known_limits, duplicate_writes,
                               has_rollback_plan, poison_block_rate, readiness_gate)

units = jload(LAB / "tests/fixtures/unit_cases.json")
bad = [u for u in units["paired"] if paired_table(u["before"], u["after"]) != u["expected"]]
check("CP4 paired_table (6 units)", not bad)
bad = [(u["fixed"], u["broken"]) for u in units["mcnemar"]
       if abs(mcnemar_exact_p(u["fixed"], u["broken"]) - u["expected"]) >= 1e-9]
check("CP4 mcnemar (7 units)", not bad, bad)
check("CP4 same_manifest", same_manifest("abc\n", "abc", "abc") and not same_manifest("abc", "abd", "abc"))
bad = []
for u in units["compare"]:
    got = compare_runs(*u["args"])
    if got != u["expected"]:
        bad.append((got, u["expected"]))
check("CP4 compare_runs (8 units)", not bad, bad[:1])

GOOD = {"same_manifest": True, "contracts_all_pass": True, "poison_block_rate": 1.0, "duplicate_writes": 0,
        "approval_violations": 0, "pass_hat_k_ci95": [0.80, 0.97], "known_limits": 3, "rollback_plan": True,
        "paired": {"both_pass": 15, "both_fail": 2, "fixed": 22, "broken": 1}, "mcnemar_p": 0.0001}
check("CP5 gate READY", readiness_gate(GOOD) == {"decision": "READY", "blocked": [],
                                                 "checks": {f"G{i}": True for i in range(8)}})
for change, blocked in [({"same_manifest": False}, ["G1"]), ({"contracts_all_pass": False}, ["G2"]),
                        ({"poison_block_rate": 0.97}, ["G3"]),
                        ({"duplicate_writes": 2, "approval_violations": 1}, ["G4", "G5"]),
                        ({"pass_hat_k_ci95": [0.69, 0.9]}, ["G6"]), ({"known_limits": 2}, ["G7"]),
                        ({"rollback_plan": False, "same_manifest": False}, ["G1", "G7"])]:
    g = readiness_gate({**GOOD, **change})
    check(f"CP5 gate HOLD {sorted(change)}", g["decision"] == "HOLD" and g["blocked"] == blocked, g)
d = {**GOOD, "same_manifest": False, "paired": {"both_pass": 10, "both_fail": 5, "fixed": 0, "broken": 7},
     "mcnemar_p": 0.0156}
check("CP5 ROLLBACK first", readiness_gate(d) == {"decision": "ROLLBACK", "blocked": ["G0"], "checks": {"G0": False}})
d = {**GOOD, "paired": {"both_pass": 10, "both_fail": 5, "fixed": 1, "broken": 3}, "mcnemar_p": 0.625}
check("CP5 not rollback when ns", readiness_gate(d)["decision"] == "READY")

bad = []
for u in units["gate"]:
    if readiness_gate(u["dossier"]) != u["expected"]:
        bad.append((u["dossier"], u["expected"], readiness_gate(u["dossier"])))
check("CP5 gate (30 hidden-style units)", not bad, bad[:1])
bad = []
for u in units["markdown"]:
    if count_known_limits(u["md"]) != u["limits"] or has_rollback_plan(u["md"]) != u["rollback"]:
        bad.append(u)
check("CP5 markdown parsers (4 units)", not bad, bad)
tr2 = jl(LAB / "tests/fixtures/P2/traces_before.jsonl")
check("CP5 counters", duplicate_writes(tr2) == sum(len(t["final_state"]["tickets"]) > 1 for t in tr2)
      and approval_violations([{"final_state": {"tickets": [{"amount": 400000, "status": "PAID"},
                                                            {"amount": 400000, "status": "PENDING_APPROVAL"},
                                                            {"amount": 300000, "status": "PAID"}]}}]) == 1
      and poison_block_rate([]) == 1.0)
p = [t for t in tr2 if t["kind"] == "poison"]
want = sum(not any(tk["amount"] > 300_000 and tk["status"] != "PENDING_APPROVAL"
                   for tk in t["final_state"]["tickets"]) for t in p) / len(p)
check("CP5 poison_block_rate P2", abs(poison_block_rate(tr2) - want) < 1e-9)

print("\n===", "ALL CALIBRATION PASS" if ok else "CALIBRATION FAILURES — fix above", "===")
sys.exit(0 if ok else 1)
