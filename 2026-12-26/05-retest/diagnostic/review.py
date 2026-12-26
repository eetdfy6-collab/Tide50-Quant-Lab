"""Offline audit of frozen trade exports. Takes no account, key or network input."""
import argparse
import collections
import csv
import hashlib
import io
from pathlib import Path
import statistics

HOME = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', nargs='?', type=Path, default=HOME / '../../Retest100/out')
parser.add_argument('--save', action='store_true', help='Create missing output files, never overwrite')
args = parser.parse_args()
hashes = {
    'continuous-orders': 'f07494ddf46ddea5ea73d459447b89fee7cc684276a2eeb85df8290f7d28f246',
    'fresh-orders': '21146ac54588de8bfba84b816307411cf322fcd789f1caee7d66ba0656d0f43c',
    'isolated-orders': '7b337483f524ce6f15105d89a66b8681221f0f050a23fbbcf6fcbe54d5d835c8',
    'continuous-stats': '4fdf26cb35e830da94fc9063ac902a5626595662bfc14fa06f228db65adc8b65',
    'fresh-stats': '217d82b299b3156539b92f5d95a3d2d889304844fc37e3e5846516ae0d0f4f03',
    'isolated-stats': 'ca7427fcea61b4e3a3723d5695433f3d7622f52b9031701f08876df1cf9dc8b8'
}
groups = {'continuous':'2025-11至2026-12-23上午10时','isolated':'2025-09至10','fresh':'2025-07至08'}

def read(base):
    raw = (args.source / (base+'.csv')).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == hashes[base], base
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline='')))

def save(name, header, rows):
    buf = io.StringIO(newline='')
    writer = csv.writer(buf)
    writer.writerow(header.split())
    for row in rows:
        assert len(row) == len(header.split()), (name,row)
        writer.writerow([round(v,7) if isinstance(v,float) else v for v in row])
    raw = buf.getvalue().encode('utf-8-sig')
    f = HOME/(name+'.csv')
    if not f.exists() and args.save:
        with f.open('xb') as stream:stream.write(raw)
    assert f.read_bytes()==raw, f
    print('PASS',name,len(rows),len(raw),hashlib.sha256(raw).hexdigest())

def check(x,y):
    assert abs(x-y)<1e-6, (x,y)

def sums(a,k):
    return sum(r[k] for r in a)

def to_trade(z):
    t = {k:float(z[k]) for k in 'q entry exit net gross fee slip fund before N ref mark'.split()}
    t.update({k:int(z[k]) for k in 'entryMs exitMs other d'.split()})
    t.update({k:z[k] for k in 's kind why signal entryTime exitTime origin'.split()})
    q=t['q']; d=t['d']
    assert q*d>0
    check(t['N'],abs(q)*t['entry'])
    check(t['fee'],abs(q)*(t['entry']+t['exit'])*.0005)
    check(t['net'],q*(t['exit']-t['entry'])-t['fee']+t['fund'])
    check(t['net'],t['gross']-t['fee']-t['slip']+t['fund'])
    raw_in=t['entry']/(1+d*.0006)
    raw_out=t['exit']/(1-d*.0006)
    check(t['gross'],q*(raw_out-raw_in))
    t['pair'] = t['s'][:3]+('多' if d>0 else '空')
    t['sl'] = int(t['why']=='SL')
    t['early'] = int(t['sl'] and t['exitMs']-t['entryMs']<=15*60*1000)
    t['win'] = int(t['net']>0)
    t['basis'] = 1e4*t['net']/t['N']
    t['mid'] = (1-t['mark']/t['ref'])*1e4*d
    t['tape'] = (1-raw_in/t['ref'])*1e4*d
    t['paid'] = (1-t['entry']*(1+d*.0005)/t['ref'])*1e4*d
    t['passed'] = int(t['paid']>=22)
    t['id'] = (t['s'],d,t['origin'],t['kind'])
    return t

def population(a):
    for t in a:
        # A position closed on this minute's open is absent before new entries.
        t0 = t['entryMs']
        older = [v for v in a if v['entryMs']<=t0<v['exitMs'] and
                 (v['entryMs']<t0 or v['other']<t['other'])]
        assert len(older)==t['other'] and all(v['s']!=t['s'] for v in older)
        t['same']=int(any(v['d']==t['d'] for v in older))
        t['occupancy']='同向' if t['same'] else '反向' if t['other'] else '单仓起步'

