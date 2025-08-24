import os
from dotenv import load_dotenv
load_dotenv()

def _b(v, d=False): 
    return (str(v).strip().lower() in ("1","true","yes","y","on")) if v is not None else d
def _i(v, d=0):
    try: return int(v if v is not None else d)
    except: return d
def _f(v, d=0.0):
    try: return float(v if v is not None else d)
    except: return d

# --- KuCoin (ONLY from .env; no hardcoded defaults) ---
KUCOIN_API_KEY        = os.getenv("KUCOIN_API_KEY", "")
KUCOIN_API_SECRET     = os.getenv("KUCOIN_API_SECRET", "")
KUCOIN_API_PASSPHRASE = os.getenv("KUCOIN_API_PASSPHRASE", "")
KUCOIN_SANDBOX        = _b(os.getenv("KUCOIN_SANDBOX"), False)

# --- Email ---
FROM_EMAIL              = os.getenv("FROM_EMAIL", "")
FROM_EMAIL_APP_PASSWORD = os.getenv("FROM_EMAIL_APP_PASSWORD", "")
TO_EMAIL                = os.getenv("TO_EMAIL", "")

# --- Bot behaviour / strategy ---
SIMULATION              = _b(os.getenv("SIMULATION"), False)
INDICATORS              = [s.strip() for s in os.getenv("INDICATORS", "EMA,RSI,MACD").split(",") if s.strip()]
REPORT_INTERVAL_MIN     = _i(os.getenv("REPORT_INTERVAL_MIN"), 60)

# --- Trading params ---
SYMBOL            = os.getenv("SYMBOL", "XRP/USDT")
TRADE_AMOUNT_USDT = _f(os.getenv("TRADE_AMOUNT_USDT"), 25.0)
MAX_OPEN_TRADES   = _i(os.getenv("MAX_OPEN_TRADES"), 1)
TIMEFRAME         = os.getenv("TIMEFRAME", "1m")

# Indicator defaults
EMA_FAST        = _i(os.getenv("EMA_FAST"), 12)
EMA_SLOW        = _i(os.getenv("EMA_SLOW"), 26)
EMA_SIGNAL      = _i(os.getenv("EMA_SIGNAL"), 9)
RSI_PERIOD      = _i(os.getenv("RSI_PERIOD"), 14)
RSI_OVERBOUGHT  = _i(os.getenv("RSI_OVERBOUGHT"), 70)
RSI_OVERSOLD    = _i(os.getenv("RSI_OVERSOLD"), 30)

# --- Logging / headless ---
DISABLE_FLASK = _b(os.getenv("DISABLE_FLASK"), True)
LOG_DIR       = os.getenv("LOG_DIR", "./logs")

# --- Backward-compat aliases (old imports) ---
try: KUCOIN_SECRET_KEY
except NameError: KUCOIN_SECRET_KEY = KUCOIN_API_SECRET
try: KUCOIN_PASSPHRASE
except NameError: KUCOIN_PASSPHRASE = KUCOIN_API_PASSPHRASE
try: SIMULATION_MODE
except NameError: SIMULATION_MODE = SIMULATION
try: REPORT_INTERVAL_MINUTES
except NameError: REPORT_INTERVAL_MINUTES = REPORT_INTERVAL_MIN
try: LOG_DIRECTORY
except NameError: LOG_DIRECTORY = LOG_DIR
try: SANDBOX
except NameError: SANDBOX = KUCOIN_SANDBOX

# Symbol convenience
if "/" in SYMBOL:
    BASE, QUOTE = SYMBOL.split("/", 1)
else:
    BASE, QUOTE = SYMBOL, "USDT"

# --- Email compatibility aliases (older code imports) ---
try:
    EMAIL_ADDRESS
except NameError:
    EMAIL_ADDRESS = FROM_EMAIL

try:
    EMAIL_PASSWORD
except NameError:
    EMAIL_PASSWORD = FROM_EMAIL_APP_PASSWORD

try:
    TO_ADDRESS
except NameError:
    TO_ADDRESS = TO_EMAIL

# --- Extra compatibility aliases ---
# Email
try:
    EMAIL_ADDRESS
except NameError:
    EMAIL_ADDRESS = FROM_EMAIL
try:
    EMAIL_PASSWORD
except NameError:
    EMAIL_PASSWORD = FROM_EMAIL_APP_PASSWORD
try:
    TO_ADDRESS
except NameError:
    TO_ADDRESS = TO_EMAIL

# Trading pair naming
try:
    TRADING_PAIR
except NameError:
    TRADING_PAIR = SYMBOL
# Other common legacy names
try:
    PAIR
except NameError:
    PAIR = SYMBOL
try:
    TICKER
except NameError:
    TICKER = SYMBOL
# Base/quote fallbacks (already computed earlier)
try:
    BASE_SYMBOL
except NameError:
    BASE_SYMBOL = BASE
try:
    QUOTE_SYMBOL
except NameError:
    QUOTE_SYMBOL = QUOTE

# === Explicit exports required by main.py ===
KUCOIN_SECRET_KEY = KUCOIN_API_SECRET
KUCOIN_PASSPHRASE = KUCOIN_API_PASSPHRASE
SIMULATION_MODE   = SIMULATION
EMAIL_ADDRESS     = FROM_EMAIL
TRADING_PAIR      = SYMBOL
# (TRADE_AMOUNT_USDT already defined above)
