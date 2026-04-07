import json
from flask import Blueprint, render_template, request, jsonify
from models.match_result import MatchResult

history_bp = Blueprint('history', __name__)


@history_bp.route('/history')
def history():
    return render_template('history.html')


@history_bp.route('/api/history')
def api_history():
    status_filter = request.args.get('status', '')
    search = request.args.get('search', '')
    page = int(request.args.get('page', 1))
    per_page = 20

    q = MatchResult.query
    if status_filter:
        q = q.filter_by(status=status_filter)
    if search:
        q = q.filter(MatchResult.po_number.ilike(f'%{search}%'))
    q = q.order_by(MatchResult.created_at.desc())
    total = q.count()
    items = q.offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        'total': total,
        'page': page,
        'per_page': per_page,
        'items': [{
            'id': r.id,
            'po_number': r.po_number,
            'status': r.status,
            'mismatch_count': len(json.loads(r.mismatch_details or '[]')),
            'approved_by': r.approved_by,
            'created_at': r.created_at.isoformat(),
        } for r in items],
    })
