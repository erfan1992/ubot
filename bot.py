import os
import requests
import pandas as pd
import numpy as np
import json

BINANCE_BASE = "https://api.binance.com/api/v3"
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

TOP_SYMBOLS = [
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
    "ADAUSDT", "DOGEUSDT", "AVAXUSDT", "LINKUSDT", "DOTUSDT",
]

INTERVAL = "1d"
A_PARAM = 4.0
C_PARAM = 10
LIMIT = 300
STATE_FILE = "last_signals.json"


def fetch_klines(symbol, interval, limit=300):
    url = f"{BINANCE_BASE}/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    r = requests.get(url, params=params, timeout=15)
    r.raise_for_status()
    data = r.json()
    df = pd.DataFrame(data, columns=[
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "qav", "num_trades", "taker_base", "taker_quote", "ignore"
    ])
    for c in ["open", "high", "low", "close", "volume"]:
        df[c] = df[c].astype(float)
    df["timestamp"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df.set_index("timestamp", inplace=True)
    return df[["open", "high", "low", "close", "volume"]]


def ut_bot_signals(df, a=4.0, c=10):
    high, low, close = df["high"].values, df["low"].values, df["close"].values
    n = len(df)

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


def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    params = {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "HTML"}
    r = requests.get(url, params=params, timeout=10)
    print("Telegram:", r.json().get("ok"))


def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE) as f:
            return json.load(f)
    return {}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


def main():
    state = load_state()

    for symbol in TOP_SYMBOLS:
        try:
            df = fetch_klines(symbol, INTERVAL, LIMIT)
            res = ut_bot_signals(df, A_PARAM, C_PARAM)
            last = res.iloc[-2]  # آخرین کندل بسته‌شده
            stime = str(last.name)
            price = last["close"]

            if last["buy"] and state.get(symbol) != f"{stime}_buy":
                send_telegram(
                    f"🟢 <b>سیگنال خرید</b>\nنماد: {symbol}\n"
                    f"تایم‌فریم: روزانه\nقیمت: {price:.4f}\nزمان: {stime}"
                )
                state[symbol] = f"{stime}_buy"

            elif last["sell"] and state.get(symbol) != f"{stime}_sell":
                send_telegram(
                    f"🔴 <b>سیگنال فروش</b>\nنماد: {symbol}\n"
                    f"تایم‌فریم: روزانه\nقیمت: {price:.4f}\nزمان: {stime}"
                )
                state[symbol] = f"{stime}_sell"

        except Exception as e:
            print(f"{symbol} error: {e}")

    save_state(state)


if __name__ == "__main__":
    main()