#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
boq_parser_v2.py

Pipeline parser cho BoQ ống gió:
Raw text -> normalize -> parse dimensions -> classify item -> map template -> validate -> JSON/CSV.

Chạy thử:
	python boq_parser_v2.py input.xlsx --sheet BGTD --json output.json
	python boq_parser_v2.py input.csv --json output.json --csv output_flat.csv

Thiết kế:
- Parser/rule xử lý phần chắc: kích thước, diameter, length, radius, angle.
- Classifier nhận diện đầu mục bằng taxonomy + tín hiệu kích thước.
- Template mapper chuyển token kích thước thành field JSON chuẩn.
- Validator gắn valid / needs_review / warnings trước khi lưu database.
"""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import asdict

from api import parse_boq_text
from io_processing import process_file


def main():
	parser = argparse.ArgumentParser(description="BoQ parser v2: text/CSV/Excel -> validated JSON")
	parser.add_argument("input", nargs="?", help="Đường dẫn file CSV/XLSX. Nếu bỏ trống sẽ chạy demo.")
	parser.add_argument("--sheet", default=None, help="Tên sheet Excel, ví dụ BGTD")
	parser.add_argument("--json", default=None, help="File JSON output")
	parser.add_argument("--csv", default=None, help="File CSV output dạng phẳng")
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
		for s in samples:
			print(json.dumps(asdict(parse_boq_text(s, unit="cái", quantity=1)), ensure_ascii=False, indent=2))
			print("-" * 80)
		return

	if not args.json and not args.csv:
		base, _ = os.path.splitext(args.input)
		args.json = base + ".parsed.json"

	results = process_file(args.input, sheet=args.sheet, output_json=args.json, output_csv=args.csv)
	total = len(results)
	ok = sum(1 for r in results if r.valid and not r.needs_review)
	review = sum(1 for r in results if r.needs_review)
	print(f"Done. Total={total}, auto_ok={ok}, needs_review={review}")
	if args.json:
		print(f"JSON: {args.json}")
	if args.csv:
		print(f"CSV: {args.csv}")


if __name__ == "__main__":
	main()
