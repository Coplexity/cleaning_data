from __future__ import annotations

import csv
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

from ..normalization import normalize_text

try:
    import pandas as pd
except Exception:  # pragma: no cover
    pd = None


def _normalized_col(col: Any) -> str:
    value = normalize_text(col)
    value = re.sub(r"[^a-z0-9]+", " ", value).strip()
    return value


def find_column(columns: List[str], candidates: List[str]) -> Optional[str]:
    norm_map = {col: _normalized_col(col) for col in columns}
    norm_candidates = [_normalized_col(candidate) for candidate in candidates]
    for col, normalized_col in norm_map.items():
        for candidate in norm_candidates:
            if candidate and candidate in normalized_col:
                return col
    return None


def _read_malformed_boq_csv(path: str):
    """Đọc CSV BoQ xuất lỗi quote/encoding nhưng vẫn giữ dữ liệu dòng/cột."""
    if pd is None:
        raise RuntimeError("Cần pandas để đọc CSV lỗi format")

    raw_lines = open(path, "rb").read().splitlines()
    decoded_lines = None
    for encoding in ["utf-8-sig", "utf-8", "latin1", "cp1258"]:
        try:
            decoded_lines = [line.decode(encoding) for line in raw_lines]
            break
        except Exception:
            continue
    if decoded_lines is None:
        decoded_lines = [line.decode("latin1", errors="replace") for line in raw_lines]

    out_rows = []
    fixed_cols = [
        "STT",
        "Mô tả công việc/đầu mục BoQ khách gửi",
        "Quy cách1",
        "Quy cách2",
        "Quy cách3",
        "Đơn vị",
        "Số lượng",
    ]
    for line in decoded_lines[1:]:
        source = line.strip("\r\n")
        if not source.strip(', "'):
            continue
        if source.startswith('",'):
            source = source[1:]
        source = source.replace('""', '"')
        if source.endswith(' "'):
            source = source[:-2]
        try:
            record = next(csv.reader([source]))
        except Exception:
            record = source.split(',')
        record = [item.strip() for item in record]
        if len(record) < 7:
            record += [""] * (7 - len(record))
        elif len(record) > 7:
            stt = record[0]
            tail = record[-5:]
            desc = ",".join(record[1:-5])
            record = [stt, desc] + tail
        record = record[:7]
        if not any(str(item).strip() for item in record[1:5]):
            continue
        out_rows.append(dict(zip(fixed_cols, record)))
    return pd.DataFrame(out_rows, columns=fixed_cols)


def _csv_looks_malformed(df) -> bool:
    if df is None or df.empty or len(df.columns) < 2:
        return False
    first_col = df.columns[0]
    first_vals = df[first_col].dropna().astype(str).head(20).tolist()
    return sum(',' in value and ('x' in value.lower() or '/l' in value.lower() or 'z8' in value.lower()) for value in first_vals) >= 3


def _col_letters_to_index(cell_ref: str) -> int:
    """A1 -> 0, B1 -> 1, AA1 -> 26."""
    letters = re.sub(r"[^A-Za-z]", "", str(cell_ref))
    idx = 0
    for char in letters.upper():
        idx = idx * 26 + (ord(char) - ord("A") + 1)
    return idx - 1 if idx else 0


def _xml_texts(elem) -> str:
    """Collect all text nodes from an OOXML rich-text element."""
    parts = []
    for text_elem in elem.findall(".//{*}t"):
        if text_elem.text:
            parts.append(text_elem.text)
    return "".join(parts)


def _read_shared_strings(zf: zipfile.ZipFile) -> List[str]:
    try:
        root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    return [_xml_texts(si) for si in root.findall(".//{*}si")]


