import ccxt
import time
import pandas as pd
from ta.trend import EMAIndicator, MACD
from ta.momentum import RSIIndicator
from notifier import send_email
from sentiment_trigger import check_sentiment
from config import (
    KUCOIN_API_KEY,
    KUCOIN_SECRET_KEY,
    KUCOIN_PASSPHRASE,
    SIMULATION_MODE,
    TRADE_AMOUNT_USDT,
    EMAIL_ADDRESS,
    TRADING_PAIR
)

exchange = ccxt.kucoin({
    'apiKey': KUCOIN_API_KEY,
    'secret': KUCOIN_SECRET_KEY,
    'password': KUCOIN_PASSPHRASE,
    'enableRateLimit': True
})

price_history = []

def get_price():
    ticker = exchange.fetch_ticker(TRADING_PAIR)
    return ticker['last']

def get_candles():
    candles = exchange.fetch_ohlcv(TRADING_PAIR, timeframe='1h', limit=100)
    df = pd.DataFrame(candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    return df

def analyze_trend(df):
    df['ema'] = EMAIndicator(df['close'], window=10).ema_indicator()
    df['rsi'] = RSIIndicator(df['close'], window=14).rsi()
    macd = MACD(df['close'])
    df['macd'] = macd.macd()
    df['macd_signal'] = macd.macd_signal()

    if df['macd'].iloc[-1] > df['macd_signal'].iloc[-1] and df['rsi'].iloc[-1] > 50:
        return "up"
    elif df['macd'].iloc[-1] < df['macd_signal'].iloc[-1] and df['rsi'].iloc[-1] < 50:
        return "down"
    else:
        return "neutral"

def simulate_trade(action, price):
    send_email(f"XRP Bot: Simulated {action.upper()}", f"{action.upper()} at {price}", EMAIL_ADDRESS)
    with open("/home/Whitenight/crypto_dashboard/logs/xrp.txt", "a") as log:
        log.write(f"{action.upper()} at {price}\n")

def run_bot():
    try:
        current_price = get_price()
        price_history.append(current_price)
        if len(price_history) > 6:
            price_history.pop(0)

        candles = get_candles()
        trend = analyze_trend(candles)
        print(f"[INFO] Current price: ${current_price:.4f} | Trend: {trend}")

        if trend == "up":
            simulate_trade("buy", current_price)
        elif trend == "down":
            simulate_trade("sell", current_price)

        sentiment_alert = check_sentiment()
        if sentiment_alert:
            send_email("XRP Bot: Sentiment Alert", sentiment_alert, EMAIL_ADDRESS)

    except Exception as e:
        print(f"[ERROR] {e}")

run_bot()
