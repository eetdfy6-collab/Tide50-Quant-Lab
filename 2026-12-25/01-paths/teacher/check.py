"""Offline attribution for the saved plan and strategy ledgers. Python 3.10+.
Run without arguments to validate; --build to create new output files.
"""
import csv, hashlib, io, sys, statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent/'inputs'/'plans'
def sha(b): return hashlib.sha256(b).hexdigest()
srcfiles = {}
def read(name):
    b=(SRC/name).read_bytes()
    srcfiles[name]=sha(b)
    return b.decode('utf-8-sig')
def table(name):
    rows=list(csv.reader(io.StringIO(read('outputs/'+name+'.csv'))))
    assert all(len(r)==len(rows[0]) for r in rows)
    return rows[1:]
def same(a,b): assert abs(float(a)-float(b))<2e-5,(a,b)
def pack(rows):
    f=io.StringIO()
    csv.writer(f,lineterminator='\n').writerows(rows)
    return ('\ufeff'+f.getvalue()).encode()
def save(name,body):
    if isinstance(body,str):body=body.encode('utf8')
    p=HERE/name
    if '--build' in sys.argv and not p.exists():
        with p.open('xb') as f:f.write(body)
    b=p.read_bytes()
    assert b==body
    print(name,len(b),sha(b))

read('方案.md')
read('补充检验.md')
assert 'wait={bar,v,armed:t,line:v.close*1.008}' in read('monthfxg/bitget-fees.mjs')
orig=table('BTC空单逐份路径')
grp=table('BTC空单分组')
plan={}
for label in ('原中点','平移0.8%','市价'):
    rows=[v for v in orig if v[:3]==[label,'12','1']]
    summary=next(v for v in grp if v[:6]==[label,'12','1','固定','1','否'])
    assert len(rows)==len({r[3] for r in rows})==32 and sum(bool(r[8]) for r in rows)==int(summary[6])
    vals=[float(r[16]) for r in rows if r[17]=='纳入']
    same(sum(vals)+100,summary[19])
    same(sum(float(r[16]) for r in rows),summary[9])
    plan[label]=f'{int(summary[6])} / 32|{len(vals)}|{sum(x>0 for x in vals)}|{sum(vals):+.2f}'

base=table('两币模拟逐笔')
checks=table('两币移植实验')
pairfiles=[['时期','执行','触发信号','直接入场净额U','反弹入场净额U','差值U','直接开仓时间','反弹开仓时间']]
pairreport=[]
for flag in ('False','True'):
    for seg,term in [('all','全程'),('before','录屏前'),('during','录屏月'),('after','录屏后')]:
        groups=[]
        for wait in ('False','True'):
            rows=[r for r in base if r[:4]==[wait,flag,'1',seg]]
            key=('原研究版' if wait=='False' else '等待反弹')+('＋回吐退出' if flag=='True' else '')
            chk=next(v for v in checks if v[:3]==[key,'1',term])
            same(sum(float(r[16]) for r in rows)+100,chk[10])
            btc=[r for r in rows if r[7:9]==['BTCUSDT','空']]
            g={r[4]:r for r in btc}
            assert len(g)==len(btc)==int(chk[15])
            same(sum(float(r[16]) for r in btc),chk[16])
            groups.append(g)
        z,w=groups
        mode='加回吐止盈' if flag=='True' else '常规退出'
        for sig in sorted(z.keys()|w.keys()):
            a,b=z.get(sig),w.get(sig)
            pairfiles.append([term,mode,sig,a[16] if a else '',b[16] if b else '',round((float(b[16]) if b else 0)-(float(a[16]) if a else 0),8),a[5] if a else '',b[5] if b else ''])
        matched=z.keys()&w.keys()
        val=lambda g,keys:sum(float(g[k][16]) for k in sorted(keys))
        pairreport.append(f'|{term}·{mode}|{len(z)} / {len(w)}|{len(matched)}|{val(z,matched):+.2f} / {val(w,matched):+.2f}|{val(z,z.keys()-matched):+.2f} / {val(w,w.keys()-matched):+.2f}|{val(z,z):+.2f} / {val(w,w):+.2f}|')
save('matched.csv',pack(pairfiles))

