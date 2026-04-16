# Idanna Aps — PO Matcher

## Project Overview

A Flask web application for 3-way matching of Purchase Orders (PO), Invoices, and Goods Receipts (GR). Flags discrepancies (price, quantity, totals) and routes mismatches for approval via email.

## Architecture

```
app.py                  # Flask app factory + DB init
config.py               # Env-based config (SMTP, paths, tolerances)
models/
  purchase_order.py     # PurchaseOrder, POLineItem
  invoice.py            # Invoice, InvoiceLineItem
  goods_receipt.py      # GoodsReceipt, GRLineItem
  match_result.py       # MatchResult, Setting
routes/
  upload_routes.py      # File upload (PDF/Excel/CSV)
  match_routes.py       # Trigger match + view results
  history_routes.py     # Match history list
  approval_routes.py    # Approve/reject mismatched POs
services/
  parser_service.py     # Dispatcher: chooses PDF or Excel parser
  pdf_parser.py         # pdfplumber-based PO/invoice/GR extraction
  excel_parser.py       # openpyxl/pandas-based parsing
  matcher_service.py    # 3-way match logic (fuzzy + tolerance checks)
  report_service.py     # PDF report generation (reportlab)
  email_service.py      # SMTP mismatch alerts + approver emails
templates/              # Jinja2 HTML templates
static/                 # CSS + JS (upload.js, results.js)
```

## Running Locally

```bash
pip install -r requirements.txt
cp .env.example .env    # fill in SMTP credentials
python app.py
# → http://127.0.0.1:5000
```

## Key Workflows

1. **Upload** — Upload PO, Invoice, and GR files (PDF/XLSX/CSV) via `/upload`
2. **Match** — Trigger 3-way match for a PO number; results saved to SQLite DB
3. **Review** — View match results and mismatch details at `/results/<po_number>`
4. **Approve/Reject** — Approver receives email link; approves or rejects at `/approval/<id>`
5. **History** — View all past matches at `/history`
6. **Settings** — Configure tolerances and SMTP at `/settings`

## Matching Logic (`services/matcher_service.py`)

- Vendor name similarity check (fuzzy, threshold 0.85)
- Line-item matching by line number first, then fuzzy description (threshold 0.6)
- Quantity check: invoiced qty must not exceed GR received qty
- Unit price check: deviation vs PO within `price_tolerance_pct` (default 1%)
- Line total check: deviation within `total_tolerance_pct` (default 1%)
- Grand total check
- Unmatched invoice lines (items invoiced but not on PO) flagged as ERROR

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SMTP_HOST` | `smtp.gmail.com` | Email server |
| `SMTP_PORT` | `587` | Email port |
| `SMTP_USER` | — | Email login |
| `SMTP_PASSWORD` | — | Email app password |
| `ALERT_EMAIL` | — | Receives mismatch alerts |
| `APPROVER_EMAIL` | — | Receives approval requests |
| `APP_URL` | `http://localhost:5000` | Base URL for email links |

## Database

SQLite at `database.db`. Schema auto-created on first run via `db.create_all()`.

## Testing

No automated test suite yet. Manual testing:
1. Upload sample PO + matching Invoice + GR → expect MATCHED
2. Upload PO + Invoice with price deviation > 1% → expect PENDING_APPROVAL + email
3. Upload only PO (no Invoice/GR) → expect INCOMPLETE
