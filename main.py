import time
import logging
from config import (
    TOP_SYMBOLS, INTERVAL, A_PARAM, C_PARAM, LIMIT,
    SLEEP_BETWEEN_SYMBOLS, SLEEP_BETWEEN_ROUNDS,
)
from utbot import fetch_klines, ut_bot_signals
from notifier import send_telegram

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main():
    last_signals = {}
    logger.info(
        f"شروع پایش ۱۰ ارز برتر | تایم‌فریم: {INTERVAL} | Key={A_PARAM}, ATR={C_PARAM}"
    )

    while True:
        for symbol in TOP_SYMBOLS:
            try:
                df = fetch_klines(symbol, INTERVAL, LIMIT)
                result = ut_bot_signals(df, A_PARAM, C_PARAM)

                if len(result) < 2:
                    continue

                last_closed = result.iloc[-2]  # آخرین کندل بسته‌شده
                signal_time = last_closed.name
                price = last_closed["close"]

                if last_closed["buy"] and last_signals.get(symbol) != (signal_time, "buy"):
                    msg = (
                        f"🟢 <b>سیگنال خرید</b>\n"
                        f"نماد: {symbol}\n"
                        f"تایم‌فریم: {INTERVAL} (روزانه)\n"
                        f"قیمت: {price:.4f}\n"
                        f"زمان کندل: {signal_time}\n"
                        f"پارامتر: Key={A_PARAM}, ATR={C_PARAM}"
                    )
                    send_telegram(msg)
                    last_signals[symbol] = (signal_time, "buy")

                elif last_closed["sell"] and last_signals.get(symbol) != (signal_time, "sell"):
                    msg = (
                        f"🔴 <b>سیگنال فروش</b>\n"
                        f"نماد: {symbol}\n"
                        f"تایم‌فریم: {INTERVAL} (روزانه)\n"
                        f"قیمت: {price:.4f}\n"
                        f"زمان کندل: {signal_time}\n"
                        f"پارامتر: Key={A_PARAM}, ATR={C_PARAM}"
                    )
                    send_telegram(msg)
                    last_signals[symbol] = (signal_time, "sell")

                time.sleep(SLEEP_BETWEEN_SYMBOLS)

            except Exception as e:
                logger.error(f"{symbol}: {e}")

        logger.info("دور کامل شد. خواب ۱ ساعته...")
        time.sleep(SLEEP_BETWEEN_ROUNDS)


if __name__ == "__main__":
    main()