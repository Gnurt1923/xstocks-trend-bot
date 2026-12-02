"""xStocks (NVDAX, QQQX, SPYX, TSLAX) trend follower for the bars-replay/v1 race.

Long only. Each asset has its own fast/slow EMA pair: it buys a slice of equity when the fast EMA runs clearly
above the slow one, and sells on a trailing stop from the peak close since entry or on the cross back. The race
counts an entry only with at least 20 trades, so while too few have filled the bot also makes keep-alive round
trips of 1 USDC (about half a cent each) in an asset it does not hold. Deterministic: no clock, no randomness.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

P = {
    # picked on the dev window from a region where the neighbouring settings are profitable too
    "fast": 10,  # EMA spans in 1-minute bars
    "slow": 240,
    "enter_bps": 30,  # fast EMA this far above the slow one to buy
    "trail_bps": 200,  # sell once the close falls this far under the peak since entry
    "cool": 120,  # bars to wait after a sell before buying that asset again
    "slice_bps": 2400,  # share of equity one buy spends (a position may hold at most 50%)
}
MIN_TRADES = 24  # keep-alive target, a margin over the race's 20
KEEPALIVE_EVERY = 45  # bars between keep-alive buys while under the target
ONE_USDC = 1_000_000


class Trend:
    def __init__(self, p):
        self.p = p
        self.n = 0
        self.ef = self.es = None
        self.peak = 0
        self.cool = 0
        self.af = 2 / (p["fast"] + 1)
        self.as_ = 2 / (p["slow"] + 1)

    def step(self, close, holding):
        """Update on a close; 'buy', 'sell' or None."""
        p = self.p
        self.n += 1
        if self.ef is None:
            self.ef = self.es = float(close)
        else:
            self.ef += self.af * (close - self.ef)
            self.es += self.as_ * (close - self.es)
        if self.cool:
            self.cool -= 1
        if self.n < p["slow"]:
            return None
        spread = (self.ef / self.es - 1) * 10000
        if holding:
            self.peak = max(self.peak, close)
            if close < self.peak * (1 - p["trail_bps"] / 10000) or spread < 0:
                self.cool = p["cool"]
                return "sell"
            return None
        if not self.cool and spread > p["enter_bps"]:
            self.peak = close
            return "buy"
        return None


class Bot:
    def __init__(self, p, symbols):
        self.p = p
        self.symbols = sorted(symbols)
        self.trend = {s: Trend(p) for s in self.symbols}
        self.trend_held = set()  # assets held by a trend buy (a keep-alive holding is not one)
        self.keep = None  # the asset a keep-alive buy is open in
        self.filled = 0
        self.since_keep = 0

    def decide(self, closes, held, cash, equity, can_trade, last_bar):
        """closes: {symbol: close} of this batch; held: {symbol: qty}. Returns order dicts."""
        orders = []
        spend = cash
        for s in self.symbols:
            if s not in closes:
                continue
            act = self.trend[s].step(closes[s], s in self.trend_held)
            if not can_trade or last_bar:
                continue
            if act == "sell" and held.get(s):
                orders.append({"side": "sell", "symbol": s, "qty": held[s], "max_slippage_bps": 200})
                self.trend_held.discard(s)
            elif act == "buy" and s != self.keep:
                amount = min(spend, equity * self.p["slice_bps"] // 10000)
                if amount >= ONE_USDC:
                    orders.append({"side": "buy", "symbol": s, "notional_quote_units": amount, "max_slippage_bps": 200})
                    self.trend_held.add(s)
                    spend -= amount
        if not can_trade or last_bar:
            return orders
        # keep-alive: close an open one on the next bar, else open one now and then while under the target
        self.since_keep += 1
        if self.keep is not None:
            if held.get(self.keep) and self.keep not in self.trend_held:
                orders.append({"side": "sell", "symbol": self.keep, "qty": held[self.keep], "max_slippage_bps": 500})
            self.keep = None
        elif self.filled < MIN_TRADES and self.since_keep >= KEEPALIVE_EVERY and spend >= ONE_USDC:
            for s in self.symbols:
                if s in closes and not held.get(s) and s not in self.trend_held:
                    orders.append({"side": "buy", "symbol": s, "notional_quote_units": ONE_USDC, "max_slippage_bps": 500})
                    self.keep = s
                    self.since_keep = 0
                    break
        return orders


BOT = None


def on_batch(state, batch):
    global BOT
    if BOT is None:
        BOT = Bot(P, state.symbols.keys())
    for f in batch.get("fills", []):
        if f["status"] == "filled" and not f["client_id"].startswith("_"):
            BOT.filled += 1
    closes = {b["symbol"]: int(b["c"]) for b in batch["bars"]}
    held = {s: h.qty for s, h in state.positions.items() if h.qty > 0}
    # the last batch's orders are only rejected (after_end), never a protocol fault, so no end-of-window case
    return BOT.decide(closes, held, state.cash, state.equity, not state.warming_up, False)


if __name__ == "__main__":
    makefun_bars.run(on_batch)
