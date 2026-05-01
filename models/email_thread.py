from datetime import datetime
from models import db


class EmailThread(db.Model):
    __tablename__ = 'email_threads'

    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.String(500), unique=True, nullable=False)
    subject = db.Column(db.String(500), default='(no subject)')
    sender_name = db.Column(db.String(255))
    sender_email = db.Column(db.String(255), nullable=False)
    body_text = db.Column(db.Text)
    received_at = db.Column(db.DateTime)
    status = db.Column(db.String(50), default='pending')  # pending | sent | rejected
    draft_reply = db.Column(db.Text)
    edited_reply = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    error = db.Column(db.String(500))

    @property
    def active_reply(self):
        return self.edited_reply or self.draft_reply or ''
