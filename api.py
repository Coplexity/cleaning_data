from __future__ import annotations

from dataclasses import asdict
from typing import Any, Optional

from classify import classify_item
from dimensions import parse_dimensions
from materials import infer_material, validate_result
from models import ParseResult
from normalize import normalize_text, safe_float
from templates import apply_template


def parse_boq_text(raw_text: Any, unit: Optional[str] = None, quantity: Optional[Any] = None) -> ParseResult:
    raw = "" if raw_text is None else str(raw_text).strip()
    norm = normalize_text(raw)
    tokens = parse_dimensions(norm)
    cls = classify_item(norm, tokens)
    dims, warnings = apply_template(cls, tokens, unit=unit)
    material = infer_material(tokens, dims, cls)
    valid, needs_review, warnings, confidence = validate_result(cls, dims, warnings)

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
    )
