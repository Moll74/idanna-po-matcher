import json
import os
from flask import Blueprint, request, jsonify, render_template, send_file
from models.match_result import MatchResult
from models.purchase_order import PurchaseOrder
from models.invoice import Invoice
from models.goods_receipt import GoodsReceipt
from services.matcher_service import run_match

match_bp = Blueprint('match', __name__)


@match_bp.route('/')
def index():
    recent = MatchResult.query.order_by(MatchResult.created_at.desc()).limit(10).all()
    return render_template('index.html', recent=recent)


@match_bp.route('/results/<int:result_id>')
def results(result_id):
    result = MatchResult.query.get_or_404(result_id)
    mismatches = json.loads(result.mismatch_details or '[]')
    po = PurchaseOrder.query.get(result.po_id)
    inv = Invoice.query.get(result.invoice_id)
    gr = GoodsReceipt.query.get(result.gr_id)
    return render_template('results.html', result=result, mismatches=mismatches, po=po, inv=inv, gr=gr)


@match_bp.route('/api/match', methods=['POST'])
def trigger_match():
    data = request.get_json() or {}
    po_number = (data.get('po_number') or '').strip()
    if not po_number:
        return jsonify({'error': 'po_number is required'}), 400
    try:
        result = run_match(po_number)
        return jsonify({
            'result_id': result.id,
            'status': result.status,
            'mismatch_count': len(json.loads(result.mismatch_details or '[]')),
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@match_bp.route('/api/results/<int:result_id>')
def get_result(result_id):
    result = MatchResult.query.get_or_404(result_id)
    po = PurchaseOrder.query.get(result.po_id)
    inv = Invoice.query.get(result.invoice_id)
    gr = GoodsReceipt.query.get(result.gr_id)

    po_lines = [{'line_number': l.line_number, 'description': l.description,
                  'quantity': l.quantity, 'unit_price': l.unit_price, 'line_total': l.line_total}
                for l in (po.line_items if po else [])]
    inv_lines = [{'line_number': l.line_number, 'description': l.description,
                   'quantity': l.quantity, 'unit_price': l.unit_price, 'line_total': l.line_total}
                 for l in (inv.line_items if inv else [])]
    gr_lines = [{'line_number': l.line_number, 'description': l.description,
                  'quantity_received': l.quantity_received}
                for l in (gr.line_items if gr else [])]

    return jsonify({
        'id': result.id,
        'po_number': result.po_number,
        'status': result.status,
        'mismatches': json.loads(result.mismatch_details or '[]'),
        'po': {'vendor_name': po.vendor_name if po else '', 'grand_total': po.grand_total if po else 0},
        'invoice': {'vendor_name': inv.vendor_name if inv else '', 'grand_total': inv.grand_total if inv else 0,
                    'invoice_number': inv.invoice_number if inv else ''},
        'gr': {'vendor_name': gr.vendor_name if gr else ''},
        'po_lines': po_lines,
        'inv_lines': inv_lines,
        'gr_lines': gr_lines,
        'approved_by': result.approved_by,
        'approved_at': result.approved_at.isoformat() if result.approved_at else None,
        'rejection_reason': result.rejection_reason,
        'created_at': result.created_at.isoformat(),
    })


@match_bp.route('/api/results/<int:result_id>/export/<fmt>')
def export_report(result_id, fmt):
    result = MatchResult.query.get_or_404(result_id)
    if fmt == 'pdf':
        from services.report_service import generate_pdf_report
        path = generate_pdf_report(result)
        return send_file(path, as_attachment=True,
                         download_name=f'match_report_{result.po_number}.pdf')
    elif fmt == 'excel':
        from services.report_service import generate_excel_report
        path = generate_excel_report(result)
        return send_file(path, as_attachment=True,
                         download_name=f'match_report_{result.po_number}.xlsx')
    return jsonify({'error': 'Unknown format'}), 400
