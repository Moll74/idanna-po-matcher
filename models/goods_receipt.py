from datetime import datetime
from models import db


class GoodsReceipt(db.Model):
    __tablename__ = 'goods_receipts'

    id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.Text, nullable=False)
    vendor_name = db.Column(db.Text, nullable=False)
    receipt_date = db.Column(db.Date, nullable=True)
    raw_file_path = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    line_items = db.relationship('GRLineItem', backref='goods_receipt', cascade='all, delete-orphan')


class GRLineItem(db.Model):
    __tablename__ = 'gr_line_items'

    id = db.Column(db.Integer, primary_key=True)
    gr_id = db.Column(db.Integer, db.ForeignKey('goods_receipts.id'), nullable=False)
    line_number = db.Column(db.Integer)
    description = db.Column(db.Text)
    quantity_received = db.Column(db.Float, nullable=False)
