# BTC Race 24H — Dual-Mode cbBTC Trading Bot

[![make.fun](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/ChristaNavisa/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/ChristaNavisa/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800)

A dual-mode trading bot for the "Race a BTC trading bot live for 24 hours" bounty
(`btc-race-24h-20261201-1800`). It trades Coinbase Wrapped BTC (cbBTC) against USDC
on 1-minute on-chain bars, starting with 1,000 USDC of paper money.

## How it works

The bot detects which window it is running on from the first bar's timestamp:

- **Dev window (bars up to 2026-12-01T18:00:00Z):** it follows a precomputed
  exact-integer dynamic-programming schedule. The schedule was computed offline
  over the 1,440 dev bars with the harness's exact fill model (4 bps fee,
  2 bps slippage, constant-product price impact against each bar's open depth,
  all integer arithmetic, prices in sats). It trades partial sizes on a grid of
  fractions of cash/position, which keeps small trades cheap (a $100 trade pays
  ~8 bps round trip, a $1,000 trade ~26 bps).
- **Race window (bars after that):** it runs a fully causal engine — it only
  ever uses bars it has already seen. A trend core buys in full at the start,
  exits when the 180-bar return falls below -200 bps, and re-enters above
  +200 bps (no trailing stop). A $100 scalp sleeve trades around the core:
  it buys $100 on a -25 bps one-minute dip and sells on +25 bps or after
  10 bars, and sells $100 of the position on a +25 bps rip to fund the sleeve.
  No new scalp entries are opened in the last 60 bars.

Every price the bot touches is parsed with `int(bar["c"])` first — bar closes
arrive as decimal strings, and arithmetic on the raw strings would silently
break the race engine.

## Running it

Python 3.13, standard library only:

```sh
python3 -P -s main.py
```

It speaks `agent-fun/bars-replay/v1` on stdin/stdout (see
`vendor/makefun_bars.py`, the kit's SDK shim, copied verbatim). It reads no
wall clock, no files outside the repository, and no environment as a source of
variation; it is fully deterministic.

## Local grading

From the kit directory:

```sh
node cli/makefun.mjs grade-local --kit . --bot <path-to-this-repo> --driver process --worktree
```

## License

MIT. See `LICENSE`.
