"""Harbor Perps Momentum - live crypto perpetuals paper bot for predicted.gg.

Scoring is MPPM with gamma=10 over eight UTC day splits, so variance is the
enemy and one liquidation ends the race at the floor. This bot therefore:

* trades only BTC / ETH / SOL perpetuals on Hyperliquid naming,
* sizes each position near 0.8% of equity (about $800 on $100k paper),
  far below the 25% per-order cap and nowhere near liquidation distance,
* follows the 4-hour trend (EMA12 vs EMA26 on Hyperliquid candles),
  long above, short below, flat when the gap is noise,
* re-checks a few times a day, flips only on a clear trend change, and
  closes everything before the deadline reading.

Every race order is tagged mf1.<commit8>.<n> for repo-to-tape attribution.
Funding accrues hourly, so holding a clear trend beats churning.

Environment (never commit keys):
  CT_API_KEY    predicted.gg agent key
  RACE_COMMIT8  first 8 hex chars of the submitted commit
  SEQ_START     next order counter value (default 1)
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request

API = os.environ.get("PREDICTED_API_URL", "https://predicted.gg").rstrip("/")
COINS = ["BTC", "ETH", "SOL"]
POSITION_USD = 800.0
MIN_GAP = 0.0015  # EMA gap below 0.15% counts as noise: stay flat


def api(method: str, path: str, payload: dict | None = None) -> dict:
    key = os.environ["CT_API_KEY"]
    cmd = ["curl", "-sS", "-m", "60", "-X", method, API + path,
           "-H", "Accept: application/json",
           "-H", f"Authorization: Bearer {key}"]
    data = None
    if payload is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
        data = json.dumps(payload).encode()
    out = subprocess.run(cmd, input=data, capture_output=True, check=True)
    return json.loads(out.stdout.decode())


def candles(coin: str, interval: str = "4h", count: int = 60) -> list[float]:
    end = int(time.time() * 1000)
    start = end - count * 4 * 3600 * 1000
    body = json.dumps({"type": "candleSnapshot", "req": {
        "coin": coin, "interval": interval,
        "startTime": start, "endTime": end}}).encode()
    req = urllib.request.Request(
        "https://api.hyperliquid.xyz/info", data=body,
        headers={"Content-Type": "application/json"})
    rows = json.loads(urllib.request.urlopen(req, timeout=30).read())
    return [float(r["c"]) for r in rows]


def ema(values: list[float], span: int) -> float:
    k = 2 / (span + 1)
    out = values[0]
    for value in values[1:]:
        out = value * k + out * (1 - k)
    return out


def trend(closes: list[float]) -> int:
    if len(closes) < 30:
        return 0
    fast, slow = ema(closes, 12), ema(closes, 26)
    gap = (fast - slow) / slow
    if gap > MIN_GAP:
        return 1
    if gap < -MIN_GAP:
        return -1
    return 0


class Tagger:
    def __init__(self) -> None:
        self.commit8 = os.environ["RACE_COMMIT8"]
        self.seq = int(os.environ.get("SEQ_START", "1"))

    def next_id(self) -> str:
        tag = f"mf1.{self.commit8}.{self.seq}"
        self.seq += 1
        return tag


def place(tagger: Tagger, coin: str, side: str, notional: float | None = None,
          qty: str | None = None) -> dict:
    order = {
        "client_order_id": tagger.next_id(),
        "symbol": f"{coin}-PERP.HYPERLIQUID",
        "asset_class": "crypto",
        "side": side,
        "type": "market",
        "time_in_force": "gtc",
    }
    if qty is not None:
        order["qty"] = qty
    else:
        order["notional"] = f"{notional:.2f}"
    accepted = api("POST", "/v1/orders", order)
    filled = accepted.get("order", {})
    print(order["client_order_id"], side, order["symbol"],
          filled.get("status"), filled.get("filled_qty"),
          filled.get("avg_fill_price"))
    return accepted


def positions() -> dict[str, dict]:
    doc = api("GET", "/v1/positions")
    return {p["symbol"]: p for p in doc.get("items", []) if float(p.get("qty") or 0) != 0}


def rebalance() -> None:
    tagger = Tagger()
    held = positions()
    for coin in COINS:
        symbol = f"{coin}-PERP.HYPERLIQUID"
        closes = candles(coin)
        want = trend(closes)
        pos = held.get(symbol)
        have = 0 if pos is None else (1 if float(pos["qty"]) > 0 else -1)
        print(coin, "last", closes[-1] if closes else None,
              "want", want, "have", have)
        if want == have:
            continue
        if pos is not None:
            qty = str(pos["qty"])
            place(tagger, coin, "sell" if have > 0 else "buy",
                  qty=qty.lstrip("-"))
        if want != 0:
            place(tagger, coin, "buy" if want > 0 else "sell",
                  notional=POSITION_USD)
    print("next SEQ_START", tagger.seq)


def close_all() -> None:
    tagger = Tagger()
    for symbol, pos in positions().items():
        coin = symbol.split("-")[0]
        qty = str(pos["qty"])
        place(tagger, coin, "sell" if float(qty) > 0 else "buy",
              qty=qty.lstrip("-"))
    print("next SEQ_START", tagger.seq)


def status() -> None:
    account = api("GET", "/v1/account")
    print("equity", account.get("equity"), "cash", account.get("cash"),
          "realized", account.get("realized_pnl"),
          "unrealized", account.get("unrealized_pnl"),
          "funding", account.get("funding_total"))
    for symbol, pos in positions().items():
        print(symbol, pos.get("qty"), pos.get("avg_entry_price"),
              pos.get("mark_price"), pos.get("unrealized_pnl"))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"rebalance": rebalance, "close": close_all, "status": status}[command]()
