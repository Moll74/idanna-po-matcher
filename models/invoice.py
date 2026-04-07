from datetime import datetime
from models import db


class Invoice(db.Model):
    __tablename__ = 'invoices'

    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.Text, nullable=False)
    invoice_number = db.Column(db.Text)
    vendor_name = db.Column(db.Text, nullable=False)
    invoice_date = db.Column(db.Date, nullable=True)
    grand_total = db.Column(db.Float, nullable=False)
    currency = db.Column(db.Text, default='DKK')
    raw_file_path = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    line_items = db.relationship('InvoiceLineItem', backref='invoice', cascade='all, delete-orphan')


class InvoiceLineItem(db.Model):
    __tablename__ = 'invoice_line_items'

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False)
    line_number = db.Column(db.Integer)
    description = db.Column(db.Text)
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    line_total = db.Column(db.Float, nullable=False)
