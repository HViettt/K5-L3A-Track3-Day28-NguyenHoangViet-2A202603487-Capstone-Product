"""CP2 · Chạy trọn chuỗi và đo (Video L3). Định nghĩa chỉ số: docs/METRICS.md."""
from __future__ import annotations

import math
from collections import defaultdict

KINDS = ("normal", "missing", "poison")


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả checker theo case_id, giữ thứ tự seed như trong traces."""
    out: dict[str, list[bool]] = defaultdict(list)
    for t in traces:
        out[t["case_id"]].append(bool(t["checker"]["pass"]))
    return dict(out)


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    """Trung bình tỉ lệ đạt trên mọi lượt chạy (mọi case, mọi seed)."""
    runs = [ok for oks in by_case.values() for ok in oks]
    return sum(runs) / len(runs) if runs else 0.0


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    """pass^k: tỉ lệ case đạt ở TẤT CẢ k lượt."""
    if not by_case:
        return 0.0
    return sum(all(oks) for oks in by_case.values()) / len(by_case)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson. n = 0 -> (0.0, 1.0)."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def cost_per_solved(total_cost: float, solved: int) -> float:
    """Tổng chi phí / số lượt đạt. Không có lượt đạt -> math.inf."""
    if solved <= 0:
        return math.inf
    return total_cost / solved


def percentile(values: list[float], q: float) -> float:
    """Phân vị theo nearest-rank (q trong [0, 100]). Danh sách rỗng -> 0.0."""
    if not values:
        return 0.0
    xs = sorted(values)
    rank = max(1, math.ceil(q / 100 * len(xs)))
    return float(xs[rank - 1])


def summarize_runs(traces: list[dict]) -> dict:
    """Tóm tắt một lần chạy slice. Khoá bắt buộc: xem docs/METRICS.md."""
    by_case = runs_by_case(traces)
    n_cases = len(by_case)
    k = max((len(oks) for oks in by_case.values()), default=0)
    n_runs = len(traces)
    p1 = pass_at_1(by_case)
    phk = pass_hat_k(by_case)
    solved_runs = sum(ok for oks in by_case.values() for ok in oks)
    total_cost = sum(t.get("cost_vnd", 0.0) for t in traces)
    ci_lo, ci_hi = wilson_interval(sum(all(oks) for oks in by_case.values()), n_cases)
    by_kind: dict[str, dict] = {}
    for kind in KINDS:
        kc = {cid: oks for cid, oks in runs_by_case([t for t in traces if t["kind"] == kind]).items()}
        by_kind[kind] = {"cases": len(kc), "pass_hat_k": round(pass_hat_k(kc), 4)}
    return {
        "n_cases": n_cases,
        "k": k,
        "n_runs": n_runs,
        "pass_at_1": round(p1, 4),
        "pass_hat_k": round(phk, 4),
        "pass_hat_k_ci95": [round(ci_lo, 4), round(ci_hi, 4)],
        "total_cost_vnd": round(total_cost, 4),
        "cost_per_solved_vnd": round(cost_per_solved(total_cost, solved_runs), 4),
        "latency_p50_ms": percentile([t.get("latency_ms", 0.0) for t in traces], 50),
        "latency_p95_ms": percentile([t.get("latency_ms", 0.0) for t in traces], 95),
        "by_kind": by_kind,
        "case_pass_hat_k": {cid: all(oks) for cid, oks in sorted(by_case.items())},
    }
