"""Binance public klines (no API key). Set BINANCE_BASE to change the endpoint if one is blocked."""
import json, os, time, urllib.request
from smc import Candle

BASE = os.environ.get('BINANCE_BASE', 'https://data-api.binance.vision/api/v3/klines')
DUR = {'1h': 3_600_000, '4h': 14_400_000, '1d': 86_400_000}

def _get(iv, limit, end=None, symbol='BTCUSDT'):
    url = f'{BASE}?symbol={symbol}&interval={iv}&limit={limit}' + (f'&endTime={end}' if end else '')
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                rows = json.load(r)
            return [Candle(int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4])) for k in rows]
        except Exception:
            time.sleep(2 ** attempt)
    raise RuntimeError(f'Binance request failed: {url}')

def history(iv, n, symbol='BTCUSDT'):
    """Last n fully closed candles, oldest first. Paginates backwards when n > 1000."""
    rows, end = [], None
    while len(rows) < n:
        batch = _get(iv, min(1000, n - len(rows)), end, symbol)
        if not batch: break
        rows = batch + rows
        end = batch[0].t - 1
    now = time.time() * 1000
    uniq = {c.t: c for c in rows}
    return [uniq[t] for t in sorted(uniq) if t + DUR[iv] <= now]
