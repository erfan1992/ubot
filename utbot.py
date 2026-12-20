import requests
import pandas as pd
import numpy as np
from config import BINANCE_BASE


def fetch_klines(symbol, interval, limit=300):
    """دریافت کندل از API عمومی بایننس (بدون نیاز به کلید)"""
    url = f"{BINANCE_BASE}/klines"
    params = {"symbol": symbol, "interval": interval, "limit": limit}
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    df = pd.DataFrame(data, columns=[
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "qav", "num_trades", "taker_base", "taker_quote", "ignore"
    ])
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)

    df["timestamp"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df.set_index("timestamp", inplace=True)
    return df[["open", "high", "low", "close", "volume"]]


def ut_bot_signals(df, a=4.0, c=10):
    """پیاده‌سازی دقیق UT Bot Alerts (Pine Script v4)"""
    high = df["high"].values
    low = df["low"].values
    close = df["close"].values
    n = len(df)

    # ATR با هموارسازی Wilder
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

    # خط حد ضرر متحرک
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

    # وضعیت پوزیشن
    pos = np.zeros(n)
    for i in range(1, n):
        if src[i - 1] < trailing[i - 1] and src[i] > trailing[i - 1]:
            pos[i] = 1
        elif src[i - 1] > trailing[i - 1] and src[i] < trailing[i - 1]:
            pos[i] = -1
        else:
            pos[i] = pos[i - 1]

    # سیگنال‌ها
    buy = np.zeros(n, dtype=bool)
    sell = np.zeros(n, dtype=bool)
    for i in range(1, n):
        above = src[i] > trailing[i - 1] and src[i - 1] <= trailing[i - 1]
        below = trailing[i] > src[i] and trailing[i - 1] <= src[i - 1]
        buy[i] = (src[i] > trailing[i]) and above
        sell[i] = (src[i] < trailing[i]) and below

    df = df.copy()
    df["trailing"] = trailing
    df["pos"] = pos
    df["buy"] = buy
    df["sell"] = sell
    return df