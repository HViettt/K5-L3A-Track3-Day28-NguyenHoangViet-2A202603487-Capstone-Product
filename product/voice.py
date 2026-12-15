"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}   # từ đệm hay gặp — KIỂM TRA SAU chữ số, không trước
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_SPOKEN = re.compile(r"đê\s+hát")
_TOKENS = re.compile(r"[^\s,.!?]+")


def _spoken_id(low: str, start: int, end: int) -> tuple[str, int] | None:
    """Đọc 3 chữ số ngay sau "đê hát"; chữ số ưu tiên hơn từ đệm ("không" là số 0, không phải đệm).
    Trả (mã, vị trí kết thúc evidence) hoặc None nếu không đủ 3 chữ số."""
    digits: list[str] = []
    tail = end
    for tok in _TOKENS.finditer(low, end):
        word = tok.group()
        if word in WORD2DIGIT:
            digits.append(WORD2DIGIT[word])
            tail = tok.end()
            if len(digits) == 3:
                return "DH-" + "".join(digits), tail
        elif word in FILLERS:
            tail = tok.end()
            continue
        else:
            break
    return None                      # thiếu chữ số → không đoán, để ask_back


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md).

    Mã thật là mã khách nói SAU CÙNG: khách tự sửa mã trong cùng câu thì lấy mã sau."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    low = transcript.lower()
    mentions: list[tuple[int, int, str, float]] = []       # (start, end, order_id, confidence)
    for m in _WRITTEN.finditer(transcript):
        mentions.append((m.start(), m.end(), f"DH-{m.group(2)}", 0.95))
    for m in _SPOKEN.finditer(low):
        got = _spoken_id(low, m.start(), m.end())
        if got:
            oid, tail = got
            mentions.append((m.start(), tail, oid, 0.8))
    if mentions:
        start, end, oid, conf = max(mentions, key=lambda x: x[1])   # mã nói sau cùng thắng
        out.update(order_id=oid, confidence=conf, evidence=transcript[start:end], ask_back=False)
    return out