detail=table('BG_fee_trades')
scen=table('BG_fee_scenarios')
assert len(detail)==425
focus=[['时期','滑点倍数','期末返佣比例','单数','胜单','净额U','最佳平仓日','该日净额U','不含最佳平仓日U','不含最佳一单U','不含最佳三单U','不含BTC空单U','主动止盈笔数','其中低于保证金80%笔数']]
parts=[['时期','滑点倍数','拆分依据','组别','单数','净胜0','净胜60','净胜65','净额0U','净额60U','净额65U']]
lines=[];sides=[];windows=[]
for label in ('五个完整月','全段连续','录屏期自研策略'):
    for k in ('1','2'):
        rows=[r for r in detail if r[0]==label and r[3]==k]
        s=next(r for r in scen if r[0]==label and r[3]==k)
        assert len(rows)==int(s[4]) and all(r[:4]==s[:4] for r in rows)
        for r in rows:
            eq,mg,n,entry,exit,fee,slip,fund,net=map(float,r[9:18])
            assert 0<mg<=eq*.05+1e-7
            same(n,mg*100)
            same(.0006*n*(1+exit/entry),fee)
            same(n*(exit/entry-1)*(1 if r[5]=='多' else -1)-fee+fund,net)
            same(net+fee*.6,r[19]);same(net+fee*.65,r[21])
        net3=lambda v:[round(sum(float(r[i]) for r in v),8) for i in (17,19,21)]
        allnet=net3(rows)
        for name,f in [('平仓月',lambda r:r[7][:7]),('币种及方向',lambda r:r[4][:3]+r[5]),('方向',lambda r:r[5]),('退出原因',lambda r:r[8])]:
            for tag in sorted(set(map(f,rows))):
                g=[r for r in rows if f(r)==tag]
                v=net3(g)
                parts.append([label,k,name,tag,len(g),*[sum(float(r[i])>0 for r in g) for i in (17,19,21)],*v])
                if k=='1' and label=='五个完整月' and name=='币种及方向':
                    sides.append(f'|{tag}|{len(g)}|{v[0]:+.2f}|{v[1]:+.2f}|{v[2]:+.2f}|')
        for j,(rate,ix) in enumerate([(0,17),(60,19),(65,21)]):
            same(allnet[j]+100,s[12+2*j])
            ranked=sorted([float(r[ix]) for r in rows],reverse=True)
            by=defaultdict(float)
            for r in rows:by[r[7][:10]]+=float(r[ix])
            best=max(by,key=by.get)
            tp=[r for r in rows if r[8] in ('TP','EARLY')]
            minus=allnet[j]-by[best]
            focus.append([label,k,rate,len(rows),sum(p>0 for p in ranked),allnet[j],best,round(by[best],8),round(minus,8),round(sum(ranked[1:]),8),round(sum(ranked[3:]),8),net3([r for r in rows if r[4:6]!=['BTCUSDT','空']])[j],len(tp),sum(float(r[ix])<.8*float(r[10]) for r in tp)])
            if rate==65:
                lines.append(f'|{label}·{k}×|{len(rows)}|{allnet[0]:+.2f}|{allnet[1]:+.2f}|{allnet[2]:+.2f}|{best[5:]}|{minus:+.2f}|{sum(ranked[3:]):+.2f}|')
for k in ('1','2'):
    wins=[r for r in scen if r[0]=='滚动31天' and r[3]==k]
    assert len(wins)==145
    windows.append(f'|{k}×|'+ '|'.join(str(sum(float(r[i])>100 for r in wins)) for i in (12,14,16))+f'|{max(int(r[4]) for r in wins)}|{min(float(r[16]) for r in wins):.2f}|{st.median(float(r[16]) for r in wins):.2f}|')
save('concentration.csv',pack(focus));save('attribution.csv',pack(parts))
save('source.sha256',''.join(f'{v}  {k}\n' for k,v in srcfiles.items()))
def valset(n):
    return next(r for r in focus[1:] if r[:3]==n)
