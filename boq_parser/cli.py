from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict

from .core import json_to_excel, process_file
from .engine import parse_boq_text


def main() -> None:
    parser = argparse.ArgumentParser(description="BoQ parser v2: text/CSV/Excel -> validated JSON")
    parser.add_argument("input", nargs="?", help="Đường dẫn file CSV/XLSX. Nếu bỏ trống sẽ chạy demo.")
    parser.add_argument("--sheet", default=None, help="Tên sheet Excel, ví dụ BGTD")
    parser.add_argument("--json", default=None, help="File JSON output")
    parser.add_argument("--csv", default=None, help="File CSV output dạng phẳng")
    parser.add_argument("--excel", default=None, help="File Excel output dạng .xlsx")
    parser.add_argument("--demo", action="store_true", help="Chạy demo vài dòng text")
    args = parser.parse_args()

    if args.demo or not args.input:
        samples = [
            "Ống gió thẳng 1000x300/L1100 Z8-0,58mm",
            "Côn vuông-vuông KT: 2000x400/1500x300/L1000",
            "Côn vuông-tròn 1000x500/D800/L1000",
            "Cút 90 độ ống vuông 1000x300/R500",
            "D800/D600/L500 côn ống tròn",
            "Chân rẽ 300x200",
        ]
        for sample in samples:
            print(json.dumps(asdict(parse_boq_text(sample, unit="cái", quantity=1)), ensure_ascii=False, indent=2))
            print("-" * 80)
        return

    input_ext = os.path.splitext(args.input.lower())[1]
    if input_ext == ".json":
        output_excel = args.excel or os.path.splitext(args.input)[0] + ".xlsx"
        total = json_to_excel(args.input, output_excel)
        print(f"Done. Total={total}")
        print(f"Excel: {output_excel}")
        return

    if not args.json and not args.csv and not args.excel:
        base, _ = os.path.splitext(args.input)
        args.json = base + ".parsed.json"

    results = process_file(args.input, sheet=args.sheet, output_json=args.json, output_csv=args.csv, output_excel=args.excel)
    total = len(results)
    ok = sum(1 for result in results if result.valid and not result.needs_review)
    review = sum(1 for result in results if result.needs_review)
    print(f"Done. Total={total}, auto_ok={ok}, needs_review={review}")
    if args.json:
        print(f"JSON: {args.json}")
    if args.csv:
        print(f"CSV: {args.csv}")
    if args.excel:
        print(f"Excel: {args.excel}")
