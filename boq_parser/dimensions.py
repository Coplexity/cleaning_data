from __future__ import annotations

import re

from .models import Angle, Diameter, DimensionTokens, Length, Radius, Rectangle
from .normalization import safe_float


RECT_RE = re.compile(
    r"(?<![\d.])(?:w\s*)?(\d{2,5})\s*x\s*(?:h\s*)?(\d{2,5})(?![\d.])",
    re.IGNORECASE,
)
DIAMETER_RE = re.compile(
    r"(?<![a-z0-9])(?:d|phi)\s*[:=]?\s*(\d{2,5})(?!\d)|(?<!\d)(\d{2,5})\s*(?:d|phi)(?![a-z0-9])",
    re.IGNORECASE,
)
LENGTH_RE = re.compile(
    r"(?<![a-z0-9])l\s*[:=]?\s*(\d{2,6})(?!\d)",
    re.IGNORECASE,
)
RADIUS_RE = re.compile(
    r"(?<![a-z0-9])r\s*[:=]?\s*(\d{2,5})(?!\d)",
    re.IGNORECASE,
)
ANGLE_RE = re.compile(
    r"(?<!\d)(15|30|45|60|90|120|135)\s*(?:do|o|°)?(?!\d)",
    re.IGNORECASE,
)
THICKNESS_RE = re.compile(
    r"(?:day|ton day|inox|sus|z\s*-?\s*\d{1,3})[^\d]*(\d(?:\.\d{1,2})?)\s*mm",
    re.IGNORECASE,
)
ZINC_RE = re.compile(r"\bz\s*-?\s*(0?8|0?12|0?18|275)\b", re.IGNORECASE)
FIRE_RE = re.compile(r"\bei\s*([0-9]{2,3})\b", re.IGNORECASE)


def parse_dimensions(normalized_text: str) -> DimensionTokens:
    """Bóc token kích thước chung, chưa gán vào field nghiệp vụ."""
    tokens = DimensionTokens()

    seen_rects = set()
    for match in RECT_RE.finditer(normalized_text):
        width, height = int(match.group(1)), int(match.group(2))
        key = (match.start(), width, height)
        if key not in seen_rects:
            tokens.rectangles.append(Rectangle(w=width, h=height, raw=match.group(0)))
            seen_rects.add(key)

    seen_diameters = set()
    for match in DIAMETER_RE.finditer(normalized_text):
        value = match.group(1) or match.group(2)
        if not value:
            continue
        diameter = int(value)
        key = (match.start(), diameter)
        window = normalized_text[max(0, match.start() - 25): match.end() + 25]
        if re.search(r"tang cung|tiren|ty ren", window):
            continue
        if key not in seen_diameters:
            tokens.diameters.append(Diameter(d=diameter, raw=match.group(0)))
            seen_diameters.add(key)

    seen_lengths = set()
    for match in LENGTH_RE.finditer(normalized_text):
        length = int(match.group(1))
        key = (match.start(), length)
        if key not in seen_lengths:
            tokens.lengths.append(Length(l=length, raw=match.group(0)))
            seen_lengths.add(key)

    for match in re.finditer(r"(?<!\d)(\d{2,5})x(\d{2,5})x(\d{2,6})(?!\d)", normalized_text):
        width, height, length = map(int, match.groups())
        if not any(rect.w == width and rect.h == height for rect in tokens.rectangles):
            tokens.rectangles.insert(0, Rectangle(w=width, h=height, raw=f"{width}x{height}"))
        if not any(existing.l == length for existing in tokens.lengths):
            tokens.lengths.append(Length(l=length, raw=match.group(0)))

    seen_radii = set()
    for match in RADIUS_RE.finditer(normalized_text):
        radius = int(match.group(1))
        key = (match.start(), radius)
        if key not in seen_radii:
            tokens.radii.append(Radius(r=radius, raw=match.group(0)))
            seen_radii.add(key)

    if not tokens.radii:
        offset_match = re.search(r"(?<![a-z0-9])e\s*[:=]?\s*(\d{2,5})(?!\d)", normalized_text, re.IGNORECASE)
        if offset_match:
            tokens.radii.append(Radius(r=int(offset_match.group(1)), raw=offset_match.group(0)))

    for match in ANGLE_RE.finditer(normalized_text):
        angle = int(match.group(1))
        window = normalized_text[max(0, match.start() - 25): match.end() + 25]
        if re.search(r"cut|co|elbow|chech|chuyen huong|angle|vat dau", window) or re.search(r"(do|°)", match.group(0)):
            if not any(existing.angle == angle for existing in tokens.angles):
                tokens.angles.append(Angle(angle=angle, raw=match.group(0)))

    thickness_match = THICKNESS_RE.search(normalized_text)
    if thickness_match:
        tokens.thickness_mm = safe_float(thickness_match.group(1))

    zinc_match = ZINC_RE.search(normalized_text)
    if zinc_match:
        value = zinc_match.group(1).lstrip("0")
        tokens.zinc = f"Z{value}"

    fire_match = FIRE_RE.search(normalized_text)
    if fire_match:
        tokens.fire_rating = f"EI{fire_match.group(1)}"

    return tokens
