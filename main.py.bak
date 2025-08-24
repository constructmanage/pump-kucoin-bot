import os
import time
import argparse
import ccxt
import pandas as pd
from datetime import datetime
from ta.trend import EMAIndicator, MACD
from ta.momentum import RSIIndicator

# Optional sentiment – safe no-op if not present
try:
    from sentiment_trigger import check_sentiment
except Exception:
    def check_sentiment():
        return None

from notifier import send_email
from config import (
    KUCOIN_API_KEY,
    KUCOIN_SECRET_KEY,
    KUCOIN_PASSPHRASE,
    SIMULATION_MODE,
    TRADE_AMOUNT_USDT,
    EMAIL_ADDRESS,
    TRADING_PAIR
)

LOG_DIR = os.path.expanduser("~/xrp-kucoin-bot/logs")
LOG_FILE = os.path.join(LOG_DIR, "xrp.txt")
os.makedirs(LOG_DIR, exist_ok=True)

class Position:
    def __init__(self, symbol, allocation_usdt):
        self.symbol = symbol
        self.allocation_usdt = allocation_usdt
        self.size = 0.0
        self.entry = None
        self.peak = None
        self.open_ts = None

    def open(self, price):
        self.entry = float(price)
        self.size = self.allocation_usdt / self.entry
        self.peak = self.entry
        self.open_ts = datetime.utcnow()
        return self.size

    def update_peak(self, price):
        if self.peak is None or price > self.peak:
            self.peak = price

    def unrealized_pnl_usdt(self, price):
        return (price - self.entry) * self.size

    def unrealized_pnl_pct(self, price):
        return (price / self.entry - 1.0) * 100.0

    def close(self, price):
        pnl_usdt = self.unrealized_pnl_usdt(price)
        pnl_pct = self.unrealized_pnl_pct(price)
        size = self.size
        entry = self.entry
        self.size = 0.0
        self.entry = None
        self.peak = None
        self.open_ts = None
        return size, entry, float(price), pnl_usdt, pnl_pct


def log_line(msg: str):
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts} UTC] {msg}"
    print(line)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def connect_kucoin():
    return ccxt.kucoin({
        'apiKey': KUCOIN_API_KEY,
        'secret': KUCOIN_SECRET_KEY,
        'password': KUCOIN_PASSPHRASE,
        'enableRateLimit': True
    })


def get_price(exchange, pair):
    t = exchange.fetch_ticker(pair)
    return float(t['last'])


def get_candles(exchange, pair, tf='1h', limit=200):
    data = exchange.fetch_ohlcv(pair, timeframe=tf, limit=limit)
    df = pd.DataFrame(data, columns=["timestamp","open","high","low","close","volume"])
    return df


def analyze_trend(df):
    df["ema_fast"] = EMAIndicator(close=df["close"], window=12).ema_indicator()
    df["ema_slow"] = EMAIndicator(close=df["close"], window=26).ema_indicator()
    macd_obj = MACD(close=df["close"], window_slow=26, window_fast=12, window_sign=9)
    df["macd"] = macd_obj.macd()
    df["macd_signal"] = macd_obj.macd_signal()
    df["rsi"] = RSIIndicator(close=df["close"], window=14).rsi()

    ema_fast = df["ema_fast"].iloc[-1]
    ema_slow = df["ema_slow"].iloc[-1]
    macd_val = df["macd"].iloc[-1]
    macd_sig = df["macd_signal"].iloc[-1]
    rsi = df["rsi"].iloc[-1]

    if (ema_fast > ema_slow) and (macd_val > macd_sig) and (rsi > 50):
        return "up"
    elif (ema_fast < ema_slow) and (macd_val < macd_sig) and (rsi < 50):
        return "down"
    else:
        return "neutral"


def maybe_buy(position, price, trend, allocation_usdt):
    if position.entry is not None:
        return False
    if trend == "up":
        position.allocation_usdt = allocation_usdt
        size = position.open(price)
        msg = f"SIM BUY {position.symbol}: price={price:.4f}, size={size:.4f} XRP, spend={allocation_usdt:.2f} USDT"
        log_line(msg)
        send_email("XRP Bot: Simulated BUY", msg, EMAIL_ADDRESS)
        return True
    return False


