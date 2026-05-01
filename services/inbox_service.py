import imaplib
import email as _email
from email.header import decode_header as _decode_header_raw
from email.utils import parsedate_to_datetime, getaddresses
from datetime import datetime


GMAIL_IMAP_HOST = 'imap.gmail.com'
GMAIL_IMAP_PORT = 993


def _decode_str(value):
    if not value:
        return ''
    parts = []
    for chunk, charset in _decode_header_raw(value):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(charset or 'utf-8', errors='replace'))
        else:
            parts.append(chunk)
    return ''.join(parts)


def _parse_from(from_header):
    pairs = getaddresses([from_header or ''])
    if pairs:
        name, addr = pairs[0]
        return name.strip(), addr.strip().lower()
    return '', ''


def _get_text_body(msg):
    """Extract plain-text body, falling back to HTML stripped of tags."""
    if msg.is_multipart():
        for part in msg.walk():
            ct = part.get_content_type()
            cd = str(part.get('Content-Disposition', ''))
            if ct == 'text/plain' and 'attachment' not in cd:
                charset = part.get_content_charset() or 'utf-8'
                return part.get_payload(decode=True).decode(charset, errors='replace')
        for part in msg.walk():
            if part.get_content_type() == 'text/html':
                charset = part.get_content_charset() or 'utf-8'
                html = part.get_payload(decode=True).decode(charset, errors='replace')
                return _strip_html(html)
    else:
        charset = msg.get_content_charset() or 'utf-8'
        return msg.get_payload(decode=True).decode(charset, errors='replace')
    return ''


def _strip_html(html):
    import re
    text = re.sub(r'<[^>]+>', ' ', html)
    text = re.sub(r'[ \t]+', ' ', text)
    return '\n'.join(line.strip() for line in text.splitlines()).strip()


def poll_inbox(app):
    """Fetch unseen Gmail messages, store them, and generate Claude draft replies."""
    with app.app_context():
        try:
            from config import GMAIL_USER, GMAIL_APP_PASSWORD
        except ImportError:
            return

        if not GMAIL_USER or not GMAIL_APP_PASSWORD:
            return

        try:
            mail = imaplib.IMAP4_SSL(GMAIL_IMAP_HOST, GMAIL_IMAP_PORT)
            mail.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            mail.select('INBOX')
            _, data = mail.search(None, 'UNSEEN')
            uids = data[0].split() if data[0] else []

            from models import db
            from models.email_thread import EmailThread
            from services.agent_service import generate_reply

            for uid in uids:
                _, raw_data = mail.fetch(uid, '(RFC822)')
                if not raw_data or raw_data[0] is None:
                    continue
                raw_email = raw_data[0][1]
                msg = _email.message_from_bytes(raw_email)

                message_id = msg.get('Message-ID', '').strip()
                if not message_id:
                    continue

                if EmailThread.query.filter_by(message_id=message_id).first():
                    continue

                subject = _decode_str(msg.get('Subject', '(no subject)'))
                sender_name, sender_email = _parse_from(msg.get('From', ''))
                body_text = _get_text_body(msg)

                try:
                    received_at = parsedate_to_datetime(msg.get('Date', ''))
                except Exception:
                    received_at = datetime.utcnow()

                thread = EmailThread(
                    message_id=message_id,
                    subject=subject,
                    sender_name=sender_name,
                    sender_email=sender_email,
                    body_text=body_text,
                    received_at=received_at,
                    status='pending',
                )
                db.session.add(thread)
                db.session.flush()

                try:
                    draft = generate_reply(subject, sender_name or sender_email, body_text or '')
                    thread.draft_reply = draft
                except Exception as e:
                    thread.error = str(e)[:500]

                db.session.commit()

            mail.logout()
        except Exception as e:
            print(f'[inbox_service] poll error: {e}')
