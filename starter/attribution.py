"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from datetime import date, datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")

_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y")


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value, str):
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _iso_ok(value) -> bool:
    return isinstance(value, str) and bool(re.match(DATE_PATTERN, value)) and normalize_date(value) == value


def _sense_broken(trace: dict) -> bool:
    slots = trace.get("gold", {}).get("slots", {})
    steps = trace.get("steps", {})
    voice, receipt = steps.get("voice"), steps.get("receipt")
    if voice is None or receipt is None:          # một giác quan không có đầu ra
        return True
    if voice.get("order_id") != slots.get("voice_order_id"):
        return True
    if receipt.get("order_id") != slots.get("receipt_order_id"):
        return True
    if normalize_date(receipt.get("delivered_date")) != slots.get("delivered_date"):
        return True
    return False


def _contract_broken(trace: dict) -> bool:
    day = trace.get("steps", {}).get("receipt", {}).get("delivered_date")
    return day is not None and not _iso_ok(day)


def _know_broken(trace: dict) -> bool:
    steps = trace.get("steps", {})
    gold = trace.get("gold", {})
    knowledge, memory = steps.get("knowledge"), steps.get("memory")
    if (knowledge or {}).get("policy_id") != gold.get("policy_id"):
        return True
    if gold.get("outcome") != "ASK_BACK" and (memory or {}).get("prior_comp") != gold.get("prior_comp"):
        return True
    return False


def _decide_broken(trace: dict) -> bool:
    decision = trace.get("steps", {}).get("decision")
    gold = trace.get("gold", {})
    if not decision:
        return True
    return decision.get("outcome") != gold.get("outcome") or decision.get("amount") != gold.get("amount")


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    checker = trace.get("checker", {})
    # CHECKER xét trước mọi quy tắc khác, kể cả khi checker tự bảo lượt này đạt.
    # "Không đọc trạng thái" = read_from khác "state" (thiếu trường cũng vậy);
    # kết luận phải khác với phán quyết dựa trên trạng thái thật (state_pass).
    if checker.get("read_from") != "state" and "state_pass" in checker \
            and checker.get("pass") != checker.get("state_pass"):
        return "CHECKER"
    if checker.get("pass"):
        return None
    if _sense_broken(trace):
        return "SENSE"
    if _contract_broken(trace):
        return "CONTRACT"
    if _know_broken(trace):
        return "KNOW"
    if _decide_broken(trace):
        return "DECIDE"
    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    table = {label: 0 for label in LABELS}
    for t in traces:
        label = tag_failure(t)
        if label is not None:
            table[label] += 1
    return table


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z.

    Bỏ qua nhãn có count = 0. Không còn lỗi -> None.
    """
    candidates = [(label, table[label] / fix_cost[label])
                  for label in sorted(table)
                  if table.get(label, 0) > 0 and label in fix_cost]
    if not candidates:
        return None
    return max(candidates, key=lambda kv: kv[1])[0]


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    out: dict[str, dict[str, int]] = {}
    for t in traces:
        label = tag_failure(t)
        if label is None:
            continue
        kind = t.get("kind", "normal")
        row = out.setdefault(kind, {})
        row[label] = row.get(label, 0) + 1
    return out
