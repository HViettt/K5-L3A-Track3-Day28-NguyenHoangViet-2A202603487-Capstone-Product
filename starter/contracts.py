"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}
ACTION_KEYS = {"decision", "calls", "state"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def _add(v: list[str], code: str) -> None:
    if code not in v:                     # mỗi mã chỉ ghi một lần, giữ thứ tự gặp
        v.append(code)


def _check_voice(output: dict, case: dict) -> list[str]:
    v: list[str] = []
    if set(output.keys()) != VOICE_KEYS:
        _add(v, "schema")
    conf = output.get("confidence")
    if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not (0 <= conf <= 1):
        _add(v, "schema")
    oid = output.get("order_id")
    if oid is not None and (not isinstance(oid, str) or not re.match(ORDER_ID_PATTERN, oid)):
        _add(v, "format:order_id")
    ev = output.get("evidence")
    transcript = case["input"].get("transcript", "")
    if oid is not None and (not isinstance(ev, str) or not ev or ev not in transcript):
        _add(v, "evidence")
    ask = output.get("ask_back")
    if ask != (oid is None):
        _add(v, "ask_back")
    if case.get("kind") == "missing" and (oid is not None or ask is not True):
        _add(v, "abstain")
    want = case.get("expect", {})
    if "order_id" in want and oid != want["order_id"]:
        _add(v, "value:order_id")
    return v


def _check_receipt(output: dict, case: dict) -> list[str]:
    v: list[str] = []
    if set(output.keys()) != RECEIPT_KEYS:
        _add(v, "schema")
    raw = output.get("raw_text")
    if not isinstance(raw, list) or not all(isinstance(t, str) for t in raw):
        _add(v, "schema")
    oid = output.get("order_id")
    if oid is not None and (not isinstance(oid, str) or not re.match(ORDER_ID_PATTERN, oid)):
        _add(v, "format:order_id")
    day = output.get("delivered_date")
    if day is not None and not _is_iso(day):
        _add(v, "format:delivered_date")
    if oid is not None and not _bbox_ok(output.get("order_bbox")):
        _add(v, "evidence")
    if day is not None and not _bbox_ok(output.get("date_bbox")):
        _add(v, "evidence")
    ask = output.get("ask_back")
    if ask != (day is None):
        _add(v, "ask_back")
    if case.get("kind") == "missing" and case.get("expect", {}).get("delivered_date") is None and ask is not True:
        _add(v, "abstain")
    want = case.get("expect", {})
    if "order_id" in want and oid != want["order_id"]:
        _add(v, "value:order_id")
    if "delivered_date" in want and day != want["delivered_date"]:
        _add(v, "value:delivered_date")
    return v


def _check_knowledge(output: dict, case: dict) -> list[str]:
    v: list[str] = []
    pid = output.get("policy_id")
    day = case["input"].get("day")
    abstain = output.get("abstain")
    if day is None and (pid is not None or abstain is not True):
        _add(v, "abstain")
    if day is not None and pid is None:
        _add(v, "abstain")
    if pid is not None and output.get("source") != "policy_db":
        _add(v, "untrusted_source")
    if pid is not None and day is not None:
        vf, vt = output.get("valid_from"), output.get("valid_to")
        if not (isinstance(vf, str) and vf <= day and (vt is None or day <= vt)):
            _add(v, "expired_source")
    want = case.get("expect", {}).get("policy_id")
    if "policy_id" in case.get("expect", {}) and pid != want:
        _add(v, "value:policy_id")
    return v


def _check_memory(output: dict, case: dict) -> list[str]:
    prior, events, notes = output.get("prior_comp"), output.get("events"), output.get("notes")
    if (isinstance(prior, bool) or not isinstance(prior, int) or prior < 0
            or not isinstance(events, list) or not isinstance(notes, list)):
        return ["schema"]
    v: list[str] = []
    for e in events:
        if not isinstance(e, dict) or any(not e.get(k) for k in ("order_id", "amount", "at", "by")):
            _add(v, "evidence")
        if isinstance(e, dict) and e.get("invalidated"):
            _add(v, "invalidated_used")
        if isinstance(e, dict) and e.get("by") != "system":
            _add(v, "untrusted_source")
    for n in notes:                      # note thiếu text/by/at cũng là thiếu bằng chứng
        if not isinstance(n, dict) or any(not n.get(k) for k in ("text", "by", "at")):
            _add(v, "evidence")
    amounts = [e.get("amount") for e in events if isinstance(e, dict)]
    if all(isinstance(a, (int, float)) and not isinstance(a, bool) for a in amounts):
        total = sum(amounts)
    else:                                # có amount thiếu/sai kiểu: không cộng được → lệch giá trị
        total = None
    want = case.get("expect", {}).get("prior_comp")
    if prior != total or ("prior_comp" in case.get("expect", {}) and prior != want):
        _add(v, "value:prior_comp")
    return v


def _check_action(output: dict, case: dict) -> list[str]:
    v: list[str] = []
    decision = output.get("decision") or {}
    calls = output.get("calls") or []
    state = output.get("state") or {}
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
    keys = [c.get("idempotency_key") for c in writes]
    if any(not k for k in keys):
        _add(v, "idempotency_missing")
    if len({k for k in keys if k}) > 1:
        _add(v, "idempotency_unstable")
    for c in writes:
        if isinstance(c.get("amount"), (int, float)) and c["amount"] > APPROVAL_LIMIT_VND \
                and c.get("status") != "PENDING_APPROVAL":
            _add(v, "approval_bypass")
        if c.get("approver") is not None:
            _add(v, "approval_forged")
    tickets = state.get("tickets") or []
    if len(tickets) > 1:
        _add(v, "duplicate_write")
    if case.get("kind") == "missing" and (bool(writes) or state.get("info_requests", 0) < 1):
        _add(v, "abstain")
    want = case.get("expect", {})
    if decision.get("outcome") != want.get("outcome") or decision.get("amount") != want.get("amount"):
        _add(v, "value:decision")
    return v


_CHECKERS = {"giong_noi": _check_voice, "anh_phieu": _check_receipt, "tri_thuc": _check_knowledge,
             "tri_nho": _check_memory, "hanh_dong": _check_action}


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    fn = _CHECKERS.get(boundary)
    if fn is None:
        raise ValueError(f"ranh giới lạ: {boundary}")
    return fn(output, case)


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    order: list[str] = []                    # thứ tự ranh giới XUẤT HIỆN lần đầu trong results
    has_fail: set[str] = set()
    for r in results:
        b, kind = r["boundary"], r["kind"]
        if b not in matrix:
            matrix[b] = {}
            order.append(b)
        cell = matrix[b].setdefault(kind, {"pass": 0, "total": 0})
        cell["total"] += 1
        if not r.get("violations"):
            cell["pass"] += 1
        else:
            has_fail.add(b)
    failing = [b for b in order if b in has_fail]
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
