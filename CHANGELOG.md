# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-05-23

### Added
- Initial public release
- `generate_audit.py` — config-driven 8-page A4 PDF generator
- `data/example-cafe-input.json` — anonymized example input demonstrating the full JSON schema
- JSON schema validation with clear error messages pointing at the failing path
- Turkish character support via DejaVu Sans (bundled with matplotlib)
- Per-customer brand color override (`brand` object in JSON input)
- README in English and Turkish
- MIT license
- GitHub Actions CI: JSON schema validation + sample PDF generation smoke test

### Notes
- Page structure is fixed (8 pages, defined section order). Template variants are NOT yet supported.
- Section headers (column labels, "Bulgular", "Rakip Karşılaştırması" etc.) are Turkish-only in this version. English fork welcome.