early=valset(['五个完整月','1',65])
allv=valset(['全段连续','1',65])
late=allv[5]-early[5]
tp=[r for r in detail if r[0]=='全段连续' and r[3]=='1' and r[8] in ('TP','EARLY')]
best=early[7]
assert len(tp)==46 and min(float(r[17])/float(r[10]) for r in tp)>=.8
assert len(windows)==2 and len(scen)==296
assert sum(v[13] for v in focus[1:] if v[0]=='五个完整月')==0
assert len(pairfiles)==133 and len(focus)==19
report=[
'# 戊辰思路复核 · 反弹入场的收益来自哪里',
'',
'**判断　保留 BTC 空单等待反弹作为候选，暂缓部署。** 7 至 11 月按 65% 期末返还计算，77 笔自研模拟净赚 20.43 U。其中 4 笔 BTC 空单赚 32.67 U，另外 73 笔合计亏 12.24 U。最佳单日 11 月 15 日贡献 24.99 U。若略去这一天，账面贡献降至 −4.55 U。不同入场时点的优势值得再验证，暂无依据扩大到所有方向或所有币种。',
'',
'以下均为 2026 年北京时间，金额为 USDT。使用已有计划与历史模拟流水作二次分析。录屏只有老师给出的点位和消息，无法确认本人实际成交、分批、杠杆和收益。三个部分的本金管理与触发口径各不相同，不能相加。',
'',
'## 1　原始点位模拟',
'',
'32 份 BTC 空单计划固定观察 12 小时，对照同一发布时间与止盈止损点差。原计划取区间中点，平移组把入场位置统一移到发帖前一分钟收盘价上方 0.8%，市价组用下一可执行分钟。单账户从 100 U 起算，单笔目标名义 500 U，按合约张数取整。同币已有仓位时跳过冲突，未触价不成交。手续费和滑点分别按单边 0.05% 和 0.06% 估算，资金费已入账。',
'',
'|方式|独立触发|单账户成交|净胜|单账户净额 U|',
'|---|---:|---:|---:|---:|',
*[f'|{k}|{v}|' for k,v in plan.items()],
'',
'直接复制中点在这批计划中仍亏 4.06 U。把固定反弹百分比套用到全部历史消息，结果更差。下面的自研版只在独立的系统信号中使用等待逻辑。',
'',
'## 2　固定 5 U 保证金的同信号配对',
'',
'自研策略在 BTC 空头信号后等标记价格反弹至信号收盘价的 1.008 倍。只用已结束的分钟判断，下一分钟按模拟成交价入场，信号一小时失效。另设回吐退出，前一分钟最有利价达到 1.5 倍初始止损距离后回落，且净额至少 4 U 时主动退出。以下只计 BTC 空单，按原始触发时刻配对。斜线前为直接入场，后为等待反弹，净额均已扣成本。前段为 7 月 1 日至 10 月 28 日前，录屏月到 11 月 28 日前，后段截至 12 月 23 日 10 时。各分段独立启动。',
'',
'|区间与规则|笔数|两边都有|配对净额 U|各自独有净额 U|全部 BTC 空单净额 U|',
'|---|---:|---:|---:|---:|---:|',
*pairreport,
'',
'常规退出下，等待反弹从 30 笔缩至 9 笔，双方只重合 7 笔。等待版录屏前没有 BTC 空单，录屏后 5 笔赚 25.75 U，但其中 2 笔独有信号贡献 25.07 U。其余 3 笔共同信号只赚 0.68 U。共同成交集合包含事后确实反弹的条件，选择效应会让直接做空看起来更差，所以要连同两边独有信号一起看。持仓差异还会改变其他币种和后续入场机会。',
'',
'## 3　单账户动态 5% 的集中度测试',
'',
'100 U 多空共用，每笔用入场前权益的 5% 作初始保证金，100 倍，按张数向下取整。沿用上述等待反弹及回吐退出。OKX 历史行情叠加假设的 BG 单边 0.06% 手续费，滑点 1× 和 2× 分别为单边 0.06%、0.12%。压力组只加倍滑点。返佣按实付手续费在期末一次加回，不参与复利。无真实到账或 BG 原生成交数据。',
'',
'每段独立从 100 U 开始。五个完整月终点为 12 月 1 日零时，全段终点为 12 月 23 日 10 时。剔除检验只减去原账本中指定成交的净贡献，后续数量保持原样。该计算衡量盈利集中度，无法回答跳过交易并重新计算仓位后最终能赚多少。最佳日按平仓日期合计。末两列采用 65% 假设。',
'',
'|区间与滑点|笔数|无返净额|60% 净额|65% 净额|最佳日|去最佳日|去前三笔赢家|',
'|---|---:|---:|---:|---:|---:|---:|---:|',
*lines,
'',
f'按普通滑点和 65% 假设，12 月贡献 {late:.2f} U，占全段 {late/allv[5]:.1%}。全段去掉前三个赢家仍赚 84.19 U，但在完整五个月组里去掉前三个赢家则亏 26.64 U。无返佣全段净胜 60 / 111，最大回撤 44.45%。46 笔主动止盈中，按返佣前净额除以实际初始保证金，最低为 {min(float(r[17])/float(r[10]) for r in tp):.2%}。现有固定 4 U 门槛在动态保证金大于 5 U 时，数学上并不保证每次都达到 80%。',
'',
'### 五个完整月的方向贡献',
'',
'|方向|笔数|无返净额|60% 净额|65% 净额|',
'|---|---:|---:|---:|---:|',
*sides,
'',
'### 145 个逐日重启的 31 天窗口',
'',
'|滑点|无返盈利窗口|60% 盈利窗口|65% 盈利窗口|最高笔数|65% 最低期末 U|65% 中位期末 U|',
'|---|---:|---:|---:|---:|---:|---:|',
*windows,
'',
'窗口高度重叠，不能解读为未来获利概率。普通滑点下最高 39 笔，所有 31 天窗口均低于 40 笔。前述 0.8% 来自看过的计划，回吐规则也是历史探索。建议冻结参数后用新时间段核实，逐次记录候选、未成交、冲突和触发后等待时间，同时保留直接入场对照。禁止以当时尚未知晓的反弹结果筛选基线。',
'',
'## 复核',
'',
f'数据源目录为 inputs/plans。方案.md、补充检验.md 记录计划口径，monthfxg/bitget-fees.mjs 记录费率和入场规则。source.sha256 固定九份输入。运行 python -B -X utf8 check.py 可复核原始点位、逐笔资金平衡、手续费、分组及报告字节。matched.csv 为同信号对照，concentration.csv 为集中度，attribution.csv 分平仓月份、币种与方向、退出类型列示。各拆分视角和重叠时段不得累计。'
]
save('戊辰复核.md','\n'.join(report)+'\n')
print('PASS',len(detail),'trades,',len(focus)-1,'attributions,',len(pairfiles)-1,'pair rows')
