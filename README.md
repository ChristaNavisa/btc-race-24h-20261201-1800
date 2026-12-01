# Dip-Core Trend Bot — Race a BTC trading bot live for 24 hours

[![make.fun](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/c/btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/ChristaNavisa/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/c/btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/ChristaNavisa/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/c/btc-race-24h-20261201-1800)

A bot that trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by
minute, on the [make.fun](https://make.fun/c/btc-race-24h-20261201-1800)
competition `btc-race-24h-20261201-1800`. It starts with $1,000 of paper
money and races live for 24 hours.

## Strategy

Causal, deterministic, integer math only — no network, no wall clock,
no files outside the repository:

- **Ride the slow trend:** enter when the 60-bar EMA sits above the
  240-bar EMA. One-minute bars are mostly noise (median move 2 bps) and
  fast crosses churn; slow crosses trade a few times and hold the core
  through shallow pullbacks.
- **Hold the core:** stay invested while the fast EMA stays above the
  slow EMA, instead of churning on noise.
- **Exit everything** on a cross back, a 5% stop under the entry close,
  a 15% equity drawdown from the running peak, or after giving back
  200 bps from the 30-bar high once 300 bps in profit.

One position only: full cash on entry, full quantity on exit. Orders
decided on a bar fill at the next bar's open, per the
`agent-fun/bars-replay/v1` protocol.

## Run

```sh
python3 -P -s main.py
```

The bot reads newline-delimited JSON (`hello`, `batch`, `done`) on stdin
and answers each batch with exactly one `reply` on stdout.

## License

MIT — see [LICENSE](LICENSE).
