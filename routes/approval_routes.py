import json
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify
from models import db
from models.match_result import MatchResult

approval_bp = Blueprint('approval', __name__)


@approval_bp.route('/approvals')
def approvals():
    pending = MatchResult.query.filter_by(status='PENDING_APPROVAL') \
        .order_by(MatchResult.created_at.desc()).all()
    return render_template('approval.html', pending=pending)


@approval_bp.route('/api/approve/<int:result_id>', methods=['POST'])
def approve(result_id):
    result = MatchResult.query.get_or_404(result_id)
    data = request.get_json() or {}
    approved_by = (data.get('approved_by') or 'Unknown').strip()

    result.status = 'APPROVED'
    result.approved_by = approved_by
    result.approved_at = datetime.utcnow()
    result.updated_at = datetime.utcnow()
    db.session.commit()

    try:
        from services.email_service import send_approval_notification
        send_approval_notification(result, approved=True)
    except Exception:
        pass

    return jsonify({'success': True, 'status': 'APPROVED'})


@approval_bp.route('/api/reject/<int:result_id>', methods=['POST'])
def reject(result_id):
    result = MatchResult.query.get_or_404(result_id)
    data = request.get_json() or {}
    reason = (data.get('reason') or '').strip()
    rejected_by = (data.get('rejected_by') or 'Unknown').strip()

    result.status = 'REJECTED'
    result.approved_by = rejected_by
    result.approved_at = datetime.utcnow()
    result.rejection_reason = reason
    result.updated_at = datetime.utcnow()
    db.session.commit()

    try:
        from services.email_service import send_approval_notification
        send_approval_notification(result, approved=False)
    except Exception:
        pass

    return jsonify({'success': True, 'status': 'REJECTED'})


@approval_bp.route('/api/settings', methods=['GET'])
def get_settings():
    from models.match_result import Setting
    settings = {s.key: s.value for s in Setting.query.all()}
    # Never return password
    settings.pop('smtp_password', None)
    return jsonify(settings)


@approval_bp.route('/api/settings', methods=['POST'])
def save_settings():
    from models.match_result import Setting
    data = request.get_json() or {}
    for key, value in data.items():
        s = Setting.query.get(key)
        if s:
            s.value = str(value)
        else:
            db.session.add(Setting(key=key, value=str(value)))
    db.session.commit()
    return jsonify({'success': True})


@approval_bp.route('/settings')
def settings_page():
    return render_template('settings.html')
