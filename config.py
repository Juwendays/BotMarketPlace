"""Tunable constants for the price tracker bot."""
import os

from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ADMIN_TELEGRAM_ID = int(os.getenv("ADMIN_TELEGRAM_ID") or 0)
HTTP_PROXY = os.getenv("HTTP_PROXY") or None
USE_PLAYWRIGHT_FALLBACK = os.getenv("USE_PLAYWRIGHT_FALLBACK", "true").lower() == "true"

DEFAULT_INTERVAL_MIN = 30
MIN_INTERVAL_MIN = 5
MAX_PRODUCTS_PER_USER = 20
ALERT_COOLDOWN_HOURS = 6
DEFAULT_DROP_PERCENT = 10.0
REFERENCE_WINDOW_DAYS = 7
HISTORY_RETENTION_DAYS = 90

SCRAPE_TIMEOUT_SEC = 15
SCRAPE_RETRY_COUNT = 3
SCRAPE_DELAY_MIN_SEC = 2
SCRAPE_DELAY_MAX_SEC = 5

DB_PATH = "price_tracker.db"
LOG_FILE = "bot.log"
CHART_DIR = "charts"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
]
