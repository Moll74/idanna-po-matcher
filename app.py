import os
import json
from flask import Flask
from models import db
from config import DATABASE_PATH, UPLOAD_FOLDER, REPORTS_FOLDER


def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DATABASE_PATH}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(REPORTS_FOLDER, exist_ok=True)

    db.init_app(app)

    # Import models so SQLAlchemy knows about them
    from models.purchase_order import PurchaseOrder, POLineItem
    from models.invoice import Invoice, InvoiceLineItem
    from models.goods_receipt import GoodsReceipt, GRLineItem
    from models.match_result import MatchResult, Setting

    # Register blueprints
    from routes.upload_routes import upload_bp
    from routes.match_routes import match_bp
    from routes.history_routes import history_bp
    from routes.approval_routes import approval_bp
    from routes.inbox_routes import inbox_bp

    app.register_blueprint(upload_bp)
    app.register_blueprint(match_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(approval_bp)
    app.register_blueprint(inbox_bp)

    # Jinja filter for parsing JSON in templates
    app.jinja_env.filters['from_json'] = json.loads

    with app.app_context():
        db.create_all()
        _seed_default_settings()

    # Test email endpoint
    @app.route('/api/settings/test-email', methods=['POST'])
    def test_email():
        from flask import jsonify
        from models.match_result import Setting
        from services.email_service import send_test_email
        alert = Setting.query.get('alert_email')
        to = alert.value if alert and alert.value else None
        if not to:
            return jsonify({'error': 'No alert_email configured in settings'}), 400
        ok, err = send_test_email(to)
        return jsonify({'success': ok, 'error': err})

    return app


def _seed_default_settings():
    from models.match_result import Setting
    defaults = [
        ('price_tolerance_pct', '1.0', 'Max % price deviation allowed before flagging mismatch'),
        ('total_tolerance_pct', '1.0', 'Max % total deviation allowed before flagging mismatch'),
        ('smtp_host', 'smtp.gmail.com', 'Email server host'),
        ('smtp_port', '587', 'Email server port'),
        ('smtp_user', '', 'Email login username'),
        ('smtp_password', '', 'Email login password'),
        ('alert_email', '', 'Email address that receives mismatch alerts'),
        ('approver_email', '', 'Email address of the approver'),
        ('app_url', 'http://localhost:5000', 'Base URL for links in emails'),
    ]
    for key, value, desc in defaults:
        if not Setting.query.get(key):
            db.session.add(Setting(key=key, value=value, description=desc))
    db.session.commit()


def _start_inbox_scheduler(app):
    from apscheduler.schedulers.background import BackgroundScheduler
    from services.inbox_service import poll_inbox
    from config import INBOX_POLL_INTERVAL
    scheduler = BackgroundScheduler()
    scheduler.add_job(poll_inbox, 'interval', seconds=INBOX_POLL_INTERVAL, args=[app])
    scheduler.start()


if __name__ == '__main__':
    app = create_app()
    _start_inbox_scheduler(app)
    print("\n  Idanna Aps — PO Matcher")
    import socket
    local_ip = socket.gethostbyname(socket.gethostname())
    print(f"  Local:   http://127.0.0.1:5000")
    print(f"  Network: http://{local_ip}:5000\n")
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
