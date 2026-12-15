"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md).

    "Có hiệu lực" cần ĐỦ HAI MỐC: valid_from ≤ ngày giao ≤ valid_to (valid_to None = chưa hết)."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    for p in policies:
        if p.get("source") != "policy_db":
            continue
        if p["valid_from"] <= day and (p.get("valid_to") is None or day <= p["valid_to"]):
            return {**p, "abstain": False}
    return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
