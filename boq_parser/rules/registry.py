from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Tuple

from ..models import Classification, DimensionTokens
from . import duct


Classifier = Callable[[str, DimensionTokens], Classification]
TemplateMapper = Callable[[Classification, DimensionTokens, Any], Tuple[Dict[str, Any], List[str]]]
MaterialInferer = Callable[[DimensionTokens, Dict[str, Any], Classification], Dict[str, Any]]
Validator = Callable[[Classification, Dict[str, Any], List[str]], Tuple[bool, bool, List[str], float]]


@dataclass(frozen=True)
class RulePack:
    """A product-specific business-rule pack.

    Core code should depend on this interface, not on individual product files.
    To support a new product family, create a new module in boq_parser.rules and
    register another RulePack here.
    """

    name: str
    version: str
    classify_item: Classifier
    apply_template: TemplateMapper
    infer_material: MaterialInferer
    validate_result: Validator


DUCT_RULE_PACK = RulePack(
    name="duct",
    version="duct-rules-v1.1.0",
    classify_item=duct.classify_item,
    apply_template=duct.apply_template,
    infer_material=duct.infer_material,
    validate_result=duct.validate_result,
)

RULE_PACKS = [DUCT_RULE_PACK]


def detect_rule_pack(normalized_text: str, tokens: DimensionTokens) -> RulePack:
    """Choose a rule pack for one normalized BoQ line.

    Today we only register duct rules, so this returns DUCT_RULE_PACK. Later this
    is the only place that needs product-family detection such as elevator cable,
    pipe, electrical equipment, etc.
    """
    return DUCT_RULE_PACK