"""Bar-by-bar backtest on closed candles only. Entry at bar close (+slippage), SL/TP checked from the next bar.
If SL and TP are both touched in one bar, SL is assumed first (conservative). Results are in R multiples."""
import argparse
from bisect import bisect_right
from smc import evaluate
from data import history

H1, H4, D1 = 3_600_000, 14_400_000, 86_400_000
FEE, SLIP = 0.0004, 0.0002   # per side
MAX_BARS, COOL, WARM = 96, 12, 400

def run(h1, h4, d1):
    t4, td = [c.t for c in h4], [c.t for c in d1]
    trades, pos, cool = [], None, 0
    for i in range(WARM, len(h1)):
        b = h1[i]
        if pos:
            pos['bars'] += 1
            d, sl, tp = pos['d'], pos['sl'], pos['tp']
            hit = None
            if d == 1:
                if b.l <= sl: hit = ('SL', sl)
                elif b.h >= tp: hit = ('TP', tp)
            else:
                if b.h >= sl: hit = ('SL', sl)
                elif b.l <= tp: hit = ('TP', tp)
            if hit is None and pos['bars'] >= MAX_BARS: hit = ('TIME', b.c)
            if hit:
                px = hit[1]
                r = (px - pos['entry']) * d / pos['risk'] - FEE * (pos['entry'] + px) / pos['risk']
                trades.append({'side': 'long' if d == 1 else 'short', 'entry_t': pos['t'], 'exit_t': b.t,
                               'reason': hit[0], 'r': round(r, 3)})
                pos, cool = None, COOL
            continue
        if cool:
            cool -= 1
            continue
        n4 = bisect_right(t4, b.t + H1 - H4)     # HTF candles closed by this bar's close
        n1 = bisect_right(td, b.t + H1 - D1)
        s = evaluate(h1[i + 1 - WARM:i + 1], h4[max(0, n4 - 500):n4], d1[max(0, n1 - 300):n1])
        if s['state'] in ('long', 'short'):
            d = 1 if s['state'] == 'long' else -1
            entry = b.c * (1 + SLIP * d)
            risk = abs(entry - s['sl'])
            if risk > 0:
                pos = {'d': d, 'entry': entry, 'sl': s['sl'], 'tp': entry + d * 2 * risk,
                       'risk': risk, 'bars': 0, 't': b.t}
    return trades

def stats(tr):
    if not tr: return {'trades': 0}
    rs = [t['r'] for t in tr]
    wins = [r for r in rs if r > 0]
    losses = [-r for r in rs if r <= 0]
    eq = peak = dd = 0.0
    for r in rs:
        eq += r; peak = max(peak, eq); dd = max(dd, peak - eq)
    return {'trades': len(rs), 'win_rate_%': round(100 * len(wins) / len(rs), 1),
            'avg_R': round(sum(rs) / len(rs), 3), 'total_R': round(eq, 2),
            'max_drawdown_R': round(dd, 2),
            'profit_factor': round(sum(wins) / sum(losses), 2) if sum(losses) else None}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=365)
    a = ap.parse_args()
    h1 = history('1h', a.days * 24 + WARM + 50)
    h4 = history('4h', a.days * 6 + 200)
    d1 = history('1d', a.days + 60)
    print(stats(run(h1, h4, d1)))
