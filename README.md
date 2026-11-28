# BTC SMC signal engine

- `smc.py`: structure (BOS/CHoCH), order blocks, FVG, signal rules (RR 1:2)
- `data.py`: Binance public klines, no API key
- `daily.py`: writes `docs/signal.json` (and `docs/history.jsonl` on signals)
- `backtest.py`: `python backtest.py --days 365` prints win rate, avg R, drawdown, profit factor
- `tests/test_smoke.py`: offline checks on synthetic data

Run locally: `python tests/test_smoke.py`, then `python daily.py`.
Daily automation: `.github/workflows/daily.yml` runs at 00:15 UTC and commits `docs/`.
If Binance is blocked from your location, set `BINANCE_BASE` to another endpoint.
