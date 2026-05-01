import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE_PATH = os.path.join(BASE_DIR, 'database.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
REPORTS_FOLDER = os.path.join(BASE_DIR, 'reports')
ALLOWED_EXTENSIONS = {'pdf', 'xlsx', 'xls', 'csv'}

# Default matching tolerances (overridden by DB settings)
DEFAULT_PRICE_TOLERANCE_PCT = 1.0
DEFAULT_TOTAL_TOLERANCE_PCT = 1.0

# Email defaults (overridden by DB settings)
SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', 587))
SMTP_USER = os.getenv('SMTP_USER', '')
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
ALERT_EMAIL = os.getenv('ALERT_EMAIL', '')
APPROVER_EMAIL = os.getenv('APPROVER_EMAIL', '')
APP_URL = os.getenv('APP_URL', 'http://localhost:5000')

# Gmail inbox agent
GMAIL_USER = os.getenv('GMAIL_USER', '')
GMAIL_APP_PASSWORD = os.getenv('GMAIL_APP_PASSWORD', '')
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
INBOX_POLL_INTERVAL = int(os.getenv('INBOX_POLL_INTERVAL', 60))
