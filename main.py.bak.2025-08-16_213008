#!/usr/bin/env python3
# 5m momentum (with 15m confirm) + ATR trailing + break-even, single-position
import os, time, json
from datetime import datetime

def load_dotenv(p):
    try:
        for ln in open(p):
            ln=ln.strip()
            if not ln or ln.startswith("#") or "=" not in ln: continue
            k,v=ln.split("=",1); os.environ.setdefault(k.strip(), v.strip())
    except FileNotFoundError: pass

HERE=os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(HERE,".env"))

SYMBOL_ENV=os.environ.get("SYMBOL","XRP-USDT"); COIN=SYMBOL_ENV.split("-")[0].lower()
SYMBOL_CX=SYMBOL_ENV.replace("-","/"); FETCH_SYMBOL_CX=os.environ.get("FETCH_SYMBOL",SYMBOL_CX)
SIM=os.environ.get("SIMULATION","true").lower()=="true"; USDT=float(os.environ.get("TRADE_AMOUNT_USDT","100"))
POLL=int(os.environ.get("POLL_SECONDS","20"))

# 5m core
EMA_FAST=int(os.environ.get("EMA_FAST","10"))
EMA_SLOW=int(os.environ.get("EMA_SLOW","20"))
# 15m confirm
MTF_FAST=int(os.environ.get("MTF_FAST","10"))
MTF_SLOW=int(os.environ.get("MTF_SLOW","20"))
USE_MTF=os.environ.get("USE_MTF","true").lower()=="true"

# Risk/stop
ATR_LEN=int(os.environ.get("ATR_LEN","14"))
ATR_K=float(os.environ.get("ATR_K","1.0"))          # trail distance in ATR units
BE_ARM_PCT=float(os.environ.get("BE_ARM_PCT","0.003"))
TRAIL_ARM_PCT=float(os.environ.get("TRAIL_ARM_PCT","0.003"))
SL_PCT=float(os.environ.get("SL_PCT","0.010"))
MIN_HOLD=int(os.environ.get("MIN_HOLD_CANDLES","2"))
COOLDOWN_C=int(os.environ.get("REENTRY_COOLDOWN_CANDLES","1"))

LOG_DIR=os.path.join(HERE,"logs"); os.makedirs(LOG_DIR,exist_ok=True)
LOG_TXT=os.path.join(LOG_DIR,f"{COIN}.txt"); STATE=os.path.join(LOG_DIR,"position_state.json")

def log(msg):
    ts=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    line=f"[{ts}] {msg}"; print(line,flush=True)
    try: open(LOG_TXT,"a").write(line+"\n")
    except Exception: pass

from position_guard import PositionGuard
from trade_logger import TradeLogger
try:
    from pb_gate_min import PB as _PB
    PBG=_PB(log)
    log(f"Pullback gate {'ENABLED' if (PBG and PBG.use) else 'DISABLED'} depth={getattr(PBG,'depth',0)} reclaim={getattr(PBG,'recl',0)} timeout_c={getattr(PBG,'to_c',0)}")
except Exception as _e:
    PBG=None; log(f'Pullback gate init failed: {_e}')

try:
    from pb_gate_min import PB as _PB
    PBG=_PB(log)
except Exception:
    PBG=None
# --- SAFE DEFAULTS for optional exchange vars ---
try:
    data_exchange
except NameError:
    data_exchange = None
try:
    FETCH_SYMBOL_CX
except NameError:
    FETCH_SYMBOL_CX = None

# --- SAFE DEFAULTS for optional exchange vars ---
try:
    data_exchange
except NameError:
    data_exchange = None
try:
    FETCH_SYMBOL_CX
except NameError:
    FETCH_SYMBOL_CX = None
from regime_filter import h1_uptrend_ok
from regime_filter import h1_uptrend_ok
guard=PositionGuard(STATE); tlog=TradeLogger(coin=COIN, log_dir=LOG_DIR)

data_ex=None; ex=None
try:
    import ccxt
    data_ex=ccxt.kucoin(); data_ex.load_markets()
