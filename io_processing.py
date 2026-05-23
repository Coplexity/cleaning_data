from __future__ import annotations

import json
import os
import re
from dataclasses import asdict
from typing import Any, Dict, List, Optional

try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None

from api import parse_boq_text
from models import ParseResult
from normalize import normalize_text


def _normalized_col(col: Any) -> str:
    s = normalize_text(col)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return s


def find_column(columns: List[str], candidates: List[str]) -> Optional[str]:
    norm_map = {col: _normalized_col(col) for col in columns}
    norm_candidates = [_normalized_col(c) for c in candidates]
    for col, ncol in norm_map.items():
        for cand in norm_candidates:
            if cand and cand in ncol:
                return col
    return None


def read_table(path: str, sheet: Optional[str] = None):
    if pd is None:
        raise RuntimeError("Cần cài pandas để đọc CSV/Excel: pip install pandas openpyxl")
    ext = os.path.splitext(path.lower())[1]
    if ext in {".xlsx", ".xlsm", ".xls"}:
        return pd.read_excel(path, sheet_name=sheet or 0)
    if ext == ".csv":
        last_err = None
        for enc in ["utf-8-sig", "utf-8", "cp1258", "latin1"]:
            try:
                return pd.read_csv(path, encoding=enc)
            except Exception as e:
                last_err = e
        raise last_err
    raise ValueError(f"Không hỗ trợ file: {path}")


def build_raw_text(row: Any, desc_col: str, spec_cols: List[str]) -> str:
    parts = []
    for col in [desc_col] + spec_cols:
        if col and col in row.index:
            val = row.get(col)
            if val is not None and str(val).strip() and str(val).strip().lower() != "nan":
                parts.append(str(val).strip())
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
        # fallback: cột object đầu tiên có nhiều dữ liệu text
        object_cols = [c for c in columns if str(df[c].dtype) == "object"]
        desc_col = object_cols[0] if object_cols else columns[0]

    spec_cols = [c for c in columns if re.search(r"quy|spec|cach", _normalized_col(c)) and c != desc_col]
    unit_col = find_column(columns, ["Đơn vị", "don vi", "unit"])
    qty_col = find_column(columns, ["Số lượng", "so luong", "quantity", "qty"])

    # Fallback cho file CSV lỗi header: thường 2 cột cuối là đơn vị/số lượng.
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


def result_to_flat_row(result: ParseResult) -> Dict[str, Any]:
    row = {
        "raw_text": result.raw_text,
        "standard_item": result.standard_item,
        "item_code": result.item_code,
        "template": result.template,
        "confidence": result.confidence,
        "valid": result.valid,
        "needs_review": result.needs_review,
        "unit": result.unit,
        "quantity": result.quantity,
        "material_code": result.material.get("code"),
        "warnings": "; ".join(result.warnings),
    }
    for k, v in result.dimensions.items():
        row[k] = v
    return row


def process_file(input_path: str, sheet: Optional[str] = None, output_json: Optional[str] = None, output_csv: Optional[str] = None) -> List[ParseResult]:
    df = read_table(input_path, sheet=sheet)
    results = process_dataframe(df)

    if output_json:
        with open(output_json, "w", encoding="utf-8") as f:
            json.dump([asdict(r) for r in results], f, ensure_ascii=False, indent=2)

    if output_csv:
        if pd is None:
            raise RuntimeError("Cần pandas để xuất CSV")
        flat = [result_to_flat_row(r) for r in results]
        pd.DataFrame(flat).to_csv(output_csv, index=False, encoding="utf-8-sig")

    return results
