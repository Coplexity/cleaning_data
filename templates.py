from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from models import Classification, Diameter, DimensionTokens, Length, Radius, Rectangle
from normalize import normalize_text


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
            # Một số input ghi ống tròn nhưng lại chỉ có 1000x... thì vẫn giữ nguyên để review.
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
            # Business rule giống code cũ: côn thiếu L thì tạm tính theo Wmax.
            vals = [x for x in [dims.get("width1"), dims.get("height1"), dims.get("width2"), dims.get("height2")] if x]
            if cls.item_code.startswith("REDUCER") and vals:
                wmax = max(vals)
                dims["length"] = wmax if wmax <= 300 else 500
                warnings.append(f"missing_length_defaulted_for_reducer:{dims['length']}")

    elif template == "RECT_DIAMETER_LENGTH":
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        if d0:
            dims["diameter"] = d0.d
        if l0:
            dims["length"] = l0.l
        else:
            vals = [x for x in [dims.get("width"), dims.get("height"), dims.get("diameter")] if x]
            if vals:
                wmax = max(vals)
                dims["length"] = wmax if wmax <= 300 else 500
                warnings.append(f"missing_length_defaulted_for_rect_round_reducer:{dims['length']}")

    elif template == "ROUND_ROUND_LENGTH":
        if d0:
            dims["diameter1"] = d0.d
        if d1:
            dims["diameter2"] = d1.d
        if l0:
            dims["length"] = l0.l
        elif d0 and d1 and cls.item_code == "REDUCER_ROUND_ROUND":
            # Gần logic cũ: L = sqrt(3)*(D1-D2)+100, làm tròn trăm.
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
            # Nếu chỉ có một kích thước, coi là cổ; mặt chính = cổ + 200 theo logic cũ.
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
        # Offset E/H/lệch. Tìm trong normalized_text không truyền vào đây nên dùng radii như fallback nếu có.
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

    else:
        # Generic: vẫn trả token đã bóc để người dùng review.
        if r0:
            dims.update({"width": r0.w, "height": r0.h})
        if d0:
            dims["diameter"] = d0.d
        if l0:
            dims["length"] = l0.l
        if rad0:
            dims["radius"] = rad0.r

    return dims, warnings
