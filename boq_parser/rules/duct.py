from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from ..models import Classification, Diameter, DimensionTokens, Length, Radius, Rectangle
from ..normalization import normalize_text

@dataclass
class ItemRule:
    code: str
    standard_item: str
    template: str
    aliases: List[str]
    excludes: List[str] = field(default_factory=list)
    base_score: float = 0.55


DEFAULT_TAXONOMY: List[ItemRule] = [
    ItemRule("DUCT_STRAIGHT_RECT", "Ống gió thẳng", "RECT_LENGTH", ["ong gio thang", "ong gio", "air duct", "duct"]),
    ItemRule("DUCT_ROUND", "Ống gió tròn", "ROUND_LENGTH", ["ong gio tron", "ong tron", "round duct"], ["con", "cut", "co", "te", "chan re"]),
    ItemRule("DUCT_FLEX", "Ống gió mềm", "ROUND_LENGTH", ["ong gio mem", "ong mem", "flexible duct", "ong mem ord"]),
    ItemRule("REDUCER_RECT_RECT", "Côn vuông-vuông", "RECT_RECT_LENGTH", ["con vuong vuong", "con thu vuong", "thu vuong", "giam vuong", "chuyen tiet dien vuong"]),
    ItemRule("REDUCER_RECT_ROUND", "Côn vuông-tròn", "RECT_DIAMETER_LENGTH", ["con vuong tron", "vuong tron", "vuong-tron", "chuyen vuong sang tron", "chuyen tiet dien vuong tron"]),
    ItemRule("REDUCER_ROUND_ROUND", "Côn ống tròn", "ROUND_ROUND_LENGTH", ["con ong tron", "con tron", "thu d", "giam d"]),
    ItemRule("ELBOW_RECT", "Cút ống vuông", "ELBOW_RECT_RADIUS", ["cut", "co", "elbow", "chuyen huong", "chech", "goc"], ["tron"]),
    ItemRule("ELBOW_ROUND", "Cút ống tròn", "ELBOW_ROUND_RADIUS", ["cut tron", "co tron", "elbow round", "chech tron"]),
    ItemRule("TEE_RECT", "Tê", "RECT_RECT_LENGTH", ["te", "nga 3", "nga ba", "tee", "chac ba"]),
    ItemRule("TEE_ROUND", "Tê ống tròn", "ROUND_ROUND_LENGTH", ["te ong tron", "te tron", "tee round"]),
    ItemRule("BRANCH_RECT", "Chân rẽ vuông", "BRANCH_RECT", ["chan re", "got giay", "got giay", "co chich", "branch boot"]),
    ItemRule("BRANCH_RECT_ROUND", "Chân rẽ Vuông-Tròn", "BRANCH_RECT_ROUND", ["chan re vuong tron", "got giay vuong tron", "co chich tron"]),
    ItemRule("CAP_RECT", "Phụ kiện bịt đầu", "CAP_RECT", ["bit dau", "bit 1 dau", "dau bit", "nut bit", "phu kien bit dau"]),
    ItemRule("CAP_ROUND", "Phụ kiện bịt đầu ống tròn", "CAP_ROUND", ["bit dau ong tron", "bit dau tron"]),
    ItemRule("Z_OFFSET_RECT", "Z chuyển", "Z_OFFSET_RECT", ["z chuyen", "luon", "chuyen cao do", "z-shape"]),
    ItemRule("Z_OFFSET_ROUND", "Z chuyển tròn", "Z_OFFSET_ROUND", ["z chuyen tron", "luon tron"]),
    ItemRule("GRILLE", "Cửa gió", "FACE_RECT", ["cua gio", "mieng gio", "louver", "sag", "eag", "rag", "slot", "nan bau duc", "khuech tan"]),
    ItemRule("BOX_GRILLE", "Hộp cửa gió 5 mặt kín", "BOX_RECT_LENGTH", ["hop gio", "box gio", "hop cua gio", "hop box"]),
    ItemRule("VAN", "Van", "VAN", ["van", "vcd", "md", "nrd", "prd", "fd", "mfd", "obd"]),
    ItemRule("GENERIC", "Không xác định", "GENERIC", []),
]


def contains_any(text: str, phrases: Iterable[str]) -> bool:
    return any(phrase and normalize_text(phrase) in text for phrase in phrases)


