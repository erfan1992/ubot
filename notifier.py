import requests
import logging
from config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID

logger = logging.getLogger(__name__)


def send_telegram(text):
    """ارسال پیام به تلگرام از طریق Bot API"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    params = {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        resp = requests.get(url, params=params, timeout=10)
        result = resp.json()
        if not result.get("ok"):
            logger.error(f"تلگرام: {result}")
    except Exception as e:
        logger.error(f"خطای تلگرام: {e}")