except Exception as e: log(f"Public client unavailable: {e}")
if not SIM:
    try:
        ex=ccxt.kucoin({"apiKey":os.environ.get("KUCOIN_API_KEY",""),
                        "secret":os.environ.get("KUCOIN_API_SECRET",""),
                        "password":os.environ.get("KUCOIN_API_PASSPHRASE",""),
                        "options":{"defaultType":"spot"}})
        ex.load_markets()
        if SYMBOL_CX not in ex.markets: raise RuntimeError(f"{SYMBOL_CX} not listed")
        log(f"Live ccxt ready for {SYMBOL_CX}")
    except Exception as e:
        log(f"Live init failed: {e}; SIM on"); SIM=True
_last_ts=None
def fetch_ohlcv(tf, limit=200):
    global _last_ts
    cli=data_ex or ex
    if cli:
        o=cli.fetch_ohlcv(FETCH_SYMBOL_CX if data_ex else SYMBOL_CX, timeframe=tf, limit=limit)
        last_closed=o[-2][0]
        if tf=="5m": _last_ts=last_closed
        return o[:-1], last_closed  # drop forming
    # fallback synthetic
    last_closed=(_last_ts+300000) if _last_ts else int(time.time()//300*300000)
    _last_ts=last_closed
    return [[0,0,0,0,1.0,0],[last_closed,0,0,0,1.0,0]], last_closed

def ema(vals,n):
    if not vals: return 0.0
    k=2.0/(n+1.0); e=vals[0]
    for v in vals[1:]: e=v*k+e*(1-k)
    return e

def atr(ohlcv,n):
    # ohlcv: [ts, o, h, l, c, v]
    if len(ohlcv)<n+1: return 0.0
    trs=[]
    prev_c=ohlcv[0][4]
    for ts,o,h,l,c,v in ohlcv[1:]:
        tr=max(h-l, abs(h-prev_c), abs(l-prev_c))
        trs.append(tr); prev_c=c
    return sum(trs[-n:])/float(n)

def round_amt(a):
    try:
        if ex:
            a=float(ex.amount_to_precision(SYMBOL_CX,a))
            mn=ex.markets[SYMBOL_CX].get("limits",{}).get("amount",{}).get("min")
            if mn and a<float(mn): a=float(mn)
            return a
    except Exception: pass
    return float(f"{a:.6f}")

def buy(usdt, px):
    qty=round_amt(usdt/px)
    if SIM or ex is None:
        log(f"SIM BUY ~{qty} @ ~{px} (USDT {usdt})"); return qty,px
    od=ex.create_market_buy_order(SYMBOL_CX, qty)
    return float(od.get("filled") or od.get("amount") or qty), float(od.get("average") or px)

def sell(qty, px):
    qty=round_amt(qty)
    if SIM or ex is None:
        log(f"SIM SELL ~{qty} @ ~{px}"); return qty,px
    od=ex.create_market_sell_order(SYMBOL_CX, qty)
    return float(od.get("filled") or od.get("amount") or qty), float(od.get("average") or px)

def load_state():
    try: return json.load(open(STATE))
    except Exception: return {"in_position":False,"qty":0.0,"avg_price":0.0}

def save_state(d):
    try: json.dump(d, open(STATE,"w"))
    except Exception: pass
def loop():
    log(f"=== START {COIN.upper()} | SIM={SIM} | 5m EMA {EMA_FAST}/{EMA_SLOW} + 15m EMA {MTF_FAST}/{MTF_SLOW} | ATR_K={ATR_K} ===")
    last_candle=None; cooldown_until=0
    st=load_state(); peak=st.get("peak", st.get("avg_price",0.0)); hold=st.get("hold_candles",0)

    while True:
        try:
            o5, ts5 = fetch_ohlcv("5m", limit=max(EMA_SLOW+40,80))
            if ts5 == last_candle: time.sleep(POLL); continue
            last_candle=ts5
            closes=[c[4] for c in o5]; close=closes[-1]
            fast=ema(closes[-(EMA_FAST+25):], EMA_FAST)
            slow=ema(closes[-(EMA_SLOW+25):], EMA_SLOW)
            atr5=atr(o5, ATR_LEN); trail_abs=max(1e-9, ATR_K*atr5)

            # 15m confirm
            ok_mtf=True
            if USE_MTF:
                o15,_=fetch_ohlcv("15m", limit=max(MTF_SLOW+20,60))
                c15=[c[4] for c in o15]
                f15=ema(c15[-(MTF_FAST+20):], MTF_FAST)
                s15=ema(c15[-(MTF_SLOW+20):], MTF_SLOW)
                ok_mtf = f15 > s15

            inpos=guard.in_position()
            # H1 regime filter
            try:
                use_h1 = os.environ.get("USE_H1_FILTER","false").lower()=="true"
                h1_len = int(os.environ.get("H1_SLOW","50"))
                h1_min = float(os.environ.get("H1_SLOPE_MIN","0.0"))
            except Exception:
                use_h1=False; h1_len=50; h1_min=0.0
            regime_ok = True
            if use_h1:
                cli = (locals().get("data_exchange") or exchange)
                sym = ((locals().get("FETCH_SYMBOL_CX") or SYMBOL_CX))
                regime_ok = h1_uptrend_ok(cli, sym, ema_len=h1_len, slope_min=h1_min)

            # H1 regime filter (only gates entry)
            try:
                use_h1 = os.environ.get("USE_H1_FILTER","false").lower()=="true"
                h1_len = int(os.environ.get("H1_SLOW","50"))
                h1_min = float(os.environ.get("H1_SLOPE_MIN","0.0"))
            except Exception:
                use_h1=False; h1_len=50; h1_min=0.0
            regime_ok = True
            if use_h1:
                cli = (locals().get("data_exchange") or exchange)
                sym = ((locals().get("FETCH_SYMBOL_CX") or SYMBOL_CX))
                regime_ok = h1_uptrend_ok(cli, sym, ema_len=h1_len, slope_min=h1_min)
                if not regime_ok:
                    log(f"H1 filter: slope<{h1_min} skipping buys this candle")
            if not inpos and regime_ok:
                if ts5 >= cooldown_until and fast>slow and close>slow and ok_mtf:
                    qty,px=buy(USDT, close)
                    guard.enter(qty=qty, avg_price=px); tlog.record_buy(qty=qty, price_usdt=px)
                    peak=px; hold=0
                    s=load_state(); s.update({"peak":peak,"hold_candles":0}); save_state(s)
                    log(f"BUY ts={ts5} qty={qty} price={px} fast={fast:.5f} slow={slow:.5f} mtf={ok_mtf}")
            else:
                s=load_state(); entry=s.get("avg_price",close); qty=s.get("qty",0.0)
                hold+=1
                if close>peak: peak=close
                s.update({"peak":peak,"hold_candles":hold}); save_state(s)

                chg=(close-entry)/entry
                armed = chg>=TRAIL_ARM_PCT
                be_armed = chg>=BE_ARM_PCT
                drawdn=(close-peak)/peak if peak else 0.0

                # dynamic trail: if armed and price < (peak - trail_abs), exit
                hit_trail = armed and (peak - close) >= trail_abs and hold>=MIN_HOLD
                hit_be = be_armed and close <= entry and hold>=MIN_HOLD
                hit_sl = chg <= -SL_PCT and hold>=1

                if hit_trail or hit_be or hit_sl:
                    q,px=sell(qty, close); tlog.record_sell(qty=q, price_usdt=px); guard.exit()
                    log(f"SELL ts={ts5} qty={q} price={px} chg={chg:.4%} peak={peak:.5f} trail_abs={trail_abs:.5f} reason={'TRAIL' if hit_trail else ('BE' if hit_be else 'SL')}")
                    cooldown_until = ts5 + COOLDOWN_C*300000
                    peak=0.0; hold=0; s=load_state(); s.update({"peak":0.0,"hold_candles":0}); save_state(s)

            time.sleep(POLL)
        except KeyboardInterrupt:
            log("Stop requested."); break
        except Exception as e:
            log(f"ERROR: {e}"); time.sleep(POLL)

if __name__=="__main__": loop()
