from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any, Dict, List

from ..models import ParseResult

try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None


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
    for key, value in result.dimensions.items():
        row[key] = value
    return row


def parsed_dict_to_flat_row(result: Dict[str, Any]) -> Dict[str, Any]:
    row = {
        "raw_text": result.get("raw_text"),
        "normalized_text": result.get("normalized_text"),
        "standard_item": result.get("standard_item"),
        "item_code": result.get("item_code"),
        "template": result.get("template"),
        "confidence": result.get("confidence"),
        "valid": result.get("valid"),
        "needs_review": result.get("needs_review"),
        "unit": result.get("unit"),
        "quantity": result.get("quantity"),
        "classifier_reason": result.get("classifier_reason"),
        "parser_version": result.get("parser_version"),
        "rule_version": result.get("rule_version"),
    }

    material = result.get("material") or {}
    for key, value in material.items():
        row[f"material_{key}"] = value

    dimensions = result.get("dimensions") or {}
    for key, value in dimensions.items():
        row[key] = value

    warnings = result.get("warnings") or []
    row["warnings"] = "; ".join(str(warning) for warning in warnings) if isinstance(warnings, list) else str(warnings)
    return row


def write_flat_rows_to_excel(rows: List[Dict[str, Any]], output_excel: str) -> None:
    if pd is None:
        raise RuntimeError("Cần pandas/openpyxl để xuất Excel: pip install pandas openpyxl")

    df = pd.DataFrame(rows)
    with pd.ExcelWriter(output_excel, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="BoQ Parsed")
        worksheet = writer.sheets["BoQ Parsed"]
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions
        for column_cells in worksheet.columns:
            header = str(column_cells[0].value or "")
            max_length = max([len(header)] + [len(str(cell.value)) for cell in column_cells[1:] if cell.value is not None])
            worksheet.column_dimensions[column_cells[0].column_letter].width = min(max(max_length + 2, 10), 60)


def json_to_excel(input_json: str, output_excel: str) -> int:
    with open(input_json, "r", encoding="utf-8") as file:
        data = json.load(file)
    if isinstance(data, dict):
        data = data.get("results", [data])
    if not isinstance(data, list):
        raise ValueError("JSON đầu vào phải là list kết quả parse hoặc object có key 'results'")

    rows = [parsed_dict_to_flat_row(item) for item in data if isinstance(item, dict)]
    write_flat_rows_to_excel(rows, output_excel)
    return len(rows)


def results_to_excel(results: List[ParseResult], output_excel: str) -> None:
    rows = [parsed_dict_to_flat_row(asdict(result)) for result in results]
    write_flat_rows_to_excel(rows, output_excel)