def classify_item(normalized_text: str, tokens: DimensionTokens) -> Classification:
    """Nhận diện đầu mục chuẩn bằng rule + tín hiệu kích thước."""
    text = normalized_text
    candidates: List[Dict[str, Any]] = []

    has_rect = len(tokens.rectangles) > 0
    has_two_rects = len(tokens.rectangles) >= 2
    has_diameter = len(tokens.diameters) > 0
    has_two_diameters = len(tokens.diameters) >= 2

    if re.search(r"silicol|silicon|silicone", text):
        return Classification("Silicol chống cháy", "SILICOL", "NO_DIM", 0.90, "keyword silicol")
    if re.search(r"bao on|cao su l.u hoa|cao su luu hoa|atata|aeroflex|amarflex|tpflex", text):
        return Classification("Bảo ôn", "INSULATION", "NO_DIM", 0.86, "keyword bảo ôn/cao su lưu hoá")
    if re.search(r"lap la|l.p la|l.p.*ton|dai ton|thanh ton", text):
        return Classification("Lập là tôn", "STRIP_TON", "STRIP_WIDTH", 0.82, "keyword lập là tôn")

    if re.search(r"\b(con|thu|giam|noi giam|chuyen tiet dien|vuong.?tron)\b", text):
        if has_rect and has_diameter:
            return Classification("Côn vuông-tròn", "REDUCER_RECT_ROUND", "RECT_DIAMETER_LENGTH", 0.94, "keyword côn/chuyển + rectangle + diameter")
        if has_two_rects:
            return Classification("Côn vuông-vuông", "REDUCER_RECT_RECT", "RECT_RECT_LENGTH", 0.94, "keyword côn/chuyển + >=2 rectangles")
        if has_two_diameters or ("tron" in text and has_diameter):
            return Classification("Côn ống tròn", "REDUCER_ROUND_ROUND", "ROUND_ROUND_LENGTH", 0.88, "keyword côn/chuyển + round diameter")
        return Classification("Côn vuông-vuông", "REDUCER_RECT_RECT", "RECT_RECT_LENGTH", 0.68, "keyword côn nhưng thiếu pattern rõ", [])

    elbow_match = (
        re.search(r"\b(cut|elbow|chech|chuyen huong|goc)\b", text)
        or re.search(r"\bco\s*(?:15|30|45|60|90|\d{2,3}\s*do|d?\d{2,5}|[0-9]+x[0-9]+)", text)
    )
    if elbow_match:
        angle = tokens.angles[0].angle if tokens.angles else 90
        if ("tron" in text or has_diameter) and not has_rect:
            return Classification(f"Cút {angle} độ ống tròn", "ELBOW_ROUND", "ELBOW_ROUND_RADIUS", 0.90, "keyword cút/co + diameter/round")
        return Classification(f"Cút {angle} độ ống vuông", "ELBOW_RECT", "ELBOW_RECT_RADIUS", 0.88, "keyword cút/co + rectangle/default square")

    if re.search(r"chan re|chan r\?|got giay|got giay|co chich|branch boot|noi chan", text):
        if has_diameter:
            return Classification("Chân rẽ Vuông-Tròn", "BRANCH_RECT_ROUND", "BRANCH_RECT_ROUND", 0.88, "keyword chân rẽ + diameter")
        return Classification("Chân rẽ vuông", "BRANCH_RECT", "BRANCH_RECT", 0.86, "keyword chân rẽ")

    if re.search(r"bit dau|dau bit|bit 1 dau|phu kien bit|b.t\s*.{0,12}(?:d.u|\?\?u|u)", text):
        if "tron" in text or has_diameter and not has_rect:
            return Classification("Phụ kiện bịt đầu ống tròn", "CAP_ROUND", "CAP_ROUND", 0.86, "keyword bịt đầu + round")
        return Classification("Phụ kiện bịt đầu", "CAP_RECT", "CAP_RECT", 0.86, "keyword bịt đầu")

    if re.search(r"z chuyen|z chuy\?n|chuyen cao do|\bluon\b|z-shape", text):
        if "tron" in text or (has_diameter and not has_rect):
            return Classification("Z chuyển tròn", "Z_OFFSET_ROUND", "Z_OFFSET_ROUND", 0.86, "keyword Z chuyển + round")
        return Classification("Z chuyển", "Z_OFFSET_RECT", "Z_OFFSET_RECT", 0.86, "keyword Z chuyển")

    if re.search(r"\b(te|tee|nga 3|nga ba|chac ba|y ong|y tron)\b", text):
        if "tron" in text or has_diameter:
            return Classification("Tê ống tròn", "TEE_ROUND", "ROUND_ROUND_LENGTH", 0.85, "keyword tê + round")
        return Classification("Tê", "TEE_RECT", "RECT_RECT_LENGTH", 0.82, "keyword tê")

    if re.search(r"hop gio|box gio|hop cua gio|hop box", text):
        return Classification("Hộp cửa gió 5 mặt kín", "BOX_GRILLE", "BOX_RECT_LENGTH", 0.88, "keyword hộp/box gió")
    if re.search(r"cua gio|mieng gio|louver|sag|eag|rag|slot|nan bau duc|nan z|khuech tan", text):
        return Classification("Cửa gió", "GRILLE", "FACE_RECT", 0.86, "keyword cửa gió/miệng gió")

    if re.search(r"\b(van|vcd|md|nrd|prd|fd|mfd|obd)\b", text):
        round_van = "tròn" in text or "tron" in text or (has_diameter and not has_rect)
        item = "Van tròn" if round_van else "Van vuông"
        return Classification(item, "VAN", "VAN", 0.82, "keyword van")

    if re.search(r"ong gio mem|ong mem|flexible", text):
        return Classification("Ống gió mềm", "DUCT_FLEX", "ROUND_LENGTH", 0.88, "keyword ống gió mềm")
    if re.search(r"ong gio tron|ong tron|round duct", text) or (has_diameter and not has_rect and re.search(r"ong|duct|gio", text)):
        return Classification("Ống gió tròn", "DUCT_ROUND", "ROUND_LENGTH", 0.86, "keyword/pattern ống tròn")
    if re.search(r"ong gio|air duct|duct|gio", text) and has_rect:
        return Classification("Ống gió thẳng", "DUCT_STRAIGHT_RECT", "RECT_LENGTH", 0.84, "keyword ống/gió + rectangle")

    for rule in DEFAULT_TAXONOMY:
        if rule.code == "GENERIC":
            continue
        if contains_any(text, rule.excludes):
            continue
        matched_aliases = [alias for alias in rule.aliases if normalize_text(alias) in text]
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
        candidates.sort(key=lambda item: item["confidence"], reverse=True)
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


