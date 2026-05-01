from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, request
from models import db
from models.email_thread import EmailThread
from services.email_service import send_reply

inbox_bp = Blueprint('inbox', __name__)


@inbox_bp.route('/inbox')
def inbox():
    threads = EmailThread.query.order_by(EmailThread.created_at.desc()).all()
    return render_template('inbox.html', threads=threads)


@inbox_bp.route('/inbox/<int:thread_id>')
def email_detail(thread_id):
    thread = EmailThread.query.get_or_404(thread_id)
    return render_template('email_detail.html', thread=thread)


@inbox_bp.route('/inbox/<int:thread_id>/approve', methods=['POST'])
def approve(thread_id):
    thread = EmailThread.query.get_or_404(thread_id)
    edited = request.form.get('reply_body', '').strip()
    if edited:
        thread.edited_reply = edited

    ok, err = send_reply(thread)
    if ok:
        thread.status = 'sent'
        thread.reviewed_at = datetime.utcnow()
        db.session.commit()
        return redirect(url_for('inbox.inbox'))

    db.session.commit()
    return render_template('email_detail.html', thread=thread, error=err)


@inbox_bp.route('/inbox/<int:thread_id>/reject', methods=['POST'])
def reject(thread_id):
    thread = EmailThread.query.get_or_404(thread_id)
    thread.status = 'rejected'
    thread.reviewed_at = datetime.utcnow()
    db.session.commit()
    return redirect(url_for('inbox.inbox'))


@inbox_bp.route('/inbox/<int:thread_id>/regenerate', methods=['POST'])
def regenerate(thread_id):
    thread = EmailThread.query.get_or_404(thread_id)
    try:
        from services.agent_service import generate_reply
        draft = generate_reply(
            thread.subject or '',
            thread.sender_name or thread.sender_email,
            thread.body_text or '',
        )
        thread.draft_reply = draft
        thread.edited_reply = None
        thread.error = None
        db.session.commit()
    except Exception as e:
        thread.error = str(e)[:500]
        db.session.commit()
        return render_template('email_detail.html', thread=thread, error=str(e))
    return redirect(url_for('inbox.email_detail', thread_id=thread_id))