def _sheet_path_from_workbook(zf: zipfile.ZipFile, sheet_name: Optional[str] = None) -> str:
    """Return xl/worksheets/sheetN.xml, including for strict OOXML workbooks."""
    workbook_root = ET.fromstring(zf.read("xl/workbook.xml"))
    rel_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
    rels: Dict[str, str] = {}
    for rel in rel_root.findall(".//{*}Relationship"):
        rel_id = rel.attrib.get("Id")
        target = rel.attrib.get("Target")
        if rel_id and target:
            rels[rel_id] = target

    candidates = []
    for sheet in workbook_root.findall(".//{*}sheet"):
        name = sheet.attrib.get("name", "")
        rel_id = None
        for key, value in sheet.attrib.items():
            if key.endswith("}id") or key == "r:id":
                rel_id = value
                break
        target = rels.get(rel_id or "")
        if target:
            candidates.append((name, target))

    if not candidates:
        return "xl/worksheets/sheet1.xml"

    selected = candidates[0]
    if sheet_name:
        for candidate in candidates:
            if candidate[0].strip().lower() == str(sheet_name).strip().lower():
                selected = candidate
                break

    target = selected[1]
    if target.startswith("/"):
        path = target.lstrip("/")
    elif target.startswith("xl/"):
        path = target
    else:
        path = "xl/" + target.lstrip("/")
    return path.replace("//", "/")


def _convert_cell_value(raw: Any) -> Any:
    if raw is None:
        return ""
    value = str(raw).strip()
    if value == "":
        return ""
    if re.fullmatch(r"-?\d+", value):
        try:
            return int(value)
        except Exception:
            return value
    if re.fullmatch(r"-?\d+\.\d+", value):
        try:
            return float(value)
        except Exception:
            return value
    return value


def _read_strict_xlsx(path: str, sheet: Optional[str] = None):
    """Minimal XLSX reader for files saved with strict OOXML namespaces."""
    if pd is None:
        raise RuntimeError("Cần pandas để tạo DataFrame từ XLSX fallback")

    with zipfile.ZipFile(path) as zf:
        shared = _read_shared_strings(zf)
        sheet_path = _sheet_path_from_workbook(zf, sheet)
        root = ET.fromstring(zf.read(sheet_path))

        matrix: List[List[Any]] = []
        for row in root.findall(".//{*}sheetData/{*}row"):
            values: Dict[int, Any] = {}
            for cell in row.findall("{*}c"):
                ref = cell.attrib.get("r", "A1")
                col_idx = _col_letters_to_index(ref)
                cell_type = cell.attrib.get("t")
                value = ""
                if cell_type == "s":
                    cell_value = cell.find("{*}v")
                    if cell_value is not None and cell_value.text is not None:
                        try:
                            value = shared[int(cell_value.text)]
                        except Exception:
                            value = cell_value.text
                elif cell_type == "inlineStr":
                    value = _xml_texts(cell)
                else:
                    cell_value = cell.find("{*}v")
                    if cell_value is not None and cell_value.text is not None:
                        value = _convert_cell_value(cell_value.text)
                values[col_idx] = value
            if values:
                max_col = max(values.keys())
                matrix.append([values.get(index, "") for index in range(max_col + 1)])

    matrix = [row for row in matrix if any(str(item).strip() for item in row)]
    if not matrix:
        return pd.DataFrame()

    header = [str(item).strip() if str(item).strip() else f"Column_{index + 1}" for index, item in enumerate(matrix[0])]
    width = len(header)
    rows = []
    for row in matrix[1:]:
        if len(row) < width:
            row = row + [""] * (width - len(row))
        rows.append(row[:width])
    return pd.DataFrame(rows, columns=header)


def read_table(path: str, sheet: Optional[str] = None):
    if pd is None:
        raise RuntimeError("Cần cài pandas để đọc CSV/Excel: pip install pandas openpyxl")
    ext = os.path.splitext(path.lower())[1]
    if ext in {".xlsx", ".xlsm", ".xls"}:
        try:
            df = pd.read_excel(path, sheet_name=sheet or 0)
            if df is None or getattr(df, "empty", False):
                return _read_strict_xlsx(path, sheet)
            return df
        except Exception:
            return _read_strict_xlsx(path, sheet)
    if ext == ".csv":
        for encoding in ["utf-8-sig", "utf-8", "latin1", "cp1258"]:
            try:
                df = pd.read_csv(path, encoding=encoding)
                if _csv_looks_malformed(df):
                    return _read_malformed_boq_csv(path)
                return df
            except Exception:
                continue
        return _read_malformed_boq_csv(path)
    raise ValueError(f"Không hỗ trợ file: {path}")