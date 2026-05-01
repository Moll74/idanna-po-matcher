import smtplib
import json
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from models.match_result import Setting


def _get(key, default=''):
    s = Setting.query.get(key)
    return s.value if s and s.value else default


def _build_smtp():
    host = _get('smtp_host', 'smtp.gmail.com')
    port = int(_get('smtp_port', '587'))
    user = _get('smtp_user')
    password = _get('smtp_password')
    return host, port, user, password


def _send(to_addrs, subject, html_body, attachment_path=None):
    host, port, user, password = _build_smtp()
    if not user or not password or not to_addrs:
        return False, 'Email not configured'

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = user
    msg['To'] = ', '.join(to_addrs) if isinstance(to_addrs, list) else to_addrs

    msg.attach(MIMEText(html_body, 'html'))

    if attachment_path:
        try:
            with open(attachment_path, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
            encoders.encode_base64(part)
            import os
            part.add_header('Content-Disposition', f'attachment; filename="{os.path.basename(attachment_path)}"')
            msg.attach(part)
        except Exception:
            pass

    try:
        with smtplib.SMTP(host, port) as server:
            server.ehlo()
            server.starttls()
            server.login(user, password)
            server.sendmail(user, to_addrs if isinstance(to_addrs, list) else [to_addrs], msg.as_string())
        return True, None
    except Exception as e:
        return False, str(e)


def send_mismatch_alert(match_result):
    """Send alert email when a mismatch is detected."""
    alert_email = _get('alert_email')
    approver_email = _get('approver_email')
    app_url = _get('app_url', 'http://localhost:5000')

    recipients = list({e for e in [alert_email, approver_email] if e})
    if not recipients:
        return

    mismatches = json.loads(match_result.mismatch_details or '[]')
    mismatch_rows = ''.join(
        f'<tr style="background:#fadbd8"><td style="padding:6px 12px">!</td>'
        f'<td style="padding:6px 12px">{m["message"]}</td></tr>'
        for m in mismatches
    )

    html = f"""
    <html><body style="font-family:Arial,sans-serif;color:#2c3e50">
    <div style="max-width:600px;margin:0 auto">
      <div style="background:#1a5276;color:white;padding:16px 24px;border-radius:8px 8px 0 0">
        <h2 style="margin:0">ACTION REQUIRED: PO Mismatch Detected</h2>
      </div>
      <div style="background:#fff;border:1px solid #d5d8dc;padding:24px;border-radius:0 0 8px 8px">
        <p>A 3-way match has failed for:</p>
        <table style="width:100%;border-collapse:collapse;margin:12px 0">
          <tr><td style="padding:4px 0;color:#7f8c8d;width:140px">PO Number</td><td><strong>{match_result.po_number}</strong></td></tr>
          <tr><td style="padding:4px 0;color:#7f8c8d">Match ID</td><td>#{match_result.id}</td></tr>
        </table>

        <h3 style="color:#c0392b;margin-top:16px">Mismatches Found ({len(mismatches)})</h3>
        <table style="width:100%;border-collapse:collapse">
          {mismatch_rows}
        </table>

        <div style="margin-top:20px;text-align:center">
          <a href="{app_url}/results/{match_result.id}"
             style="background:#1a5276;color:white;padding:10px 24px;border-radius:5px;text-decoration:none;font-weight:bold">
            Review &amp; Approve
          </a>
        </div>
      </div>
      <p style="text-align:center;color:#aaa;font-size:12px;margin-top:12px">
        Idanna Aps — PO Matcher
      </p>
    </div>
    </body></html>
    """

    # Try to attach PDF report
    attachment = None
    try:
        from services.report_service import generate_pdf_report
        attachment = generate_pdf_report(match_result)
    except Exception:
        pass

    ok, err = _send(recipients, f'[ACTION REQUIRED] PO Mismatch — {match_result.po_number}', html, attachment)
    if ok:
        from models import db
        match_result.email_sent = True
        db.session.commit()


def send_approval_notification(match_result, approved=True):
    """Notify when a match is approved or rejected."""
    alert_email = _get('alert_email')
    if not alert_email:
        return

    action = 'Approved' if approved else 'Rejected'
    color = '#1e8449' if approved else '#c0392b'
    extra = f'<p><strong>Reason:</strong> {match_result.rejection_reason}</p>' if not approved and match_result.rejection_reason else ''

    html = f"""
    <html><body style="font-family:Arial,sans-serif;color:#2c3e50">
    <div style="max-width:600px;margin:0 auto;background:#fff;border:1px solid #d5d8dc;border-radius:8px;padding:24px">
      <h2 style="color:{color}">PO Match {action}: {match_result.po_number}</h2>
      <p>{action} by <strong>{match_result.approved_by}</strong></p>
      {extra}
      <p><a href="{_get('app_url','http://localhost:5000')}/results/{match_result.id}">View details</a></p>
    </div>
    </body></html>
    """
    _send([alert_email], f'PO Match {action} — {match_result.po_number}', html)


def send_test_email(to_email):
    html = """
    <html><body style="font-family:Arial,sans-serif;padding:24px">
    <h2>Test Email from Idanna PO Matcher</h2>
    <p>Email configuration is working correctly.</p>
    </body></html>
    """
    return _send([to_email], 'Test Email — Idanna PO Matcher', html)


def send_reply(thread):
    """Send the approved draft reply back to the original sender."""
    _, _, smtp_user, _ = _build_smtp()
    reply_body = thread.edited_reply or thread.draft_reply or ''
    if not reply_body:
        return False, 'No reply body'

    subject = thread.subject or ''
    if not subject.lower().startswith('re:'):
        subject = f'Re: {subject}'

    host, port, user, password = _build_smtp()
    if not user or not password:
        return False, 'Email not configured'

    from email.mime.multipart import MIMEMultipart as _MM
    from email.mime.text import MIMEText as _MT
    import smtplib as _smtp

    msg = _MM('alternative')
    msg['Subject'] = subject
    msg['From'] = user
    msg['To'] = thread.sender_email
    msg['In-Reply-To'] = thread.message_id
    msg['References'] = thread.message_id

    plain = reply_body
    html_body = f'<html><body style="font-family:Arial,sans-serif;white-space:pre-wrap">{reply_body}</body></html>'
    msg.attach(_MT(plain, 'plain'))
    msg.attach(_MT(html_body, 'html'))

    try:
        with _smtp.SMTP(host, port) as server:
            server.ehlo()
            server.starttls()
            server.login(user, password)
            server.sendmail(user, [thread.sender_email], msg.as_string())
        return True, None
    except Exception as e:
        return False, str(e)
