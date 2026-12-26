"""Offline refit from exported candidate features. No holdout or price inputs.

Use a grouped weighted QR fit, including the ridge penalty as synthetic rows.
CSV values have ten decimal places. Report maximum absolute discrepancies.
"""
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import json
from math import copysign, fsum, isfinite, log, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'out'
ZONE = timezone(timedelta(hours=8))
FIELDS = ('width room er peerER edgeN cross shift absShift logVol recovery '
          'spike sweep pressure peer5 peer15 atr side eth').split()


def check(test, detail):
    if not test:
        raise ValueError(detail)


def cn(ms):
    return datetime.fromtimestamp(ms / 1000, ZONE).strftime('%Y-%m-%d %H:%M')


def dot(a, b):
    return fsum(x*y for x, y in zip(a, b, strict=True))


def qr_fit(x, y, weights):
    # Minimize sum(w * residual**2) + 0.1 * sum(beta[1:]**2).
    n = len(x[0])
    cols = [[sqrt(w) * row[i] for row, w in zip(x, weights)] +
            [sqrt(.1) if i == j else 0. for j in range(1, n)]
            for i in range(n)]
    cols.append([v * sqrt(w) for v, w in zip(y, weights)] + [0.]*(n-1))
    # Householder QR on the augmented design, then back substitution.
    for i in range(n):
        v = cols[i][i:]
        v[0] += copysign(sqrt(dot(v, v)), v[0])
        norm = dot(v, v)
        check(norm > 0, 'singular matrix')
        for c in cols[i:]:
            scale = 2 * dot(c[i:], v) / norm
            c[i:] = [a - scale*b for a, b in zip(c[i:], v)]
    result = [0.] * n
    for i in reversed(range(n)):
        result[i] = (cols[-1][i] - fsum(cols[j][i] * result[j]
                     for j in range(i+1, n))) / cols[i][i]
    return result


def main():
    model = json.loads((ROOT / 'model.json').read_bytes())
    with (ROOT / 'history-signals.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    check(model['fields'] == FIELDS, 'unexpected model inputs')
    features, train, hourly, excluded = [], [], [], 0
    seen = set()
    for i, r in enumerate(rows):
        t, s = int(r['t']), r['s']
        check((s, t) not in seen and s in ('BTCUSDT', 'ETHUSDT'), (s, t))
        seen.add((s, t))
        check(cn(t) == r['date'] and r['date'][:4] in ('2025','2026'), r['date'])
        check(t % 300000 == 0 and float(r['ratio']) >= 1, (s, t, 'clock/volume'))
        values = [float(r[k]) for k in FIELDS]
        check(all(map(isfinite, values)), i)
        check(abs(log(float(r['ratio'])) - float(r['logVol'])) < 2e-9, i)
        check(abs(float(r['shift'])) == float(r['absShift']), i)
        check(float(r['eth']) == (s == 'ETHUSDT') and abs(float(r['side'])) == 1, i)
        features.append(values)
        present = [bool(r[k]) for k in ('bp','net','why','enter','exit')]
        check(all(present) or not any(present), (i, 'incomplete outcome'))
        if not all(present):
            continue
        start, end = int(r['enter']), int(r['exit'])
        check(t + 60000 <= start < t + 300000 and start < end, (i, 'time'))
        check(isfinite(float(r['bp'])) and float(r['net']) * float(r['bp']) >= 0, i)
        if cn(t)[:4] == '2025':
            if cn(end)[:4] != '2025' or r['why'] == 'END':
                excluded += 1
                continue
            train.append(i)
            hourly.append((s, cn(t)[:13]))
    counts = Counter(hourly)
    check((len(train), len(counts)) == (model['n'], model['hours']), 'fit sample')
    check(cn(max(int(rows[i]['exit']) for i in train)) == model['lastExit'], 'cutoff')
    weights = [1 / (len(counts) * counts[k]) for k in hourly]
    check(abs(fsum(weights) - 1.) < 1e-12, 'weights')
    columns = list(zip(*(features[i] for i in train)))
    means = [dot(col, weights) for col in columns]
    sd = [sqrt(dot(weights, [(x-m)**2 for x in col])) or 1.
          for col, m in zip(columns, means)]
    design = [[1.] + [max(-3., min(3., (v-m)/s)) for v, m, s in zip(row, means, sd)]
              for row in features]
    beta = qr_fit([design[i] for i in train], [float(rows[i]['bp']) for i in train], weights)
    scores = [dot(v, beta) for v in design]
    ordered = sorted(scores[i] for i in train)
    cuts = [ordered[len(train)*i//5] for i in range(1,5)]
    errors = {}
    for name, values, original, tol in (
        ('mean', means, model['mean'], 1e-9), ('sd', sd, model['sd'], 1e-9),
        ('beta', beta, model['beta'], 1e-7), ('cuts', cuts, model['cuts'], 1e-7),
        ('score', scores, [float(r['score']) for r in rows], 1e-7)
    ):
        err = max(abs(a-b) for a,b in zip(values, original, strict=True))
        check(err < tol, (name, err))
        errors[name] = err
    for i, (score, r) in enumerate(zip(scores, rows)):
        check(int(r['R']) == (score > 0), (i, 'selection'))
        check(int(r['rank']) == 1 + sum(score > c for c in cuts), (i, 'quintile'))
    print('MAX_ABS', ' '.join(f'{k}={v:.3g}' for k,v in errors.items()))
    print('PASS ridge QR', f'train={len(train)} symbol_hours={len(counts)}',
          f'cross_boundary_or_END_excluded={excluded} last_exit={model["lastExit"]}',
          f'predictions={len(rows)} gate_and_quintile_mismatches=0')


if __name__ == '__main__':
    main()
