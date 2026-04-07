from datetime import datetime
from models import db


class PurchaseOrder(db.Model):
    __tablename__ = 'purchase_orders'

    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.Text, nullable=False, unique=True)
    vendor_name = db.Column(db.Text, nullable=False)
    po_date = db.Column(db.Date, nullable=True)
    grand_total = db.Column(db.Float, nullable=False)
    currency = db.Column(db.Text, default='DKK')
    raw_file_path = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    line_items = db.relationship('POLineItem', backref='purchase_order', cascade='all, delete-orphan')


class POLineItem(db.Model):
    __tablename__ = 'po_line_items'

    id = db.Column(db.Integer, primary_key=True)
    po_id = db.Column(db.Integer, db.ForeignKey('purchase_orders.id'), nullable=False)
    line_number = db.Column(db.Integer)
    description = db.Column(db.Text)
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    line_total = db.Column(db.Float, nullable=False)
