# -*- coding: utf-8 -*-
"""
پایش ۱۰ ارز برتر نوبیتکس با استراتژی UT Bot Alerts
Key=4, ATR=10, تایم‌فریم روزانه, Heikin Ashi خاموش
"""

import os
import json
import time
import requests
import pandas as pd
import numpy as np
from datetime import datetime

# ==================== تنظیمات ====================
NOBITEX_BASE = "https://apiv2.nobitex.ir"
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "توکن_خودت")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "چت_آیدی_خودت")

# ۱۰ ارز برتر نوبیتکس (اگر یکی نبود، حذفش کن)
TOP_SYMBOLS = [
    "BTCIRT", "ETHIRT", "BNBIRT", "SOLIRT", "XRPIRT",
    "ADAIRT", "DOGEIRT", "TRXIRT", "DOTIRT", "AVAXIRT",
]

A_PARAM = 4.0
C_PARAM = 10
RESOLUTION = "D"
LIMIT = 300
STATE_FILE = "last_signals.json"
SLEEP_BETWEEN = 0.3
SLEEP_BETWEEN_ROUNDS = 3600


# ==================== state ====================
def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


# ==================== telegram ====================
def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        r = requests.post(url, data=payload, timeout=10)
        res = r.json()
        if not res.get("ok"):
            print(f"[Telegram ERROR] {res}")
        else:
            print("[Telegram] ارسال شد")
    except Exception as e:
        print(f"[Telegram EXCEPTION] {e}")


# ==================== OHLC ====================
def fetch_ohlc(symbol, resolution="D", limit=300):
    to_ts = int(time.time())
    step = 86400 if resolution == "D" else int(resolution) * 60
    from_ts = to_ts - step * limit

    url = f"{NOBITEX_BASE}/market/udf/history"
    params = {
        "symbol": symbol,
        "resolution": resolution,
        "from": from_ts,
        "to": to_ts,
    }
    try:
        r = requests.get(url, params=params, timeout=15)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"[{symbol}] خطا دریافت کندل: {e}")
        return None

    if data.get("s") != "ok":
        print(f"[{symbol}] پاسخ نامعتبر: {data}")
        return None

    try:
        df = pd.DataFrame({
            "timestamp": pd.to_datetime(data["t"], unit="s", utc=True),
            "open": data["o"],
            "high": data["h"],
            "low": data["l"],
            "close": data["c"],
            "volume": data["v"],
        })
        df.set_index("timestamp", inplace=True)
        return df.astype(float)
    except Exception as e:
        print(f"[{symbol}] خطا ساخت دیتافریم: {e}")
        return None


# ==================== UT Bot ====================
def ut_bot_signals(df, a=4.0, c=10):
    high = df["high"].values
    low = df["low"].values
    close = df["close"].values
    n = len(df)

    if n < c + 2:
        return None

    tr = np.maximum(high[1:] - low[1:],
                    np.maximum(np.abs(high[1:] - close[:-1]),
                               np.abs(low[1:] - close[:-1])))
    tr = np.concatenate([[high[0] - low[0]], tr])

    atr = np.zeros(n)
    atr[c - 1] = tr[:c].mean()
    for i in range(c, n):
        atr[i] = (atr[i - 1] * (c - 1) + tr[i]) / c

    nLoss = a * atr
    src = close

    trailing = np.zeros(n)
    trailing[0] = src[0] - nLoss[0]
    for i in range(1, n):
        prev = trailing[i - 1]
        if src[i] > prev and src[i - 1] > prev:
            trailing[i] = max(prev, src[i] - nLoss[i])
        elif src[i] < prev and src[i - 1] < prev:
            trailing[i] = min(prev, src[i] + nLoss[i])
        elif src[i] > prev:
            trailing[i] = src[i] - nLoss[i]
        else:
            trailing[i] = src[i] + nLoss[i]

    pos = np.zeros(n)
    for i in range(1, n):
        if src[i - 1] < trailing[i - 1] and src[i] > trailing[i - 1]:
            pos[i] = 1
        elif src[i - 1] > trailing[i - 1] and src[i] < trailing[i - 1]:
            pos[i] = -1
        else:
            pos[i] = pos[i - 1]

    buy = np.zeros(n, dtype=bool)
    sell = np.zeros(n, dtype=bool)
    for i in range(1, n):
        above = src[i] > trailing[i - 1] and src[i - 1] <= trailing[i - 1]
        below = trailing[i] > src[i] and trailing[i - 1] <= src[i - 1]
        buy[i] = (src[i] > trailing[i]) and above
        sell[i] = (src[i] < trailing[i]) and below

    df = df.copy()
    df["buy"] = buy
    df["sell"] = sell
    return df


# ==================== main ====================
def main():
    state = load_state()
    print("شروع پایش ۱۰ ارز برتر نوبیتکس...")
    print(f"پارامترها: Key={A_PARAM}, ATR={C_PARAM}, تایم‌فریم={RESOLUTION}")

    while True:
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] شروع دور جدید")

        for sym in TOP_SYMBOLS:
            try:
                df = fetch_ohlc(sym, RESOLUTION, LIMIT)
                if df is None or len(df) < C_PARAM + 2:
                    continue

                res = ut_bot_signals(df, A_PARAM, C_PARAM)
                if res is None:
                    continue

                last = res.iloc[-2]
                stime = str(last.name)
                price = last["close"]

                if last["buy"] and state.get(sym) != f"{stime}_buy":
                    send_telegram(
                        f"🟢 <b>سیگنال خرید</b>\n"
                        f"نماد: {sym}\n"
                        f"تایم‌فریم: روزانه\n"
                        f"قیمت: {price:.4f}\n"
                        f"زمان: {stime}\n"
                        f"Key={A_PARAM}, ATR={C_PARAM}"
                    )
                    state[sym] = f"{stime}_buy"

                elif last["sell"] and state.get(sym) != f"{stime}_sell":
                    send_telegram(
                        f"🔴 <b>سیگنال فروش</b>\n"
                        f"نماد: {sym}\n"
                        f"تایم‌فریم: روزانه\n"
                        f"قیمت: {price:.4f}\n"
                        f"زمان: {stime}\n"
                        f"Key={A_PARAM}, ATR={C_PARAM}"
                    )
                    state[sym] = f"{stime}_sell"

                time.sleep(SLEEP_BETWEEN)

            except Exception as e:
                print(f"[{sym}] خطا: {e}")

        save_state(state)
        print(f"دور کامل شد. خواب {SLEEP_BETWEEN_ROUNDS} ثانیه...")
        time.sleep(SLEEP_BETWEEN_ROUNDS)


if __name__ == "__main__":
    main()