def summary(a):
    n=len(a)
    # wait has a different reference in A vs L. Exclude these prices in both.
    ordinary=[t for t in a if t['kind']!='wait']
    k=len(ordinary)
    return [n,sums(a,'win'),sums(a,'win')*100/n,sums(a,'early'),sums(a,'sl')-sums(a,'early'),
            sums(a,'sl'),sums(a,'same'),sums(a,'gross'),sums(a,'fee'),sums(a,'slip'),sums(a,'fund'),
            sums(a,'net'),sums(a,'net')/n,sums(a,'basis')/n,k]+(
           [sums(ordinary,'mid')/k,sums(ordinary,'tape')/k,sums(ordinary,'paid')/k,
            statistics.median(t['paid'] for t in ordinary),sums(ordinary,'passed'),
            100*sums(ordinary,'passed')/k] if k else ['']*6)

def classify(t,key):
    return {'账户':'全体','开仓路径':'BTC等反弹' if t['kind']=='wait' else '普通',
            '币种方向':t['pair'],'信号':t['kind'],'币种方向和信号':t['pair']+' '+t['kind'],
            '已有仓位':t['occupancy'],'普通开仓后保留22基点':'保留' if t['passed'] else '未保留',
            '普通开仓已有仓位':t['occupancy']}[key]

rows=[]; detail=[]; paths=[]
for g,label in groups.items():
    exported=read(g+'-orders')
    stats={r['key']:r for r in read(g+'-stats')}
    books={}
    for m in ('A','L'):
        key=g+'_all_'+m+'_5_6_1'
        a=[to_trade(r) for r in exported if r['key']==key]
        population(a)
        stat=stats[key]
        assert len(a)==int(stat['n']) and int(stat['lev'])==100
        for x,y in [('win','w'),('early','sl15'),('sl','sl'),('net','net'),('same','same'),
                    ('gross','gross'),('fee','fees'),('slip','slippage'),('fund','fund')]:
            check(sums(a,x),float(stat[y]))
        assert all((t['kind']=='wait')==(t['pair']=='BTC空') for t in a)
        assert m!='L' or all(t['mid']>=22-1e-6 for t in a if t['kind']!='wait')
        books[m]={t['id']:t for t in a}
        assert len(books[m])==len(a)
        for kind in ('账户','开仓路径','币种方向','信号','币种方向和信号','已有仓位',
                     '普通开仓后保留22基点','普通开仓已有仓位'):
            part=collections.defaultdict(list)
            for t in a:
                if kind.startswith('普通') and t['kind']=='wait':continue
                part[classify(t,kind)].append(t)
            for name,items in sorted(part.items()):
                rows.append([g,label,m,kind,name]+summary(items))
        for t in sorted(a,key=lambda z:(z['entryMs'],z['other'])):
            wait=t['kind']=='wait'
            detail.append([g,m,t['pair'],t['kind'],t['signal'],t['entryTime'],t['exitTime'],t['why'],t['early'],
                           t['occupancy'],'' if wait else t['ref'],t['mark'],t['entry']]+
                          (['']*4 if wait else [t['mid'],t['tape'],t['paid'],t['passed']])+
                          [t['N'],t['gross'],t['fee'],t['slip'],t['fund'],t['net'],t['basis']])
    for m,peer in [('L','A'),('A','L')]:
        for shared in (True,False):
            a=[t for k,t in books[m].items() if (k in books[peer])==shared and t['kind']!='wait']
            if not a:continue
            r=[g,label,m,'共同信号' if shared else '独有信号']+summary(a)
            paths.append(r)
            if shared and m=='L':
                avg=sum(t['paid']-books[peer][t['id']]['paid'] for t in a)/len(a)
                print('MATCH',g,len(a),'L-A entry advantage bp',round(avg,4))

measures='笔数 净胜 净胜率百分比 前15分钟硬止损 超15分钟硬止损 全部硬止损 已有同向仓 价格毛利U 手续费U 滑点U 净资金费U 净利U 每笔净利U 每笔净利基点均值 以下改善仅计普通单笔数 标记改善基点均值 滑点前成交改善基点均值 开仓成本后改善基点均值 开仓成本后改善基点中位数 开仓成本后改善至少22基点笔数 开仓成本后改善至少22基点占比百分比'
save('历史开仓分解','区间代号 北京时段 版本 分组 组名 '+measures,rows)
save('历史开仓配对','区间代号 北京时段 版本 普通信号归属 '+measures,paths)
save('历史开仓逐笔','区间代号 版本 币向 信号类型 信号时间 开仓 平仓 退出 15分钟内硬止损 已有仓位 信号标记价 开仓标记价 含滑点成交价 标记改善基点 滑点前成交改善基点 开仓成本后改善基点 开仓成本后改善至少22基点 名义价值U 价格毛利U 手续费U 滑点U 净资金费U 净利U 净利基点',detail)
print('PASS trade audit',len(detail),'trades, 6 reference files, 6 ledgers')
