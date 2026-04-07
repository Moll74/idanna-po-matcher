import re
import pandas as pd
from datetime import date


# Column name aliases → internal field names
COLUMN_ALIASES = {
    'description': ['description', 'item', 'product', 'goods', 'service', 'detail', 'name', 'artikel'],
    'quantity': ['quantity', 'qty', 'antal', 'menge', 'amount qty', 'units'],
    'unit_price': ['unit price', 'unit_price', 'price', 'pris', 'enhedspris', 'rate', 'unit cost'],
    'line_total': ['line total', 'line_total', 'total', 'amount', 'beløb', 'subtotal', 'ext price'],
    'line_number': ['line', 'line no', 'line number', '#', 'nr', 'pos'],
    'quantity_received': ['quantity received', 'qty received', 'received', 'modtaget', 'actual qty'],
}

HEADER_KEYWORDS = set(
    w for aliases in COLUMN_ALIASES.values() for w in aliases
)


def _find_header_row(df_raw):
    """Scan first 15 rows to find the header row."""
    for i, row in df_raw.head(15).iterrows():
        cells = [str(c).strip().lower() for c in row if pd.notna(c)]
        matches = sum(1 for c in cells if any(k in c for k in HEADER_KEYWORDS))
        if matches >= 2:
            return i
    return 0


def _resolve_columns(df):
    """Map actual column names to internal field names."""
    mapping = {}
    for col in df.columns:
        col_lower = str(col).strip().lower()
        for field, aliases in COLUMN_ALIASES.items():
            if any(alias in col_lower for alias in aliases):
                if field not in mapping:
                    mapping[field] = col
    return mapping


def _clean_number(val):
    """Convert European or American formatted numbers to float."""
    if pd.isna(val):
        return 0.0
    s = str(val).strip()
    # Remove currency symbols
    s = re.sub(r'[^\d.,\-]', '', s)
    if not s or s == '-':
        return 0.0
    # European format: 1.000,50 → 1000.50
    if re.match(r'^\d{1,3}(\.\d{3})+(,\d+)?$', s):
        s = s.replace('.', '').replace(',', '.')
    else:
        s = s.replace(',', '')
    try:
        return float(s)
    except ValueError:
        return 0.0


def _parse_metadata(df_raw, header_row):
    """Extract PO number, vendor, total, date from rows above the header."""
    meta = {'po_number': '', 'vendor_name': '', 'grand_total': 0.0, 'doc_date': None, 'doc_number': ''}
    text_block = []
    for i in range(min(header_row, 20)):
        row = df_raw.iloc[i]
        for cell in row:
            if pd.notna(cell):
                text_block.append(str(cell).strip())

    full_text = ' '.join(text_block)

    # PO number
    m = re.search(r'(?:P\.?O\.?|Purchase Order|Order|Ref)[.:\s#]*([A-Z0-9\-/]+)', full_text, re.IGNORECASE)
    if m:
        meta['po_number'] = m.group(1).strip()

    # Invoice / GR number
    m = re.search(r'(?:Invoice|Faktura|INV)[.:\s#]*([A-Z0-9\-/]+)', full_text, re.IGNORECASE)
    if m:
        meta['doc_number'] = m.group(1).strip()

    # Vendor name — look for "Vendor:", "Supplier:", "From:", "Leverandør:"
    m = re.search(r'(?:Vendor|Supplier|From|Leverand.r|Bill To)[:\s]+([^\n,;]+)', full_text, re.IGNORECASE)
    if m:
        meta['vendor_name'] = m.group(1).strip()

    # Grand total — last large number near "Total"
    m = re.search(r'(?:Grand Total|Total|Amount Due|I alt)[:\s]*([\d.,]+)', full_text, re.IGNORECASE)
    if m:
        meta['grand_total'] = _clean_number(m.group(1))

    return meta


def parse_excel(file_path, doc_type):
    """
    Parse an Excel or CSV file.
    doc_type: 'po', 'invoice', or 'gr'
    Returns dict with metadata and line_items list.
    """
    if file_path.endswith('.csv'):
        df_raw = pd.read_csv(file_path, header=None, dtype=str)
    else:
        df_raw = pd.read_excel(file_path, header=None, dtype=str)

    header_row = _find_header_row(df_raw)
    meta = _parse_metadata(df_raw, header_row)

    # Re-read with proper header
    if file_path.endswith('.csv'):
        df = pd.read_csv(file_path, header=header_row, dtype=str)
    else:
        df = pd.read_excel(file_path, header=header_row, dtype=str)

    df.columns = [str(c).strip() for c in df.columns]
    col_map = _resolve_columns(df)

    line_items = []
    for idx, row in df.iterrows():
        desc = str(row.get(col_map.get('description', ''), '')).strip() if 'description' in col_map else ''
        if not desc or desc.lower() in ('nan', 'none', ''):
            continue

        if doc_type == 'gr':
            qty_received = _clean_number(row.get(col_map.get('quantity_received', col_map.get('quantity', '')), 0))
            line_items.append({
                'line_number': len(line_items) + 1,
                'description': desc,
                'quantity_received': qty_received,
            })
        else:
            qty = _clean_number(row.get(col_map.get('quantity', ''), 0))
            price = _clean_number(row.get(col_map.get('unit_price', ''), 0))
            total = _clean_number(row.get(col_map.get('line_total', ''), 0))
            if total == 0 and qty and price:
                total = round(qty * price, 2)
            line_items.append({
                'line_number': len(line_items) + 1,
                'description': desc,
                'quantity': qty,
                'unit_price': price,
                'line_total': total,
            })

    # Derive grand_total from line items if not found in metadata
    if meta['grand_total'] == 0.0 and line_items and doc_type != 'gr':
        meta['grand_total'] = round(sum(li['line_total'] for li in line_items), 2)

    return {
        'po_number': meta['po_number'],
        'vendor_name': meta['vendor_name'],
        'grand_total': meta['grand_total'],
        'doc_date': meta['doc_date'],
        'doc_number': meta['doc_number'],
        'line_items': line_items,
        'needs_review': not meta['po_number'] or not meta['vendor_name'],
    }
