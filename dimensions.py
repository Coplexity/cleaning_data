from __future__ import annotations

import re

from models import Angle, Diameter, DimensionTokens, Length, Radius, Rectangle
from regexes import (
    ANGLE_RE,
    DIAMETER_RE,
    FIRE_RE,
    LENGTH_RE,
    RADIUS_RE,
    RECT_RE,
    THICKNESS_RE,
    ZINC_RE,
)
from normalize import safe_float


def parse_dimensions(normalized_text: str) -> DimensionTokens:
    """Bóc token kích thước chung, chưa gán vào field nghiệp vụ."""
    tokens = DimensionTokens()

    # Rectangles WxH
    seen_rects = set()
    for m in RECT_RE.finditer(normalized_text):
        w, h = int(m.group(1)), int(m.group(2))
        key = (m.start(), w, h)
        if key not in seen_rects:
            tokens.rectangles.append(Rectangle(w=w, h=h, raw=m.group(0)))
            seen_rects.add(key)

    # Diameters Dxxx. Loại bỏ D xuất hiện trong các từ không liên quan đã được regex hạn chế.
    seen_d = set()
    for m in DIAMETER_RE.finditer(normalized_text):
        val = m.group(1) or m.group(2)
        if not val:
            continue
        d = int(val)
        key = (m.start(), d)
        # Tránh bắt nhầm D trong D10/D12 tăng cứng nếu có từ tăng cứng gần đó.
        window = normalized_text[max(0, m.start() - 25): m.end() + 25]
        if re.search(r"tang cung|tiren|ty ren", window):
            continue
        if key not in seen_d:
            tokens.diameters.append(Diameter(d=d, raw=m.group(0)))
            seen_d.add(key)

    # Lengths Lxxx
    seen_l = set()
    for m in LENGTH_RE.finditer(normalized_text):
        l = int(m.group(1))
        key = (m.start(), l)
        if key not in seen_l:
            tokens.lengths.append(Length(l=l, raw=m.group(0)))
            seen_l.add(key)

    # Nếu có dạng 1000x300x1100 thì coi số thứ 3 là length.
    for m in re.finditer(r"(?<!\d)(\d{2,5})x(\d{2,5})x(\d{2,6})(?!\d)", normalized_text):
        w, h, l = map(int, m.groups())
        if not any(r.w == w and r.h == h for r in tokens.rectangles):
            tokens.rectangles.insert(0, Rectangle(w=w, h=h, raw=f"{w}x{h}"))
        if not any(x.l == l for x in tokens.lengths):
            tokens.lengths.append(Length(l=l, raw=m.group(0)))

    # Radii Rxxx
    seen_r = set()
    for m in RADIUS_RE.finditer(normalized_text):
        r = int(m.group(1))
        key = (m.start(), r)
        if key not in seen_r:
            tokens.radii.append(Radius(r=r, raw=m.group(0)))
            seen_r.add(key)

    # Angles: ưu tiên những số gần keyword cút/co/elbow/chếch/góc.
    for m in ANGLE_RE.finditer(normalized_text):
        angle = int(m.group(1))
        window = normalized_text[max(0, m.start() - 25): m.end() + 25]
        if re.search(r"cut|co|elbow|chech|chuyen huong|angle|vat dau", window) or re.search(r"(do|°)", m.group(0)):
            if not any(a.angle == angle for a in tokens.angles):
                tokens.angles.append(Angle(angle=angle, raw=m.group(0)))

    # Material tokens cơ bản
    m_t = THICKNESS_RE.search(normalized_text)
    if m_t:
        tokens.thickness_mm = safe_float(m_t.group(1))

    m_z = ZINC_RE.search(normalized_text)
    if m_z:
        val = m_z.group(1).lstrip("0")
        tokens.zinc = f"Z{val}"

    m_fire = FIRE_RE.search(normalized_text)
    if m_fire:
        tokens.fire_rating = f"EI{m_fire.group(1)}"

    return tokens
