from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Rectangle:
    w: int
    h: int
    raw: str = ""


@dataclass
class Diameter:
    d: int
    raw: str = ""


@dataclass
class Length:
    l: int
    raw: str = ""


@dataclass
class Radius:
    r: int
    raw: str = ""


@dataclass
class Angle:
    angle: int
    raw: str = ""


@dataclass
class DimensionTokens:
    rectangles: List[Rectangle] = field(default_factory=list)
    diameters: List[Diameter] = field(default_factory=list)
    lengths: List[Length] = field(default_factory=list)
    radii: List[Radius] = field(default_factory=list)
    angles: List[Angle] = field(default_factory=list)
    thickness_mm: Optional[float] = None
    zinc: Optional[str] = None
    fire_rating: Optional[str] = None


@dataclass
class Classification:
    standard_item: str
    item_code: str
    template: str
    confidence: float
    reason: str = ""
    candidates: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ParseResult:
    raw_text: str
    normalized_text: str
    standard_item: str
    item_code: str
    template: str
    dimensions: Dict[str, Any]
    unit: Optional[str]
    quantity: Optional[float]
    material: Dict[str, Any]
    tokens: Dict[str, Any]
    confidence: float
    valid: bool
    needs_review: bool
    warnings: List[str]
    classifier_reason: str
    parser_version: str = "boq-parser-v2.0.0"
    rule_version: str = "duct-rules-v1.0.0"


@dataclass
class ItemRule:
    code: str
    standard_item: str
    template: str
    aliases: List[str]
    excludes: List[str] = field(default_factory=list)
    base_score: float = 0.55
