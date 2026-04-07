import re
import pdfplumber
from difflib import SequenceMatcher


PO_PATTERNS = [
    r'P\.?O\.?\s*(?:Number|No|#|Nummer)[:\s]+([A-Z0-9\-/]+)',
    r'Purchase Order[:\s]+([A-Z0-9\-/]+)',
    r'Order Reference[:\s]+([A-Z0-9\-/]+)',
    r'Indkøbsordre[:\s]+([A-Z0-9\-/]+)',
]

INVOICE_PATTERNS = [
    r'Invoice\s*(?:Number|No|#)[:\s]+([A-Z0-9\-/]+)',
    r'Faktura\s*(?:Nr|#)[:\s]+([A-Z0-9\-/]+)',
    r'INV[:\s\-]+([A-Z0-9\-/]+)',
]

VENDOR_PATTERNS = [
    r'(?:Vendor|Supplier|From|Bill\s*To|Leverand.r|S.lger)[:\s]+([^\n,;]{3,60})',
]

TOTAL_PATTERNS = [
    r'(?:Grand\s*Total|Total\s*Amount|Amount\s*Due|I\s*alt|Total)[:\s]+([\d.,]+)',
]

DATE_PATTERNS = [
    r'(?:Date|Dato|Dated)[:\s]+(\d{1,2}[./-]\d{1,2}[./-]\d{2,4})',
    r'(\d{1,2}[./-]\d{1,2}[./-]\d{4})',
]

LINE_ITEM_PATTERN = re.compile(
    r'^(\d+)\s+(.{3,50}?)\s+([\d.,]+)\s+([\d.,]+)\s+([\d.,]+)\s*$'
)


def _clean_number(s):
    s = re.sub(r'[^\d.,\-]', '', str(s)).strip()
    if not s:
        return 0.0
    if re.match(r'^\d{1,3}(\.\d{3})+(,\d+)?$', s):
        s = s.replace('.', '').replace(',', '.')
    else:
        s = s.replace(',', '')
    try:
        return float(s)
    except ValueError:
        return 0.0


def _first_match(text, patterns):
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
        if m:
            return m.group(1).strip()
    return ''


def _extract_tables(pages):
    """Layer 1: extract tables via pdfplumber."""
    all_rows = []
    for page in pages:
        tables = page.extract_tables()
        for table in tables:
            for row in table:
                if row:
                    all_rows.append([str(c).strip() if c else '' for c in row])
    return all_rows


def _rows_to_line_items(rows, doc_type):
    """Convert table rows to line item dicts."""
    if not rows:
        return []

    # Try to find header row
    header_idx = 0
    for i, row in enumerate(rows):
        joined = ' '.join(row).lower()
        if any(k in joined for k in ('description', 'qty', 'quantity', 'price', 'amount', 'total')):
            header_idx = i
            break

    header = [c.lower() for c in rows[header_idx]]
    items = []

    def col(row, keywords):
        for kw in keywords:
            for i, h in enumerate(header):
                if kw in h and i < len(row):
                    return row[i]
        return ''

    for row in rows[header_idx + 1:]:
        if not any(row):
            continue
        desc = col(row, ['description', 'item', 'product', 'goods', 'detail'])
        if not desc:
            # Fall back to second non-empty cell
            non_empty = [c for c in row if c]
            desc = non_empty[1] if len(non_empty) > 1 else ''
        if not desc:
            continue

        if doc_type == 'gr':
            qty_r = col(row, ['received', 'qty', 'quantity', 'antal'])
            items.append({
                'line_number': len(items) + 1,
                'description': desc,
                'quantity_received': _clean_number(qty_r),
            })
        else:
            qty = col(row, ['qty', 'quantity', 'antal'])
            price = col(row, ['unit price', 'price', 'pris', 'rate'])
            total = col(row, ['total', 'amount', 'beløb'])
            qty_f = _clean_number(qty)
            price_f = _clean_number(price)
            total_f = _clean_number(total) or round(qty_f * price_f, 2)
            items.append({
                'line_number': len(items) + 1,
                'description': desc,
                'quantity': qty_f,
                'unit_price': price_f,
                'line_total': total_f,
            })
    return items


def _text_to_line_items(text, doc_type):
    """Layer 2: regex line item extraction from raw text."""
    items = []
    for line in text.splitlines():
        m = LINE_ITEM_PATTERN.match(line.strip())
        if m:
            desc = m.group(2).strip()
            n1, n2, n3 = _clean_number(m.group(3)), _clean_number(m.group(4)), _clean_number(m.group(5))
            if doc_type == 'gr':
                items.append({'line_number': int(m.group(1)), 'description': desc, 'quantity_received': n1})
            else:
                items.append({'line_number': int(m.group(1)), 'description': desc,
                               'quantity': n1, 'unit_price': n2, 'line_total': n3})
    return items


def parse_pdf(file_path, doc_type):
    """
    Parse a PDF file.
    doc_type: 'po', 'invoice', or 'gr'
    Returns dict with metadata and line_items list.
    """
    full_text = ''
    pages = []

    with pdfplumber.open(file_path) as pdf:
        pages = pdf.pages
        full_text = '\n'.join(p.extract_text() or '' for p in pages)

        # Layer 1: table extraction
        table_rows = _extract_tables(pages)
        line_items = _rows_to_line_items(table_rows, doc_type)

    # Layer 2: fallback to regex if no items found
    if not line_items:
        line_items = _text_to_line_items(full_text, doc_type)

    po_number = _first_match(full_text, PO_PATTERNS)
    doc_number = _first_match(full_text, INVOICE_PATTERNS)
    vendor_name = _first_match(full_text, VENDOR_PATTERNS)
    grand_total_str = _first_match(full_text, TOTAL_PATTERNS)
    grand_total = _clean_number(grand_total_str) if grand_total_str else 0.0

    # Derive total from line items if not found
    if grand_total == 0.0 and line_items and doc_type != 'gr':
        grand_total = round(sum(li.get('line_total', 0) for li in line_items), 2)

    confidence = sum([
        bool(po_number),
        bool(vendor_name),
        bool(line_items),
        grand_total > 0,
    ])
    needs_review = confidence < 2

    return {
        'po_number': po_number,
        'vendor_name': vendor_name,
        'grand_total': grand_total,
        'doc_date': None,
        'doc_number': doc_number,
        'line_items': line_items,
        'needs_review': needs_review,
        'raw_text': full_text if needs_review else '',
    }
