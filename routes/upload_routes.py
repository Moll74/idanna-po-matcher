import os
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from models import db
from models.purchase_order import PurchaseOrder, POLineItem
from models.invoice import Invoice, InvoiceLineItem
from models.goods_receipt import GoodsReceipt, GRLineItem
from services.parser_service import parse_document
from config import ALLOWED_EXTENSIONS

upload_bp = Blueprint('upload', __name__)


def _allowed(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@upload_bp.route('/api/upload/<doc_type>', methods=['POST'])
def upload_document(doc_type):
    """
    Upload a document. doc_type: po | invoice | gr
    Returns parsed data and a needs_review flag.
    """
    if doc_type not in ('po', 'invoice', 'gr'):
        return jsonify({'error': 'Invalid doc_type'}), 400

    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if not file.filename or not _allowed(file.filename):
        return jsonify({'error': 'Invalid file type. Use PDF, Excel, or CSV.'}), 400

    filename = secure_filename(file.filename)
    save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file.save(save_path)

    try:
        parsed = parse_document(save_path, doc_type)
    except Exception as e:
        return jsonify({'error': f'Parsing failed: {str(e)}'}), 422

    # Save to database
    try:
        if doc_type == 'po':
            # Replace existing PO with same number
            existing = PurchaseOrder.query.filter_by(po_number=parsed['po_number']).first()
            if existing:
                db.session.delete(existing)
                db.session.flush()
            doc = PurchaseOrder(
                po_number=parsed['po_number'],
                vendor_name=parsed['vendor_name'],
                grand_total=parsed['grand_total'],
                raw_file_path=save_path,
            )
            db.session.add(doc)
            db.session.flush()
            for li in parsed['line_items']:
                db.session.add(POLineItem(
                    po_id=doc.id,
                    line_number=li['line_number'],
                    description=li['description'],
                    quantity=li['quantity'],
                    unit_price=li['unit_price'],
                    line_total=li['line_total'],
                ))

        elif doc_type == 'invoice':
            doc = Invoice(
                po_number=parsed['po_number'],
                invoice_number=parsed.get('doc_number', ''),
                vendor_name=parsed['vendor_name'],
                grand_total=parsed['grand_total'],
                raw_file_path=save_path,
            )
            db.session.add(doc)
            db.session.flush()
            for li in parsed['line_items']:
                db.session.add(InvoiceLineItem(
                    invoice_id=doc.id,
                    line_number=li['line_number'],
                    description=li['description'],
                    quantity=li['quantity'],
                    unit_price=li['unit_price'],
                    line_total=li['line_total'],
                ))

        elif doc_type == 'gr':
            doc = GoodsReceipt(
                po_number=parsed['po_number'],
                vendor_name=parsed['vendor_name'],
                raw_file_path=save_path,
            )
            db.session.add(doc)
            db.session.flush()
            for li in parsed['line_items']:
                db.session.add(GRLineItem(
                    gr_id=doc.id,
                    line_number=li['line_number'],
                    description=li['description'],
                    quantity_received=li['quantity_received'],
                ))

        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {str(e)}'}), 500

    return jsonify({
        'success': True,
        'doc_type': doc_type,
        'po_number': parsed['po_number'],
        'vendor_name': parsed['vendor_name'],
        'grand_total': parsed['grand_total'],
        'line_item_count': len(parsed['line_items']),
        'needs_review': parsed.get('needs_review', False),
        'raw_text': parsed.get('raw_text', ''),
    })


@upload_bp.route('/api/upload/manual', methods=['POST'])
def upload_manual():
    """Accept manually entered document data (JSON body)."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data'}), 400

    doc_type = data.get('doc_type')
    po_number = (data.get('po_number') or '').strip()
    vendor_name = (data.get('vendor_name') or '').strip()
    grand_total = float(data.get('grand_total') or 0)
    line_items = data.get('line_items', [])

    if not po_number or not vendor_name:
        return jsonify({'error': 'po_number and vendor_name are required'}), 400

    try:
        if doc_type == 'po':
            existing = PurchaseOrder.query.filter_by(po_number=po_number).first()
            if existing:
                db.session.delete(existing)
                db.session.flush()
            doc = PurchaseOrder(po_number=po_number, vendor_name=vendor_name, grand_total=grand_total)
            db.session.add(doc)
            db.session.flush()
            for li in line_items:
                db.session.add(POLineItem(
                    po_id=doc.id,
                    line_number=li.get('line_number', 1),
                    description=li.get('description', ''),
                    quantity=float(li.get('quantity', 0)),
                    unit_price=float(li.get('unit_price', 0)),
                    line_total=float(li.get('line_total', 0)),
                ))

        elif doc_type == 'invoice':
            doc = Invoice(
                po_number=po_number,
                invoice_number=data.get('doc_number', ''),
                vendor_name=vendor_name,
                grand_total=grand_total,
            )
            db.session.add(doc)
            db.session.flush()
            for li in line_items:
                db.session.add(InvoiceLineItem(
                    invoice_id=doc.id,
                    line_number=li.get('line_number', 1),
                    description=li.get('description', ''),
                    quantity=float(li.get('quantity', 0)),
                    unit_price=float(li.get('unit_price', 0)),
                    line_total=float(li.get('line_total', 0)),
                ))

        elif doc_type == 'gr':
            doc = GoodsReceipt(po_number=po_number, vendor_name=vendor_name)
            db.session.add(doc)
            db.session.flush()
            for li in line_items:
                db.session.add(GRLineItem(
                    gr_id=doc.id,
                    line_number=li.get('line_number', 1),
                    description=li.get('description', ''),
                    quantity_received=float(li.get('quantity_received', 0)),
                ))

        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

    return jsonify({'success': True, 'po_number': po_number})
