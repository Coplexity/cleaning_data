from __future__ import annotations

import re
from dataclasses import asdict
from typing import Any, Optional

from .dimensions import parse_dimensions
from .models import ParseResult
from .normalization import normalize_text, safe_float
from .rules.registry import detect_rule_pack


def parse_boq_text(raw_text: Any, unit: Optional[str] = None, quantity: Optional[Any] = None) -> ParseResult:
    """Parse one BoQ line through the product-rule pipeline.

    Current default rule pack is duct rules. Later, this function can dispatch
    to a different rule pack/plugin after detecting the product family.
    """
    raw = "" if raw_text is None else str(raw_text).strip()
    norm = normalize_text(raw)
    tokens = parse_dimensions(norm)
    rule_pack = detect_rule_pack(norm, tokens)
    cls = rule_pack.classify_item(norm, tokens)
    dims, warnings = rule_pack.apply_template(cls, tokens, unit)

    if cls.template == "STRIP_WIDTH" and not dims.get("width"):
        strip_match = re.search(r"(?:kho|kh\?|ban rong|width)\s*[:=]?\s*(\d{1,4})", norm)
        if strip_match:
            dims["width"] = int(strip_match.group(1))
        if unit and normalize_text(unit) in {"m", "met", "meter"} and not dims.get("length"):
            dims["length"] = 1000
            warnings.append("missing_length_defaulted_to_1000_for_strip_meter")

    material = rule_pack.infer_material(tokens, dims, cls)
    valid, needs_review, warnings, confidence = rule_pack.validate_result(cls, dims, warnings)

    return ParseResult(
        raw_text=raw,
        normalized_text=norm,
        standard_item=cls.standard_item,
        item_code=cls.item_code,
        template=cls.template,
        dimensions=dims,
        unit=unit,
        quantity=safe_float(quantity),
        material=material,
        tokens=asdict(tokens),
        confidence=confidence,
        valid=valid,
        needs_review=needs_review,
        warnings=warnings,
        classifier_reason=cls.reason,
        rule_version=rule_pack.version,
    )