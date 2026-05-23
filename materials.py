from __future__ import annotations

from typing import Any, Dict, List, Tuple

from models import Classification, DimensionTokens
from templates import REQUIRED_FIELDS


def infer_material(tokens: DimensionTokens, dimensions: Dict[str, Any], cls: Classification) -> Dict[str, Any]:
    """Suy luận vật liệu mức tối thiểu. Có thể thay bằng rule engine chi tiết hơn sau."""
    material: Dict[str, Any] = {
        "zinc": tokens.zinc,
        "thickness_mm": tokens.thickness_mm,
        "fire_rating": tokens.fire_rating,
        "source": "extracted" if (tokens.zinc or tokens.thickness_mm or tokens.fire_rating) else None,
    }

    # Default đơn giản theo cạnh lớn nhất nếu là ống/phụ kiện tôn và chưa có thickness.
    if material["thickness_mm"] is None and cls.item_code not in {"UNKNOWN", "GRILLE", "DUCT_FLEX"}:
        vals = [v for v in dimensions.values() if isinstance(v, (int, float))]
        max_edge = max(vals) if vals else 0
        if max_edge:
            if max_edge < 400:
                t = 0.58
            elif max_edge < 1500:
                t = 0.75
            elif max_edge < 2000:
                t = 0.95
            else:
                t = 1.15
            material["thickness_mm"] = t
            material["source"] = "default_by_size"
    if material["zinc"] is None and material.get("thickness_mm") is not None:
        material["zinc"] = "Z8"
        material["source"] = material["source"] or "default"

    code_parts = []
    if material.get("zinc"):
        code_parts.append(str(material["zinc"]))
    if material.get("thickness_mm") is not None:
        code_parts.append(f"{material['thickness_mm']}mm")
    if material.get("fire_rating"):
        code_parts.append(str(material["fire_rating"]))
    material["code"] = "-".join(code_parts) if code_parts else None
    return material


def validate_result(cls: Classification, dimensions: Dict[str, Any], warnings: List[str]) -> Tuple[bool, bool, List[str], float]:
    template = cls.template
    required = REQUIRED_FIELDS.get(template, [])
    out_warnings = list(warnings)
    missing = [f for f in required if dimensions.get(f) in [None, "", 0, 0.0]]

    if cls.item_code == "UNKNOWN":
        out_warnings.append("unknown_item")

    for f in missing:
        out_warnings.append(f"missing_required_field:{f}")

    # Confidence giảm nếu thiếu field hoặc dùng default nhiều.
    confidence = cls.confidence
    confidence -= 0.08 * len(missing)
    confidence -= 0.03 * sum(1 for w in out_warnings if "defaulted" in w or "calculated" in w)
    confidence = max(0.05, min(0.99, confidence))

    valid = len(missing) == 0 and cls.item_code != "UNKNOWN"
    needs_review = (not valid) or confidence < 0.75 or any("unknown" in w for w in out_warnings)
    return valid, needs_review, out_warnings, round(confidence, 3)
