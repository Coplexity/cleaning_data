from __future__ import annotations

import json
from dataclasses import asdict
from typing import List, Optional

from ..models import ParseResult
from .exporter import result_to_flat_row, results_to_excel
from .row_processor import process_dataframe
from .table_reader import read_table

try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None


def process_file(
    input_path: str,
    sheet: Optional[str] = None,
    output_json: Optional[str] = None,
    output_csv: Optional[str] = None,
    output_excel: Optional[str] = None,
) -> List[ParseResult]:
    df = read_table(input_path, sheet=sheet)
    results = process_dataframe(df)

    if output_json:
        with open(output_json, "w", encoding="utf-8") as file:
            json.dump([asdict(result) for result in results], file, ensure_ascii=False, indent=2)

    if output_csv:
        if pd is None:
            raise RuntimeError("Cần pandas để xuất CSV")
        flat = [result_to_flat_row(result) for result in results]
        pd.DataFrame(flat).to_csv(output_csv, index=False, encoding="utf-8-sig")

    if output_excel:
        results_to_excel(results, output_excel)

    return results