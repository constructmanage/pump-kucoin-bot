from __future__ import annotations
import json, os, threading
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

_LOCKS = {}

def _get_lock(path: str):
    if path not in _LOCKS:
        _LOCKS[path] = threading.Lock()
    return _LOCKS[path]

# Format helpers
D = lambda x: Decimal(str(x))
TS = lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def _state_path(bot_dir: str) -> str:
    return os.path.join(bot_dir, "logs", "pnl_state.json")


def _load_state(bot_dir: str) -> dict:
    path = _state_path(bot_dir)
    if not os.path.exists(path):
        return {"cum_pnl_usdt": "0"}
    with open(path, "r") as f:
        try:
            s = json.load(f)
            if "cum_pnl_usdt" not in s:
                s["cum_pnl_usdt"] = "0"
            return s
        except Exception:
            return {"cum_pnl_usdt": "0"}


def _save_state(bot_dir: str, state: dict) -> None:
    path = _state_path(bot_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(state, f)


def _append(log_path: str, line: str) -> None:
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a") as f:
        f.write(line + "\n")


def log_buy(bot_dir: str, symbol: str, qty: float, price_usdt: float, spent_usdt: float, log_path: str | None = None):
    """
    Write a normalized BUY line. `bot_dir` is the bot folder (e.g. /home/ubuntu/xrp-kucoin-bot).
    If log_path is None, we default to <bot_dir>/logs/<symbol_base>.txt.
    """
    base = symbol.split("-")[0]
    if log_path is None:
        log_path = os.path.join(bot_dir, "logs", f"{base.lower()}.txt")
    with _get_lock(log_path):
        line = f"[{TS()}] BUY: {D(qty)} {base} @ {D(price_usdt)} USDT (Spent: {D(spent_usdt)} USDT)"
        _append(log_path, line)


def log_sell(bot_dir: str, symbol: str, qty: float, price_usdt: float, proceeds_usdt: float, log_path: str | None = None):
    """
    Write a normalized SELL line and update cumulative PnL. You must pass proceeds_usdt (what you received).
    We do not track position accounting here — just realized PnL per sell based on proceeds minus cost of *this* lot
    if you calculate it externally. If you don't have per-lot cost, pass proceeds and set cost to 0; PnL will just equal proceeds.
    """
    base = symbol.split("-")[0]
    if log_path is None:
        log_path = os.path.join(bot_dir, "logs", f"{base.lower()}.txt")

    state = _load_state(bot_dir)
    cum = D(state.get("cum_pnl_usdt", "0"))

    # The caller can optionally attach cost for this lot via env var LAST_TRADE_COST_USDT
    cost_env = os.environ.get("LAST_TRADE_COST_USDT", "0")
    cost_usdt = D(cost_env)
    pnl = D(proceeds_usdt) - cost_usdt
    cum = (cum + pnl).quantize(D("0.01"), rounding=ROUND_HALF_UP)

    state["cum_pnl_usdt"] = str(cum)
    _save_state(bot_dir, state)

    sign = "+" if pnl >= 0 else "-"
    with _get_lock(log_path):
        line = (
            f"[{TS()}] SELL: {D(qty)} {base} @ {D(price_usdt)} USDT (Proceeds: {D(proceeds_usdt)} USDT | "
            f"PnL: {sign}{abs(pnl):.2f} USDT | CumPnL: {cum} USDT)"
        )
        _append(log_path, line)
