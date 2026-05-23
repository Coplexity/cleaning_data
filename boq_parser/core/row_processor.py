from __future__ import annotations

import re
from typing import Any, List

from ..engine import parse_boq_text
from ..models import ParseResult
from .table_reader import _normalized_col, find_column


def build_raw_text(row: Any, desc_col: str, spec_cols: List[str]) -> str:
    parts = []
    for col in [desc_col] + spec_cols:
        if col and col in row.index:
            value = row.get(col)
            if value is not None and str(value).strip() and str(value).strip().lower() != "nan":
                parts.append(str(value).strip())
    return " ".join(parts)


def process_dataframe(df) -> List[ParseResult]:
    columns = list(df.columns)

    desc_col = find_column(columns, [
        "Mô tả công việc/đầu mục BoQ khách gửi",
        "Mô tả công việc/ đầu mục BoQ khách gửi",
        "mo ta cong viec dau muc boq khach gui",
        "boq",
        "description",
        "mo ta",
    ])
    if not desc_col:
        object_cols = [col for col in columns if str(df[col].dtype) == "object"]
        desc_col = object_cols[0] if object_cols else columns[0]

    spec_cols = [col for col in columns if re.search(r"quy|spec|cach", _normalized_col(col)) and col != desc_col]
    unit_col = find_column(columns, ["Đơn vị", "don vi", "unit"])
    qty_col = find_column(columns, ["Số lượng", "so luong", "quantity", "qty"])

    if unit_col is None and len(columns) >= 2:
        possible = columns[-2]
        if str(df[possible].dtype) == "object":
            unit_col = possible
    if qty_col is None and len(columns) >= 1:
        possible = columns[-1]
        if possible != unit_col:
            qty_col = possible

    results: List[ParseResult] = []
    for _, row in df.iterrows():
        raw_text = build_raw_text(row, desc_col, spec_cols)
        if not raw_text.strip():
            continue
        unit = str(row.get(unit_col)).strip() if unit_col and unit_col in row.index and str(row.get(unit_col)).strip().lower() != "nan" else None
        qty = row.get(qty_col) if qty_col and qty_col in row.index else None
        results.append(parse_boq_text(raw_text, unit=unit, quantity=qty))
    return results