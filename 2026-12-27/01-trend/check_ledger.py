"""Offline accounting audit for the trend experiments. Standard library only."""
import json
from collections import Counter, defaultdict
from datetime import datetime
from math import ceil, floor, isclose, fsum
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'out'
M, H = 60000, 3600000


def ts(value):
    return int(datetime.fromisoformat(value + '+08:00').timestamp()) * 1000


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def near(a, b):
    assert isclose(a, b, rel_tol=1e-11, abs_tol=1e-7), (a, b)


def market(symbol, times, include_outside):
    """Rebuild the needed tape, mark and funding points from compact inputs."""
    mark, trade, rate = {}, {}, {}
    paths = list((ROOT / 'prior').rglob('*' + symbol + '*.json'))
    paths.append(ROOT / 'reserve' / (symbol + '.json'))
    if include_outside:
        paths.append(ROOT / 'outside' / (symbol + '.json'))
    for path in sorted(paths):
        data = read(path)
        if isinstance(data, list):
            for t, *r in data:
                if t in times:
                    trade[t] = r
            continue
        if 'start' in data:
            start = data['start']
        elif path.name.startswith('main-'):
            start = ts('2026-10-01T00:00')
        elif path.name.startswith('sep-'):
            start = ts('2026-09-01T00:00') - 8*H
        elif path.parent.name in ('aug', 'marks', 'tape'):
            start = ts('2026-08-01T00:00' if path.parent.name == 'aug' else '2026-07-01T00:00') - 8*H
        else:
            continue
        for key, result in [('m', mark), ('deals', trade)]:
            if key not in data:
                continue
            a = data[key]
            for t in times:
                index = (t - start) // M
                if 0 <= index < len(a):
                    if t in result:
                        for p, q in zip(result[t], a[index]):
                            near(p, q)
                    result[t] = a[index]
        for t, r in data.get('f', []):
            if t in rate and t-M in times:
                near(rate[t], r)
            rate[t] = r
    return mark, trade, rate


