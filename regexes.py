import re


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
