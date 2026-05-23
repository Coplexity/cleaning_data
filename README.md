# BoQ Parser v2

Pipeline parser cho BoQ ong gio:
Raw text -> normalize -> parse dimensions -> classify item -> map template -> validate -> JSON/CSV.

## Run
- Demo:
  python boq_parser_v2.py --demo
- Parse file:
  python boq_parser_v2.py input.xlsx --sheet BGTD --json output.json
  python boq_parser_v2.py input.csv --json output.json --csv output_flat.csv

## Modules
- boq_parser_v2.py: CLI entrypoint, demo, and file processing orchestration.
- api.py: public parse API (parse_boq_text) that chains the pipeline steps.
- io_processing.py: read CSV/Excel, build raw text, and export JSON/CSV.
- normalize.py: text normalization and safe numeric casting helpers.
- regexes.py: compiled regex patterns for dimension/material parsing.
- dimensions.py: extract dimension tokens from normalized text.
- taxonomy.py: item taxonomy rules and aliases.
- classify.py: item classification logic based on rules and tokens.
- templates.py: map tokens into dimension fields per template.
- materials.py: infer material + validate required fields.
- models.py: dataclasses for tokens, rules, and parse results.