def events(row):
    return range((row['in']//(8*H)+1)*8*H, row['out']+1, 8*H)


def order(z, spec, market_data):
    s, d, q = z['s'], z['d'], z['q']
    n, m, why = z['n'], z['m'], z['reason']
    start, end, obs = z['in'], z['out'], z['observed']
    N, entry, maker = z['N'], z['entry'], z['maker']
    tick, step = spec[s]['tick'], spec[s]['step']
    mark, trade, rate = market_data[s]
    assert d in (-1, 1) and d*q > 0 and z['key'] == s+'_'+str(z['signal'])
    assert z['setup'] <= z['signal'] <= obs-M and obs <= start < end
    assert start-obs == (M if m == 'lag' or n in ('L','I','W','X') else 0)
    assert start%M == 0 and end%M in (0, M-1)
    near(N, abs(q)*entry)
    near(z['margin'], N/100)
    assert 0 < z['margin'] <= z['eq']*.05+1e-7
    near(abs(q), floor(z['eq']*.05*100/(entry*step)+1e-10)*step)
    assert spec[s]['min']-1e-10 <= abs(q) <= spec[s]['max']+1e-10
    near(z['goal'], max(4, .008*N))
    assert d*(entry-z['stop']) > 0 and d*(z['take']-entry) > 0
    near(z['markIn'], mark[start][0])
    t, k = (start, 0) if n == 'EB' else (obs-M, 3)
    near(z['checkMark'], mark[t][k])
    near(z['checkTrade'], trade[t][k])
    factor = 2 if m in ('double', 'stress', 'fixed') else 1
    fee, slip = factor*.0005, factor*.0006
    stop_slip = slip*(2 if m in ('stop', 'stress') else 1)
    if maker:
        r = trade[start]
        near(z['rawIn'], entry)
        assert d*(r[0]-entry) >= tick-1e-7 and r[4] > 0
        hurdle = max(tick, .0005*entry) if m in ('strict','stress') else tick
        assert d*(entry-r[2 if d>0 else 1])+1e-8 >= hurdle
        if n in ('W','X'):
            assert start-z['signal'] < 5*M
        if n == 'X':
            assert d*(mark[start-M][3]-mark[start-M][0]) > 0
    else:
        near(z['rawIn'], trade[start][0])
        near(entry, z['rawIn']*(1+d*slip))
        if n == 'I':
            limit = (floor if d>0 else ceil)(z['checkTrade']*(1+d*slip)/tick)*tick
            assert d*(entry-limit) <= 1e-8
    cashflow = {t: -q*mark[t-M][3]*rate[t] for t in events(z)}
    near(z['fund'], fsum(cashflow.values()))
    shift = z.get('shift')
    if shift:
        assert start < shift <= end
        near(z['fundAt'], fsum(v for t,v in cashflow.items() if t<=shift))
        outward = ceil if d>0 else floor
        old = outward(entry*(1+d*.0025)/tick)*tick
        near(z['old'], old)
        goal = old
        if n in ('P','PK'):
            sf, ss = (.0005,.0006) if m=='fixed' else (fee,stop_slip)
            paid = N*(.0002 if maker else .0005) if m=='fixed' else z['openFee']
            def result(px):
                fill = px*(1-d*ss)
                return (q*(fill-entry) - abs(q)*fill*sf - paid + z['fundAt'])/N*10000
            goal = z['newStop']
            near(result(goal), z['netFloor'])
            assert d*(goal-old) >= -1e-8 and result(goal) >= 10-1e-7
            near(goal/tick, round(goal/tick))
            assert abs(goal-old)<1e-8 or result(goal-d*tick) < 10+1e-7
        near(z['newStop'], goal)
    else:
        assert z['newStop'] is None
    stop = why in ('SL','MOVE')
    if stop:
        assert bool(shift) == (why == 'MOVE')
    if end%M:
        assert stop
        t = end+1-M
        hit = z['newStop'] if shift else z['stop']
        assert d*(mark[t][2 if d>0 else 1]-hit)<=0
        near(z['rawOut'], hit*trade[t][0]/mark[t][0])
        assert z['off'] == int(z['rawOut']<trade[t][2]-1e-8 or z['rawOut']>trade[t][1]+1e-8)
    elif why == 'END':
        near(z['rawOut'], trade[end-M][3])
    else:
        near(z['rawOut'], trade[end][0])
        if why == 'TP':
            assert z['net'] >= z['goal'] and d*(mark[end][0]-z['take'])>=0
        if stop:
            assert d*(mark[end][0]-(z['newStop'] if shift else z['stop']))<=0
    near(z['exit'], z['rawOut']*(1-d*(stop_slip if stop else slip)))
    near(z['openFee'], N*(.0002 if maker else .0005)*factor)
    near(z['fee'], z['openFee']+abs(q)*z['exit']*fee)
    near(z['gross'], q*(z['rawOut']-z['rawIn']))
    actual = q*(z['exit']-entry)
    near(z['slip'], z['gross']-actual)
    near(z['net'], actual-z['fee']+z['fund'])
    near(z['netBP'], z['net']/N*10000)


def main():
    assert __debug__, 'Run without -O'
    stats, rows, daily, lots = {}, defaultdict(list), {}, {}
    times = defaultdict(set)
    for path in sorted(OUT.glob('*-stats.json')):
        tag = path.name[:-11]
        def load(item):
            return read(OUT / (tag+'-'+item+'.json'))
        spec = load('spec')['lots']
        if lots:
            assert lots == spec
        lots = spec
        for r in read(path):
            assert r['id'] not in stats
            stats[r['id']] = r
        for z in load('orders'):
            rows[z['id']].append(z)
            a,b = z['in'],z['out']
            times[z['s']].update((a,a-M,z['observed']-M,b-b%M,b-b%M-M))
            times[z['s']].update(t-M for t in events(z))
        daily.update(load('days'))
    assert stats and rows.keys() <= stats.keys()
    markets = {s:market(s[:3], times[s], any(r['g']=='outside' for r in stats.values())) for s in lots}
    counts = Counter()
    for key, r in stats.items():
        a, seen, live = rows[key], set(), {}
        for z in sorted(a, key=lambda v:v['in']):
            assert z['key'] not in seen and (z['g'],z['n'],z['m']) == (r['g'],r['n'],r['m'])
            seen.add(z['key'])
            assert ts(r['start']) <= z['in'] < z['out'] <= ts(r['end'])
            live = {s:t for s,t in live.items() if t>z['in']}
            assert z['s'] not in live and len(live)<2
            live[z['s']] = z['out']
            try:
                order(z, lots, markets)
            except Exception:
                print('FAILED',key,z['key'],z['opened'])
                raise
            counts.update(orders=1, tp=int(z['reason']=='TP'), shifted=int(bool(z.get('shift'))), funding=len(events(z)))
        w = sum(z['net']>0 for z in a)
        assert len(a)==r['count'] and r['w']==w
        if a:
            near(r['wr'], w/len(a)*100)
            near(r['avg'], r['net']/len(a))
        else:
            assert r['wr'] is None and r['avg'] is None
        assert r['tp']==sum(z['reason']=='TP' for z in a)
        assert r['met']==sum(z['net']>=z['goal'] for z in a)
        assert r['off']==sum(z['off'] for z in a)
        for k in ('net','fee','fund','gross','slip'):
            near(r[k], fsum(z[k] for z in a))
        near(r['balance'], 100+r['net'])
        near(r['rebate'], r['balance']+.65*r['fee'])
        if r['m'] in ('base','double','stress'):
            near(r['net'], fsum(daily[key].values()))
    print('PASS ledger',len(stats),'cases',counts['orders'],'rows',counts['tp'],'TP',counts['shifted'],'shifts',counts['funding'],'settlements',len(daily),'daily sums')
    for g in ('dev','check','all','outside','hold','recent'):
        if g+'_EB_base' not in stats:
            continue
        def signatures(v):
            return {z['key']:(z['in'],z['out'],z['reason'],z['entry'],z['exit'],z['net']) for z in rows[g+'_'+v+'_base']}
        original, corrected = signatures('EB'), signatures('C')
        print('EB/C',g,len(original),len(corrected),'lost',len(original.keys()-corrected.keys()),'new',len(corrected.keys()-original.keys()),'changed',sum(original[k]!=corrected[k] for k in original.keys() & corrected.keys()))


if __name__ == '__main__':
    main()
