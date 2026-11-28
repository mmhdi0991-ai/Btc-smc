"""SMC engine: swing structure (BOS/CHoCH), order blocks, fair value gaps, signal rules.
Functions only read the candles they are given, so calling them on a prefix is lookahead-free."""
from collections import namedtuple
from typing import NamedTuple

K = 3            # bars on each side needed to confirm a swing
RR = 2.0         # reward : risk
SL_BUF = 0.001   # stop sits 0.1% beyond the zone

class Candle(NamedTuple):
    t: int       # open time, ms
    o: float
    h: float
    l: float
    c: float

Zone = namedtuple('Zone', 'lo hi dir kind')

def pivots(cs, k=K):
    out = []
    for i in range(k, len(cs) - k):
        nb = [cs[j] for j in range(i - k, i + k + 1) if j != i]
        if all(cs[i].h > x.h for x in nb): out.append((i, 'H', cs[i].h))
        if all(cs[i].l < x.l for x in nb): out.append((i, 'L', cs[i].l))
    return out

def structure(cs):
    """Returns (bias, events). bias: 1 bullish, -1 bearish, 0 undecided."""
    pv, ev, bias, sh, sl, pi = pivots(cs), [], 0, None, None, 0
    for i, c in enumerate(cs):
        while pi < len(pv) and pv[pi][0] + K <= i:      # swing is confirmed only after K bars
            _, typ, price = pv[pi]; pi += 1
            if typ == 'H': sh = price
            else: sl = price
        if sh is not None and c.c > sh:
            ev.append({'i': i, 'kind': 'CHoCH' if bias == -1 else 'BOS', 'dir': 1, 'level': sh})
            bias, sh = 1, None
        elif sl is not None and c.c < sl:
            ev.append({'i': i, 'kind': 'CHoCH' if bias == 1 else 'BOS', 'dir': -1, 'level': sl})
            bias, sl = -1, None
    return bias, ev

def order_block(cs, e):
    """Last candle against the impulse that produced event e."""
    for j in range(e['i'] - 1, max(-1, e['i'] - 31), -1):
        x = cs[j]
        if (x.c < x.o) if e['dir'] == 1 else (x.c > x.o):
            return Zone(x.l, x.h, e['dir'], 'OB')
    return None

def fvgs(cs):
    out = []
    for i in range(2, len(cs)):
        a, c = cs[i - 2], cs[i]
        if c.l > a.h: out.append(Zone(a.h, c.l, 1, 'FVG'))
        elif c.h < a.l: out.append(Zone(c.h, a.l, -1, 'FVG'))
    return out

def zones(cs):
    _, ev = structure(cs)
    z = [order_block(cs, ev[-1])] if ev else []
    return [q for q in z if q] + fvgs(cs)[-10:]

def evaluate(h1, h4, d1):
    """h1, h4, d1: closed candles, oldest first. Returns the signal state for the last H1 close."""
    p = h1[-1].c
    b1, b4, bh = structure(d1)[0], structure(h4)[0], structure(h1)[0]
    out = {'price': p, 'bias': {'D1': b1, 'H4': b4, 'H1': bh}, 'state': 'none',
           'entry': None, 'sl': None, 'tp': None, 'zone': None}
    d = b1 if b1 and b1 == b4 else 0
    if not d:
        out['reason'] = 'D1 and H4 disagree'
        return out
    hits = [z for z in zones(h1) if z.dir == d and z.lo <= p <= z.hi]
    if not hits:
        out['reason'] = 'price outside zones'
        return out
    z = hits[-1]
    sl = z.lo * (1 - SL_BUF) if d == 1 else z.hi * (1 + SL_BUF)
    risk = abs(p - sl)
    out.update(state='long' if d == 1 else 'short', entry=p, sl=sl, tp=p + d * RR * risk,
               zone=[z.lo, z.hi, z.kind], reason='ok')
    return out
