from __future__ import annotations

import re
import unicodedata
from typing import Any, Optional


VIETNAMESE_TRANSLATE = str.maketrans({
    "đ": "d",
    "Đ": "D",
    "ø": "d",
    "Ø": "d",
    "φ": "d",
    "Φ": "d",
    "×": "x",
    "*": "x",
    "–": "-",
    "—": "-",
    "“": '"',
    "”": '"',
    "‘": "'",
    "’": "'",
})


def strip_accents(text: str) -> str:
    """Bỏ dấu tiếng Việt nhưng giữ ký tự cơ bản."""
    text = text.translate(VIETNAMESE_TRANSLATE)
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def normalize_text(text: Any) -> str:
    """Chuẩn hóa text về dạng dễ regex/match."""
    if text is None:
        return ""
    s = str(text)
    s = unicodedata.normalize("NFKC", s)
    s = s.translate(VIETNAMESE_TRANSLATE)
    s = strip_accents(s)
    s = s.lower()

    s = s.replace("\\", "/")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s*x\s*", "x", s)

    replacements = [
        (r"\bphi\b", "d"),
        (r"\bduong kinh\b", "d"),
        (r"\bduong kinh\s*[:=]?", "d"),
        (r"\bchieu dai\b", "l"),
        (r"\bdai\b", "l"),
        (r"\blength\b", "l"),
        (r"\bban kinh\b", "r"),
        (r"\bradius\b", "r"),
        (r"\bgoc\b", "angle"),
        (r"\bdegree\b", "do"),
        (r"\bdeg\b", "do"),
    ]
    for pattern, repl in replacements:
        s = re.sub(pattern, repl, s)

    s = re.sub(r"\b(w|h|l|d|r)\s*[:=]\s*", r"\1", s)
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)

    return s.strip()


def safe_int(value: Any) -> Optional[int]:
    try:
        return int(float(str(value).strip()))
    except Exception:
        return None


def safe_float(value: Any) -> Optional[float]:
    try:
        if value is None or str(value).strip() == "":
            return None
        return float(str(value).strip().replace(",", "."))
    except Exception:
        return None