def maybe_sell(position, price, trailing_drop_pct=1.0, hard_stop_pct=1.0, min_profit_pct=1.5):
    if position.entry is None:
        return False

    position.update_peak(price)

    # Hard stop: sell if price <= entry * (1 - hard_stop_pct%)
    stop_level = position.entry * (1.0 - hard_stop_pct / 100.0)
    if price <= stop_level:
        size, entry, exit_price, pnl_usdt, pnl_pct = position.close(price)
        msg = (f"SIM SELL (STOP) {position.symbol}: exit={exit_price:.4f}, entry={entry:.4f}, "
               f"size={size:.4f} XRP, PnL={pnl_usdt:.2f} USDT ({pnl_pct:.2f}%)")
        log_line(msg)
        send_email("XRP Bot: Simulated SELL (Stop)", msg, EMAIL_ADDRESS)
        return True

    # Trailing stop: only active after min profit is reached
    gain_pct = (price / position.entry - 1.0) * 100.0
    if gain_pct >= min_profit_pct and position.peak:
        trail_level = position.peak * (1.0 - trailing_drop_pct / 100.0)
        if price <= trail_level:
            size, entry, exit_price, pnl_usdt, pnl_pct = position.close(price)
            msg = (f"SIM SELL (TRAIL) {position.symbol}: exit={exit_price:.4f}, entry={entry:.4f}, "
                   f"size={size:.4f} XRP, PnL={pnl_usdt:.2f} USDT ({pnl_pct:.2f}%)")
            log_line(msg)
            send_email("XRP Bot: Simulated SELL (Trail)", msg, EMAIL_ADDRESS)
            return True

    return False


def main(loop=True, interval_sec=60, pair=TRADING_PAIR, allocation_usdt=100.0,
         trailing_drop_pct=1.0, hard_stop_pct=1.0, min_profit_pct=1.5, shots=0):
    exchange = connect_kucoin()
    position = Position(pair, allocation_usdt)

    cycles_left = shots if shots and shots > 0 else None

    while True:
        try:
            price = get_price(exchange, pair)
            candles = get_candles(exchange, pair, tf="1h", limit=150)
            trend = analyze_trend(candles)

            log_line(f"INFO price={price:.4f} trend={trend} pos={'OPEN' if position.entry else 'FLAT'}")

            alert = check_sentiment()
            if alert:
                send_email("XRP Bot: Sentiment Alert", alert, EMAIL_ADDRESS)

            if position.entry is None:
                maybe_buy(position, price, trend, allocation_usdt)
            else:
                maybe_sell(position, price, trailing_drop_pct, hard_stop_pct, min_profit_pct)

        except Exception as e:
            log_line(f"ERROR {str(e)}")

        if cycles_left is not None:
            cycles_left -= 1
            if cycles_left <= 0:
                break

        if not loop and cycles_left is None:
            break

        time.sleep(interval_sec)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pair", default=TRADING_PAIR)
    p.add_argument("--loop", action="store_true", help="run forever")
    p.add_argument("--interval", type=int, default=60, help="seconds between cycles")
    p.add_argument("--allocation", type=float, default=100.0, help="USDT per trade in simulation")
    p.add_argument("--trail", type=float, default=1.0, help="trailing drop percent")
    p.add_argument("--stop", type=float, default=1.0, help="hard stop percent from entry")
    p.add_argument("--min-profit", type=float, default=1.5, help="min profit %% before trailing activates")
    p.add_argument("--shots", type=int, default=0, help="run N cycles then exit (overrides --loop)")
    args = p.parse_args()

    os.makedirs(LOG_DIR, exist_ok=True)
    if not os.path.exists(LOG_FILE):
        open(LOG_FILE, "a").close()

    main(loop=args.loop,
         interval_sec=args.interval,
         pair=args.pair,
         allocation_usdt=args.allocation,
         trailing_drop_pct=args.trail,
         hard_stop_pct=args.stop,
         min_profit_pct=args.min_profit,
         shots=args.shots)

