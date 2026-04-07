from datetime import datetime
from models import db


class MatchResult(db.Model):
    __tablename__ = 'match_results'

    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.Text, nullable=False)
    po_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'))
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'))
    gr_id = db.Column(db.Integer, db.ForeignKey('goods_receipts.id'))
    # MATCHED / MISMATCH / INCOMPLETE / PENDING_APPROVAL / APPROVED / REJECTED
    status = db.Column(db.Text, nullable=False)
    mismatch_details = db.Column(db.Text)   # JSON string
    approved_by = db.Column(db.Text)
    approved_at = db.Column(db.DateTime)
    rejection_reason = db.Column(db.Text)
    email_sent = db.Column(db.Boolean, default=False)
    report_path = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Setting(db.Model):
    __tablename__ = 'settings'

    key = db.Column(db.Text, primary_key=True)
    value = db.Column(db.Text, nullable=False)
    description = db.Column(db.Text)
