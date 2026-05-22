# audit-pdf-generator

> Config-driven 8-page website audit PDF generator. Built for digital agencies pitching site redesigns to small businesses.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Turkish version**: [README.tr.md](README.tr.md)

## What it does

Generates an 8-page A4 PDF audit report from a single JSON config. Used by digital agencies to deliver pre-sales site audits as lead magnets — show the prospect what's broken on their current site, then pitch a redesign.

Each page has a fixed structure:

1. **Cover** — agency brand, customer name, sector, report date
2. **Critical findings** — three pain points + one opportunity headline
3. **Site analysis table** — 9 standards (title tag, meta, h1, contact form, WhatsApp button, schema markup, etc.) with current status (`missing` / `warning` / `ok`)
4. **Google Business Profile** — summary + recommended actions
5. **Competitor comparison** — 4-column table (your brand vs 2-3 competitors across N dimensions)
6. **Action plan** — exactly 5 numbered items with duration estimates
7. **Recommendation** — package pitch + exchange terms + process timeline
8. **Contact** — next step CTA, agency contact info

The PDF uses DejaVu Sans for full Turkish character support and brand colors customizable per customer.

## Why it exists

Most agencies generate audit PDFs in Canva or Google Docs — manual, slow, off-brand. This tool reduces audit prep from ~3 hours to ~10 minutes:

1. Run a JSON config through `generate_audit.py`
2. Get a press-ready 8-page PDF
3. Hand to the prospect

The repository started as a one-off script for a single Turkish catering customer, then was refactored into a config-driven generator so the same structure could serve any vertical (cafe, restaurant, retail, B2B services).

## Requirements

- Python ≥ 3.11
- `matplotlib` ≥ 3.7

## Install

```bash
git clone https://github.com/berkaysipahi5-sketch/audit-pdf-generator.git
cd audit-pdf-generator
pip install matplotlib
```

## Usage

```bash
python generate_audit.py \
  --input data/example-cafe-input.json \
  --output example-cafe-audit.pdf
```

PowerShell:

```powershell
python generate_audit.py `
  --input data/example-cafe-input.json `
  --output example-cafe-audit.pdf
```

## Customize per customer

1. Copy `data/example-cafe-input.json` to a new file (e.g. `data/acme-cafe.json`).
2. Edit every customer-specific value:
   - `customer.legal_name`, `customer.sector`, `customer.domain`, `customer.report_date`
   - `findings.critical` (exactly 3 items)
   - `site_analysis` (9 rows, `current_status` ∈ `missing` / `warning` / `ok`)
   - `competitors` (4 column headers, N dimension rows)
   - `action_plan` (exactly 5 items)
   - `recommendation`, `contact` (your agency info)
3. (Optional) Override brand colors with a `brand` object.
4. Run `generate_audit.py` with the new path.

## JSON schema (required keys)

```
customer:           {slug, legal_name, sector, domain, report_date}
findings:           {critical[3], opportunity}
site_analysis[]:    {standard, current_status, current_text}
site_analysis_footer
gbp:                {summary, actions[]}
competitors:        {headers[4], rows[].dimension, rows[].values[3], critical_note}
action_plan[5]:     {number, title, duration, details}
recommendation:     {headline, pitch, package_name, package_items[], exchange_label,
                     exchange_text, process}
contact:            {heading, intro, name, title, whatsapp, email, web, cta}

brand (optional):   {primary, dark, footer_text}
```

If required keys are missing, the script exits with a clear validation error pointing at the JSON path.

## Output

Press-ready A4 PDF using:

- DejaVu Sans (bundled with matplotlib, full Latin Extended + Turkish character coverage)
- Configurable brand color pair (default `#2563EB` primary, `#0D1B2A` dark)
- 20mm margins, professional spacing
- Status badges (`✓ Var` / `⚠ Eksik` / `✗ Yok`) auto-styled from `current_status`

## What's NOT included

- Web scraping or auto-detection of site issues — you fill the JSON manually (or via a separate tool)
- Multi-language PDF templates — currently Turkish copy is hardcoded in section headers (column labels, "Bulgular", "Rakip Karşılaştırması" etc.). English fork welcome.
- Database / CMS — input is plain JSON only

## License

MIT — see [LICENSE](LICENSE).

## Acknowledgements

Originally extracted from a Turkish digital agency's internal lead-magnet pipeline. Released as open source to help solo founders and small agencies ship audit decks faster.
