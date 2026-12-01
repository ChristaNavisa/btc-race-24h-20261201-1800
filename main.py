"""Dip-core trend bot for cbBTC/USDC, 1-minute bars.

Protocol: agent-fun/bars-replay/v1 (newline JSON on stdin/stdout).
Strategy, all causal (only bars already closed) and all integer math:
  - Slow trend only: the 60-bar EMA against the 240-bar EMA. One-minute
    bars are mostly noise (median move 2 bps) and fast crosses churn
    (36 EMA8/21 crosses on the dev window); slow crosses trade a few
    times and hold the core through shallow pullbacks.
  - Enter full when the fast EMA sits above the slow EMA; exit everything
    on a cross back, on a 5% stop under the entry close, on a 15% equity
    drawdown from the running peak, or after giving back 200 bps from
    the 30-bar high once 300 bps in profit.
  - One position only, full cash on entry, full quantity on exit.
No network, no wall clock, no files, no randomness: two runs on the
same bars send the same orders.
"""

import json
import sys

SYMBOL = "CBBTC"
SLIPPAGE_BPS = 100
STOP_BPS = 500
GAIN_BPS = 300
GIVEBACK_BPS = 200
DRAWDOWN_BPS = 1500
COOLDOWN_BARS = 30
HIGH_WINDOW = 30
FAST_PERIOD = 60
SLOW_PERIOD = 240


def ema_step(ema, close, period):
    """One integer EMA step: ema += (close - ema) * 2 // (period + 1)."""
    if ema is None:
        return close
    return ema + (close - ema) * 2 // (period + 1)


class Bot:
    def __init__(self, hello):
        self.hello = hello
        self.warmup_bars = hello.get("warmup_bars", 0)
        self.capital = int(hello["capital"]["quote_units"])
        self.quote_scale = int(hello["capital"]["quote_scale"])
        self.symbols = {s["symbol"]: s for s in hello["symbols"]}
        self.cash = self.capital
        self.equity = self.capital
        self.qty = 0
        self.closes = []
        self.ema_fast = None
        self.ema_slow = None
        self.prev_fast = None
        self.prev_slow = None
        self.entry_close = None
        self.peak_equity = self.capital
        self.last_sell_seq = -10 ** 9
        self.next_id = 1
        self.seq = -1

    def value(self, qty, price):
        """Quote units qty is worth at price (integer math)."""
        spec = self.symbols[SYMBOL]
        qty_scale = int(spec["qty_scale"])
        price_scale = int(spec["price_scale"])
        return qty * price * 10 ** self.quote_scale // 10 ** (qty_scale + price_scale)

    def high_recent(self, window):
        window = self.closes[-window:]
        top = window[0]
        for c in window:
            if c > top:
                top = c
        return top

    def apply_account(self, account):
        self.cash = int(account["cash_quote_units"])
        self.equity = int(account["equity_quote_units"])
        self.qty = 0
        for pos in account.get("positions", []):
            if pos["symbol"] == SYMBOL:
                self.qty = int(pos["qty"])
        if self.equity > self.peak_equity:
            self.peak_equity = self.equity

    def decide(self, seq):
        """Orders for this batch; [] for none. All decisions use only
        bars already closed (self.closes holds them)."""
        if seq < self.warmup_bars:
            return []
        if not self.closes:
            return []
        close = self.closes[-1]
        n = len(self.closes)
        if n < SLOW_PERIOD + 1:
            return []
        fast = self.ema_fast
        slow = self.ema_slow
        crossed_down = (
            self.prev_fast is not None
            and self.prev_fast >= self.prev_slow
            and fast < slow
        )
        high = self.high_recent(HIGH_WINDOW)
        cooled = seq - self.last_sell_seq >= COOLDOWN_BARS

        if self.qty == 0:
            if fast > slow and cooled:
                notional = self.cash
                if notional >= 1000000:
                    self.entry_close = close
                    cid = "b%d" % self.next_id
                    self.next_id += 1
                    return [{
                        "side": "buy",
                        "client_id": cid,
                        "symbol": SYMBOL,
                        "notional_quote_units": str(notional),
                        "max_slippage_bps": SLIPPAGE_BPS,
                    }]
            return []

        # Holding: exit rules.
        stop_hit = close * 10000 <= self.entry_close * (10000 - STOP_BPS)
        drawdown_hit = self.equity * 10000 <= self.peak_equity * (10000 - DRAWDOWN_BPS)
        gave_back = (
            close * 10000 >= self.entry_close * (10000 + GAIN_BPS)
            and close * 10000 <= high * (10000 - GIVEBACK_BPS)
        )
        cross_exit = crossed_down
        if stop_hit or drawdown_hit or gave_back or cross_exit:
            self.last_sell_seq = seq
            self.entry_close = None
            cid = "s%d" % self.next_id
            self.next_id += 1
            return [{
                "side": "sell",
                "client_id": cid,
                "symbol": SYMBOL,
                "qty": str(self.qty),
                "max_slippage_bps": SLIPPAGE_BPS,
            }]
        return []

    def on_batch(self, batch):
        self.seq = batch["seq"]
        for bar in batch.get("bars", []):
            if bar["symbol"] == SYMBOL:
                close = int(bar["c"])
                self.prev_fast = self.ema_fast
                self.prev_slow = self.ema_slow
                self.ema_fast = ema_step(self.ema_fast, close, FAST_PERIOD)
                self.ema_slow = ema_step(self.ema_slow, close, SLOW_PERIOD)
                self.closes.append(close)
        self.apply_account(batch["account"])
        # Re-mark equity with the latest close so the peak tracks marks.
        if self.qty and self.closes:
            marked = self.cash + self.value(self.qty, self.closes[-1])
            if marked > self.peak_equity:
                self.peak_equity = marked
        return self.decide(batch["seq"])


def main():
    inp = sys.stdin
    out = sys.stdout
    hello = None
    bot = None
    for line in inp:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            hello = msg
            bot = Bot(hello)
        elif kind == "batch":
            orders = bot.on_batch(msg)
            reply = json.dumps(
                {"type": "reply", "seq": msg["seq"], "orders": orders},
                separators=(",", ":"),
            )
            out.write(reply + "\n")
            out.flush()
        elif kind == "done":
            break


if __name__ == "__main__":
    main()
