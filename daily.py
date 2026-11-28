"""Run once a day: fetch closed candles, evaluate the rules, write docs/signal.json."""
import datetime, json, os
from data import history
from smc import evaluate

def main():
    h1, h4, d1 = history('1h', 400), history('4h', 500), history('1d', 300)
    s = evaluate(h1, h4, d1)
    s.update(symbol='BTCUSDT', last_candle=h1[-1].t,
             generated_at=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%MZ'))
    os.makedirs('docs', exist_ok=True)
    with open('docs/signal.json', 'w', encoding='utf-8') as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
    if s['state'] != 'none':
        with open('docs/history.jsonl', 'a', encoding='utf-8') as f:
            f.write(json.dumps(s, ensure_ascii=False) + '\n')
    print(s['state'], s['reason'], s['price'])

if __name__ == '__main__':
    main()
