KUCOIN_API_KEY = "688d32bcdffe710001e6cf04"
KUCOIN_SECRET_KEY = "73d32b32-fedd-416a-bd87-ac4b898dfa72"
KUCOIN_PASSPHRASE = "XRP2025Secure!"

SIMULATION_MODE = True
TRADE_AMOUNT_USDT = 20
EMAIL_ADDRESS = "liam_white_87@yahoo.com.au"
TRADING_PAIR = "XRP/USDT"
sudo tee /etc/default/xrpbot >/dev/null <<'EOF'
# --- KuCoin API ---
# --- Bot runtime flags ---
# 0 = run forever. Use small number (e.g., 4) for a quick test, then set back to 0.
XRPBOT_SHOTS="0"
XRPBOT_INTERVAL="180"          # seconds between loops
XRPBOT_ALLOCATION="100"        # pretend USDT per simulated trade
XRPBOT_MIN_PROFIT="1.8"        # % profit target before trailing starts
XRPBOT_TRAIL="1.0"             # % trailing exit after profit taken
XRPBOT_STOP="1.0"              # % max loss allowed
XRPBOT_CHATTY="1"              # 1 = verbose logs/emails (your “chatty run”)

# --- Email/Gmail (already working for you) ---
EMAIL_ADDRESS="liam_white_87@yahoo.com.au"
EMAIL_FROM="xrpbot600@gmail.com"
EMAIL_APP_PASSWORD="saeg sclb lgmi yggp"
EOF