REQUIRED_FIELDS: Dict[str, List[str]] = {
    "RECT_LENGTH": ["width", "height", "length"],
    "ROUND_LENGTH": ["diameter", "length"],
    "RECT_RECT_LENGTH": ["width1", "height1", "width2", "height2", "length"],
    "RECT_DIAMETER_LENGTH": ["width", "height", "diameter", "length"],
    "ROUND_ROUND_LENGTH": ["diameter1", "diameter2", "length"],
    "ELBOW_RECT_RADIUS": ["width", "height", "radius"],
    "ELBOW_ROUND_RADIUS": ["diameter", "radius"],
    "BRANCH_RECT": ["width1", "height1", "width2", "height2", "length"],
    "BRANCH_RECT_ROUND": ["width", "height", "diameter", "length"],
    "CAP_RECT": ["width", "height", "length"],
    "CAP_ROUND": ["diameter", "length"],
    "Z_OFFSET_RECT": ["width", "height", "length", "offset"],
    "Z_OFFSET_ROUND": ["diameter", "length", "offset"],
    "FACE_RECT": ["face_width", "face_height"],
    "BOX_RECT_LENGTH": ["width", "height", "length"],
    "VAN": [],
    "NO_DIM": [],
    "STRIP_WIDTH": ["width"],
    "GENERIC": [],
}


def first_rect(tokens: DimensionTokens, idx: int = 0) -> Optional[Rectangle]:
    return tokens.rectangles[idx] if len(tokens.rectangles) > idx else None


def first_diameter(tokens: DimensionTokens, idx: int = 0) -> Optional[Diameter]:
    return tokens.diameters[idx] if len(tokens.diameters) > idx else None


def first_length(tokens: DimensionTokens, idx: int = 0) -> Optional[Length]:
    return tokens.lengths[idx] if len(tokens.lengths) > idx else None


def first_radius(tokens: DimensionTokens, idx: int = 0) -> Optional[Radius]:
    return tokens.radii[idx] if len(tokens.radii) > idx else None


