"""Core, product-agnostic pipeline utilities for BoQ parsing."""

from .exporter import json_to_excel, parsed_dict_to_flat_row, result_to_flat_row, results_to_excel, write_flat_rows_to_excel
from .pipeline import process_file
from .row_processor import build_raw_text, process_dataframe
from .table_reader import find_column, read_table

__all__ = [
    "build_raw_text",
    "find_column",
    "json_to_excel",
    "parsed_dict_to_flat_row",
    "process_dataframe",
    "process_file",
    "read_table",
    "result_to_flat_row",
    "results_to_excel",
    "write_flat_rows_to_excel",
]