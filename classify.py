from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List

from models import Classification, DimensionTokens
from normalize import normalize_text
from taxonomy import DEFAULT_TAXONOMY


def contains_any(text: str, phrases: Iterable[str]) -> bool:
    return any(p and normalize_text(p) in text for p in phrases)


def classify_item(normalized_text: str, tokens: DimensionTokens) -> Classification:
    """Nhận diện đầu mục chuẩn bằng rule + tín hiệu kích thước."""
    text = normalized_text
    candidates: List[Dict[str, Any]] = []

    # Heuristic ưu tiên theo pattern đặc thù trước.
    has_rect = len(tokens.rectangles) > 0
    has_two_rects = len(tokens.rectangles) >= 2
    has_d = len(tokens.diameters) > 0
    has_two_d = len(tokens.diameters) >= 2

    # Côn
    if re.search(r"\b(con|thu|giam|noi giam|chuyen tiet dien|vuong.?tron)\b", text):
        if has_rect and has_d:
            return Classification("Côn vuông-tròn", "REDUCER_RECT_ROUND", "RECT_DIAMETER_LENGTH", 0.94, "keyword côn/chuyển + rectangle + diameter")
        if has_two_rects:
            return Classification("Côn vuông-vuông", "REDUCER_RECT_RECT", "RECT_RECT_LENGTH", 0.94, "keyword côn/chuyển + >=2 rectangles")
        if has_two_d or ("tron" in text and has_d):
            return Classification("Côn ống tròn", "REDUCER_ROUND_ROUND", "ROUND_ROUND_LENGTH", 0.88, "keyword côn/chuyển + round diameter")
        return Classification("Côn vuông-vuông", "REDUCER_RECT_RECT", "RECT_RECT_LENGTH", 0.68, "keyword côn nhưng thiếu pattern rõ", [])

    # Cút/co
    if re.search(r"\b(cut|co|elbow|chech|chuyen huong|goc)\b", text):
        angle = tokens.angles[0].angle if tokens.angles else 90
        if ("tron" in text or has_d) and not has_rect:
            return Classification(f"Cút {angle} độ ống tròn", "ELBOW_ROUND", "ELBOW_ROUND_RADIUS", 0.90, "keyword cút/co + diameter/round")
        return Classification(f"Cút {angle} độ ống vuông", "ELBOW_RECT", "ELBOW_RECT_RADIUS", 0.88, "keyword cút/co + rectangle/default square")

    # Chân rẽ
    if re.search(r"chan re|got giay|got giay|co chich|branch boot|noi chan", text):
        if has_d:
            return Classification("Chân rẽ Vuông-Tròn", "BRANCH_RECT_ROUND", "BRANCH_RECT_ROUND", 0.88, "keyword chân rẽ + diameter")
        return Classification("Chân rẽ vuông", "BRANCH_RECT", "BRANCH_RECT", 0.86, "keyword chân rẽ")

    # Bịt đầu, gồm cả CSV lỗi dấu kiểu b?t ??u.
    if re.search(r"bit dau|dau bit|bit 1 dau|phu kien bit|b.t\s*.{0,12}(?:d.u|\?\?u|u)", text):
        if "tron" in text or has_d and not has_rect:
            return Classification("Phụ kiện bịt đầu ống tròn", "CAP_ROUND", "CAP_ROUND", 0.86, "keyword bịt đầu + round")
        return Classification("Phụ kiện bịt đầu", "CAP_RECT", "CAP_RECT", 0.86, "keyword bịt đầu")

    # Z chuyển
    if re.search(r"z chuyen|chuyen cao do|\bluon\b|z-shape", text):
        if "tron" in text or (has_d and not has_rect):
            return Classification("Z chuyển tròn", "Z_OFFSET_ROUND", "Z_OFFSET_ROUND", 0.86, "keyword Z chuyển + round")
        return Classification("Z chuyển", "Z_OFFSET_RECT", "Z_OFFSET_RECT", 0.86, "keyword Z chuyển")

    # Tê/Y
    if re.search(r"\b(te|tee|nga 3|nga ba|chac ba|y ong|y tron)\b", text):
        if "tron" in text or has_d:
            return Classification("Tê ống tròn", "TEE_ROUND", "ROUND_ROUND_LENGTH", 0.85, "keyword tê + round")
        return Classification("Tê", "TEE_RECT", "RECT_RECT_LENGTH", 0.82, "keyword tê")

    # Cửa gió / hộp
    if re.search(r"hop gio|box gio|hop cua gio|hop box", text):
        return Classification("Hộp cửa gió 5 mặt kín", "BOX_GRILLE", "BOX_RECT_LENGTH", 0.88, "keyword hộp/box gió")
    if re.search(r"cua gio|mieng gio|louver|sag|eag|rag|slot|nan bau duc|nan z|khuech tan", text):
        return Classification("Cửa gió", "GRILLE", "FACE_RECT", 0.86, "keyword cửa gió/miệng gió")

    # Van
    if re.search(r"\b(van|vcd|md|nrd|prd|fd|mfd|obd)\b", text):
        round_van = "tròn" in text or "tron" in text or (has_d and not has_rect)
        item = "Van tròn" if round_van else "Van vuông"
        return Classification(item, "VAN", "VAN", 0.82, "keyword van")

    # Ống gió mềm/tròn/thẳng
    if re.search(r"ong gio mem|ong mem|flexible", text):
        return Classification("Ống gió mềm", "DUCT_FLEX", "ROUND_LENGTH", 0.88, "keyword ống gió mềm")
    if re.search(r"ong gio tron|ong tron|round duct", text) or (has_d and not has_rect and re.search(r"ong|duct|gio", text)):
        return Classification("Ống gió tròn", "DUCT_ROUND", "ROUND_LENGTH", 0.86, "keyword/pattern ống tròn")
    # Trường hợp CSV lỗi dấu: '?ng gio th?ng' vẫn có 'gio' + rect.
    if re.search(r"ong gio|air duct|duct|gio", text) and has_rect:
        return Classification("Ống gió thẳng", "DUCT_STRAIGHT_RECT", "RECT_LENGTH", 0.84, "keyword ống/gió + rectangle")

    # Fallback theo taxonomy alias đơn giản.
    for rule in DEFAULT_TAXONOMY:
        if rule.code == "GENERIC":
            continue
        if contains_any(text, rule.excludes):
            continue
        matched_aliases = [a for a in rule.aliases if normalize_text(a) in text]
        if matched_aliases:
            score = min(0.95, rule.base_score + 0.08 * len(matched_aliases))
            candidates.append({
                "standard_item": rule.standard_item,
                "item_code": rule.code,
                "template": rule.template,
                "confidence": round(score, 3),
                "matched_aliases": matched_aliases,
            })

    if candidates:
        candidates.sort(key=lambda x: x["confidence"], reverse=True)
        best = candidates[0]
        return Classification(
            standard_item=best["standard_item"],
            item_code=best["item_code"],
            template=best["template"],
            confidence=float(best["confidence"]),
            reason=f"matched aliases: {best.get('matched_aliases')}",
            candidates=candidates[:5],
        )

    return Classification("Không xác định", "UNKNOWN", "GENERIC", 0.20, "no rule matched")