def apply_template(cls: Classification, tokens: DimensionTokens, unit: Optional[str] = None) -> Tuple[Dict[str, Any], List[str]]:
    """Map token kích thước vào field JSON theo template."""
    template = cls.template
    dims: Dict[str, Any] = {}
    warnings: List[str] = []

    r0, r1 = first_rect(tokens, 0), first_rect(tokens, 1)
    d0, d1 = first_diameter(tokens, 0), first_diameter(tokens, 1)
    l0 = first_length(tokens, 0)
    rad0 = first_radius(tokens, 0)
    angle0 = tokens.angles[0].angle if tokens.angles else None

    if template == "RECT_LENGTH":
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        if l0:
            dims["length"] = l0.l
        elif unit and normalize_text(unit) in {"m", "met", "meter"}:
            dims["length"] = 1000
            warnings.append("missing_length_defaulted_to_1000_because_unit_is_meter")

    elif template == "ROUND_LENGTH":
        if d0:
            dims["diameter"] = d0.d
        elif r0 and not d0:
            warnings.append("round_item_missing_diameter")
        if l0:
            dims["length"] = l0.l
        elif unit and normalize_text(unit) in {"m", "met", "meter"}:
            dims["length"] = 1000
            warnings.append("missing_length_defaulted_to_1000_because_unit_is_meter")

    elif template == "RECT_RECT_LENGTH":
        if r0:
            dims.update({"width1": r0.w, "height1": r0.h})
        if r1:
            dims.update({"width2": r1.w, "height2": r1.h})
        if l0:
            dims["length"] = l0.l
        else:
            vals = [value for value in [dims.get("width1"), dims.get("height1"), dims.get("width2"), dims.get("height2")] if value]
            if cls.item_code.startswith("REDUCER") and vals:
                max_width = max(vals)
                dims["length"] = max_width if max_width <= 300 else 500
                warnings.append(f"missing_length_defaulted_for_reducer:{dims['length']}")

    elif template == "RECT_DIAMETER_LENGTH":
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        if d0:
            dims["diameter"] = d0.d
        if l0:
            dims["length"] = l0.l
        else:
            vals = [value for value in [dims.get("width"), dims.get("height"), dims.get("diameter")] if value]
            if vals:
                max_width = max(vals)
                dims["length"] = max_width if max_width <= 300 else 500
                warnings.append(f"missing_length_defaulted_for_rect_round_reducer:{dims['length']}")

    elif template == "ROUND_ROUND_LENGTH":
        if d0:
            dims["diameter1"] = d0.d
        if d1:
            dims["diameter2"] = d1.d
        if l0:
            dims["length"] = l0.l
        elif d0 and d1 and cls.item_code == "REDUCER_ROUND_ROUND":
            diff = abs(d0.d - d1.d)
            dims["length"] = int(round(math.sqrt(3) * diff + 100, -2))
            warnings.append(f"missing_length_calculated_for_round_reducer:{dims['length']}")

    elif template == "ELBOW_RECT_RADIUS":
        if r0:
            dims.update({"width": r0.w, "height": r0.h, "width2": r0.w, "height2": r0.h})
        if rad0:
            dims["radius"] = rad0.r
        elif r0:
            dims["radius"] = int(round(r0.w / 2))
            warnings.append("missing_radius_defaulted_to_width_half")
        dims["angle"] = angle0 or 90

    elif template == "ELBOW_ROUND_RADIUS":
        if d0:
            dims.update({"diameter": d0.d, "diameter2": d0.d})
        if rad0:
            dims["radius"] = rad0.r
        elif d0:
            dims["radius"] = int(round(d0.d / 2))
            warnings.append("missing_radius_defaulted_to_diameter_half")
        dims["angle"] = angle0 or 90

    elif template == "BRANCH_RECT":
        if r0 and r1:
            dims.update({"width1": r0.w, "height1": r0.h, "width2": r1.w, "height2": r1.h})
        elif r0:
            dims.update({"width2": r0.w, "height2": r0.h, "width1": r0.w + 200, "height1": r0.h})
            warnings.append("branch_only_one_rectangle_treated_as_neck")
        dims["length"] = l0.l if l0 else 200
        if not l0:
            warnings.append("missing_length_defaulted_to_200_for_branch")

    elif template == "BRANCH_RECT_ROUND":
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        if d0:
            dims["diameter"] = d0.d
        if not r0 and d0:
            dims["width"] = d0.d + 150
            dims["height"] = d0.d
            warnings.append("missing_branch_main_rect_defaulted_from_diameter")
        dims["length"] = l0.l if l0 else 200
        if not l0:
            warnings.append("missing_length_defaulted_to_200_for_branch")

    elif template == "CAP_RECT":
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        dims["length"] = l0.l if l0 else 200
        if not l0:
            warnings.append("missing_length_defaulted_to_200_for_cap")

    elif template == "CAP_ROUND":
        if d0:
            dims["diameter"] = d0.d
        dims["length"] = l0.l if l0 else 200
        if not l0:
            warnings.append("missing_length_defaulted_to_200_for_round_cap")

    elif template == "Z_OFFSET_RECT":
        if r0:
            dims.update({"width": r0.w, "height": r0.h, "width2": r0.w, "height2": r0.h})
        if l0:
            dims["length"] = l0.l
        dims["offset"] = rad0.r if rad0 else 300
        if not rad0:
            warnings.append("missing_offset_defaulted_to_300_for_z_offset")

    elif template == "Z_OFFSET_ROUND":
        if d0:
            dims.update({"diameter": d0.d, "diameter2": d0.d})
        if l0:
            dims["length"] = l0.l
        dims["offset"] = rad0.r if rad0 else 300
        if not rad0:
            warnings.append("missing_offset_defaulted_to_300_for_z_offset")

    elif template == "FACE_RECT":
        if r0:
            dims.update({"face_width": r0.w, "face_height": r0.h})
            offset = 30 if "slot" in cls.standard_item.lower() else 50
            dims.update({"neck_width": max(r0.w - offset, 0), "neck_height": max(r0.h - offset, 0)})
            warnings.append(f"neck_size_defaulted_face_minus_{offset}")

    elif template == "BOX_RECT_LENGTH":
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        dims["length"] = l0.l if l0 else 200
        if not l0:
            warnings.append("missing_length_defaulted_to_200_for_box")

    elif template == "VAN":
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        if d0:
            dims["diameter"] = d0.d
        if l0:
            dims["length"] = l0.l
        else:
            dims["length"] = 200
            warnings.append("missing_length_defaulted_to_200_for_valve")

    elif template == "STRIP_WIDTH":
        re.search(r"(?:kho|kh\?|ban rong|width)\s*[:=]?\s*(\d{1,4})", normalize_text(cls.reason))
        if r0:
            dims["width"] = r0.w

    elif template == "NO_DIM":
        pass

    else:
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        if d0:
            dims["diameter"] = d0.d
        if l0:
            dims["length"] = l0.l
        if rad0:
            dims["radius"] = rad0.r

    return dims, warnings


