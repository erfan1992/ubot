# ============ تنظیمات بایننس ============
BINANCE_BASE = "https://api.binance.com/api/v3"

# ============ تنظیمات تلگرام ============
TELEGRAM_TOKEN = "توکن_ربات_تلگرام_شما"
TELEGRAM_CHAT_ID = "چت_آیدی_شما"

# ============ ۱۰ ارز برتر ============
TOP_SYMBOLS = [
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
    "ADAUSDT", "DOGEUSDT", "AVAXUSDT", "LINKUSDT", "DOTUSDT",
]

# ============ پارامترهای UT Bot (طبق عکس) ============
INTERVAL = "1d"     # تایم‌فریم روزانه
A_PARAM = 4.0       # Key Value
C_PARAM = 10        # ATR Period
LIMIT = 300         # تعداد کندل برای محاسبه

# ============ زمان‌بندی ============
SLEEP_BETWEEN_SYMBOLS = 0.3   # ثانیه بین هر نماد
SLEEP_BETWEEN_ROUNDS = 3600   # ثانیه بین هر دور کامل (۱ ساعت)