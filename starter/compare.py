"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Bảng 2×2 theo case (pass^k). Chỉ xét case có ở cả hai bên.

    Khoá: both_pass, both_fail, fixed (trượt -> đạt), broken (đạt -> trượt).
    """
    table = {"both_pass": 0, "both_fail": 0, "fixed": 0, "broken": 0}
    for cid in before:
        if cid not in after:
            continue
        b, a = bool(before[cid]), bool(after[cid])
        if b and a:
            table["both_pass"] += 1
        elif not b and not a:
            table["both_fail"] += 1
        elif not b and a:
            table["fixed"] += 1
        else:
            table["broken"] += 1
    return table


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """p-value hai phía của kiểm định McNemar chính xác (nhị thức, p = 0,5). Không có cặp lệch -> 1.0."""
    n = fixed + broken
    if n == 0:
        return 1.0
    tail = sum(comb(n, k) for k in range(0, min(fixed, broken) + 1)) / 2 ** n
    return min(1.0, 2.0 * tail)


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Luật "không dời cột gôn": cả hai lần chạy dùng đúng manifest đã đóng băng.

    Manifest rỗng/thiếu là không có manifest: fail-closed, không bao giờ coi là khớp."""
    vals = [(s or "").strip() for s in (sha_before, sha_after, frozen_sha)]
    return all(vals) and len(set(vals)) == 1


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """before/after: kết quả summarize_runs. Trả bảng so sánh cho results/cp4_compare.json."""
    by_before = {cid: ok for cid, ok in before["case_pass_hat_k"].items()}
    by_after = {cid: ok for cid, ok in after["case_pass_hat_k"].items()}
    paired = paired_table(by_before, by_after)
    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": paired,
        "mcnemar_p": round(mcnemar_exact_p(paired["fixed"], paired["broken"]), 6),
        "delta_pass_hat_k": round(after["pass_hat_k"] - before["pass_hat_k"], 4),
        "delta_cost_per_solved_vnd": round(after["cost_per_solved_vnd"] - before["cost_per_solved_vnd"], 4),
        "regressed_cases": sorted(cid for cid, ok in by_before.items()
                                  if ok and not by_after.get(cid, ok)),
    }