def infer_material(tokens: DimensionTokens, dimensions: Dict[str, Any], cls: Classification) -> Dict[str, Any]:
    """Suy luận vật liệu mức tối thiểu. Có thể thay bằng rule engine chi tiết hơn sau."""
    material: Dict[str, Any] = {
        "zinc": tokens.zinc,
        "thickness_mm": tokens.thickness_mm,
        "fire_rating": tokens.fire_rating,
        "source": "extracted" if (tokens.zinc or tokens.thickness_mm or tokens.fire_rating) else None,
    }

    if material["thickness_mm"] is None and cls.item_code not in {"UNKNOWN", "GRILLE", "DUCT_FLEX"}:
        vals = [value for value in dimensions.values() if isinstance(value, (int, float))]
        max_edge = max(vals) if vals else 0
        if max_edge:
            if max_edge < 400:
                thickness = 0.58
            elif max_edge < 1500:
                thickness = 0.75
            elif max_edge < 2000:
                thickness = 0.95
            else:
                thickness = 1.15
            material["thickness_mm"] = thickness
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
    missing = [field for field in required if dimensions.get(field) in [None, "", 0, 0.0]]

    if cls.item_code == "UNKNOWN":
        out_warnings.append("unknown_item")

    for field in missing:
        out_warnings.append(f"missing_required_field:{field}")

    confidence = cls.confidence
    confidence -= 0.08 * len(missing)
    confidence -= 0.03 * sum(1 for warning in out_warnings if "defaulted" in warning or "calculated" in warning)
    confidence = max(0.05, min(0.99, confidence))

    valid = len(missing) == 0 and cls.item_code != "UNKNOWN"
    needs_review = (not valid) or confidence < 0.75 or any("unknown" in warning for warning in out_warnings)
    return valid, needs_review, out_warnings, round(confidence, 3)
