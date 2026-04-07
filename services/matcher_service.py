import json
from difflib import SequenceMatcher
from datetime import datetime
from models import db
from models.purchase_order import PurchaseOrder
from models.invoice import Invoice
from models.goods_receipt import GoodsReceipt
from models.match_result import MatchResult, Setting


def _get_setting(key, default):
    s = Setting.query.get(key)
    return float(s.value) if s and s.value else default


def _normalize(text):
    """Lowercase, strip punctuation for comparison."""
    import re
    return re.sub(r'[^\w\s]', '', str(text).lower()).strip()


def _similarity(a, b):
    return SequenceMatcher(None, _normalize(a), _normalize(b)).ratio()


def _find_gr_line(gr_lines, description, line_number):
    """Match a GR line by line number first, then fuzzy description."""
    # Pass 1: exact line number
    for gl in gr_lines:
        if gl.line_number == line_number:
            return gl
    # Pass 2: fuzzy description
    best, best_score = None, 0.0
    for gl in gr_lines:
        score = _similarity(gl.description or '', description or '')
        if score > best_score:
            best_score = score
            best = gl
    return best if best_score >= 0.6 else None


def _find_inv_line(inv_lines, description, line_number):
    """Match an invoice line to a PO line."""
    for il in inv_lines:
        if il.line_number == line_number:
            return il
    best, best_score = None, 0.0
    for il in inv_lines:
        score = _similarity(il.description or '', description or '')
        if score > best_score:
            best_score = score
            best = il
    return best if best_score >= 0.6 else None


def run_match(po_number):
    """
    Run a 3-way match for the given PO number.
    Returns the MatchResult object (saved to DB).
    """
    price_tol = _get_setting('price_tolerance_pct', 1.0)
    total_tol = _get_setting('total_tolerance_pct', 1.0)

    po = PurchaseOrder.query.filter_by(po_number=po_number).order_by(PurchaseOrder.id.desc()).first()
    inv = Invoice.query.filter_by(po_number=po_number).order_by(Invoice.id.desc()).first()
    gr = GoodsReceipt.query.filter_by(po_number=po_number).order_by(GoodsReceipt.id.desc()).first()

    missing = []
    if not po:
        missing.append('Purchase Order')
    if not inv:
        missing.append('Invoice')
    if not gr:
        missing.append('Goods Receipt')

    if missing:
        result = MatchResult(
            po_number=po_number,
            po_id=po.id if po else None,
            invoice_id=inv.id if inv else None,
            gr_id=gr.id if gr else None,
            status='INCOMPLETE',
            mismatch_details=json.dumps([{
                'field': 'missing_documents',
                'message': f"Missing: {', '.join(missing)}",
                'severity': 'ERROR',
            }]),
        )
        db.session.add(result)
        db.session.commit()
        return result

    mismatches = []

    # 1. Vendor name check
    vendor_sim = _similarity(po.vendor_name, inv.vendor_name)
    if vendor_sim < 0.85:
        mismatches.append({
            'field': 'vendor_name',
            'message': f"Vendor mismatch: PO='{po.vendor_name}' vs Invoice='{inv.vendor_name}'",
            'po_value': po.vendor_name,
            'inv_value': inv.vendor_name,
            'severity': 'ERROR',
        })

    # 2. Line item checks
    inv_lines = inv.line_items
    gr_lines = gr.line_items
    matched_inv_ids = set()

    for po_line in po.line_items:
        inv_line = _find_inv_line(inv_lines, po_line.description, po_line.line_number)
        gr_line = _find_gr_line(gr_lines, po_line.description, po_line.line_number)

        if inv_line:
            matched_inv_ids.add(inv_line.id)

        # 2a. Quantity: invoiced must not exceed received
        if inv_line and gr_line:
            if inv_line.quantity > gr_line.quantity_received + 0.001:
                mismatches.append({
                    'field': 'quantity',
                    'line': po_line.line_number,
                    'description': po_line.description,
                    'message': f"Line {po_line.line_number} ({po_line.description}): invoiced qty {inv_line.quantity} > received qty {gr_line.quantity_received}",
                    'inv_value': inv_line.quantity,
                    'gr_value': gr_line.quantity_received,
                    'severity': 'ERROR',
                })

        # 2b. Unit price: invoice vs PO within tolerance
        if inv_line and po_line.unit_price > 0:
            deviation = abs(inv_line.unit_price - po_line.unit_price) / po_line.unit_price * 100
            if deviation > price_tol:
                mismatches.append({
                    'field': 'unit_price',
                    'line': po_line.line_number,
                    'description': po_line.description,
                    'message': f"Line {po_line.line_number} ({po_line.description}): price deviation {deviation:.1f}% (limit {price_tol}%)",
                    'po_value': po_line.unit_price,
                    'inv_value': inv_line.unit_price,
                    'deviation_pct': round(deviation, 2),
                    'severity': 'ERROR',
                })

        # 2c. Line total check
        if inv_line and po_line.unit_price > 0:
            expected_total = po_line.quantity * po_line.unit_price
            if expected_total > 0:
                total_dev = abs(inv_line.line_total - expected_total) / expected_total * 100
                if total_dev > total_tol:
                    mismatches.append({
                        'field': 'line_total',
                        'line': po_line.line_number,
                        'description': po_line.description,
                        'message': f"Line {po_line.line_number} total deviation {total_dev:.1f}%",
                        'po_value': round(expected_total, 2),
                        'inv_value': inv_line.line_total,
                        'deviation_pct': round(total_dev, 2),
                        'severity': 'WARNING',
                    })

    # 2d. Unmatched invoice lines (invoiced items not on PO)
    for inv_line in inv_lines:
        if inv_line.id not in matched_inv_ids:
            mismatches.append({
                'field': 'unmatched_line',
                'line': inv_line.line_number,
                'description': inv_line.description,
                'message': f"Invoice line {inv_line.line_number} ({inv_line.description}) has no matching PO line",
                'severity': 'ERROR',
            })

    # 3. Grand total check
    if po.grand_total > 0:
        total_deviation = abs(inv.grand_total - po.grand_total) / po.grand_total * 100
        if total_deviation > total_tol:
            mismatches.append({
                'field': 'grand_total',
                'message': f"Grand total deviation {total_deviation:.1f}%: PO={po.grand_total} vs Invoice={inv.grand_total}",
                'po_value': po.grand_total,
                'inv_value': inv.grand_total,
                'deviation_pct': round(total_deviation, 2),
                'severity': 'ERROR',
            })

    # Determine status
    if not mismatches:
        status = 'MATCHED'
    else:
        status = 'PENDING_APPROVAL'

    result = MatchResult(
        po_number=po_number,
        po_id=po.id,
        invoice_id=inv.id,
        gr_id=gr.id,
        status=status,
        mismatch_details=json.dumps(mismatches),
    )
    db.session.add(result)
    db.session.commit()

    # Trigger email if mismatch
    if status == 'PENDING_APPROVAL':
        try:
            from services.email_service import send_mismatch_alert
            send_mismatch_alert(result)
        except Exception:
            pass  # Don't block the user if email fails

    return result
