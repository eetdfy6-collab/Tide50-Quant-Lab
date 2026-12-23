from pathlib import Path
import datetime as dt, json,statistics as st,math,csv,collections
out=Path(__file__).resolve().parent
tz=dt.timezone(dt.timedelta(hours=8))
cut=int(dt.datetime(2026,11,19,tzinfo=tz).timestamp()*1000)
def load(part):
 d=json.loads((out.parent/f'follow-{part}.json').read_text(encoding='utf8'))
 b,=[x for x in d["results"] if x['id']=='FXG' and x['capital']==100 and x['delay']==0 and x['cost']==1]
 trades=b["trades"]
 assert len(trades)==b["closed"] and sum(a['net']>0 for a in trades)==b["w"] and math.isclose(100+sum(a['net'] for a in trades),b["eq"])
 for a in trades:
  assert d["lo"]<=a['start']<a['end']<=d['hi'] and a['amp']>=.03
  a['sideN']=1 if a['side']=='long' else -1
  a['stop']=a['why']=='止损'
  a['aligned']=a['dir4h']*a['sideN']
  a['btcAligned']=a['btc']*a['sideN']
  a['flowSigned']=a['flow']*a['sideN'] if a['good'] else None
  a['relSigned']=a['rel']*a['sideN'] if a['s']!='BTCUSDT' else None
  a['signedRate']=a['rate']*a['sideN']
  assert a['regime']== ('range' if a['adx']<25 or not a['dir4h'] else ('up' if a['dir4h']==1 else 'down'))
 return trades
h=load('history');r=load('recent')
assert len(h)==114 and sum(a['stop'] for a in h)==46
groups={'历史59天':h,'前30天':[a for a in h if a['start']<cut],'后29天':[a for a in h if a['start']>=cut],'近期130小时':r}
direct=lambda val:'同向' if val>0 else '反向' if val<0 else '中性'
fac={
 '账户内方向':lambda a:'多' if a['sideN']==1 else '空',
 'ADX14':lambda a:'≥25' if a['adx']>=25 else '<25',
 '本币4小时':lambda a:direct(a['aligned']),
 '市场环境':lambda a:'震荡' if a['regime']=='range' else ('顺趋势' if a['aligned']==1 else '逆趋势'),
 '24小时振幅':lambda a:'≥6%' if a['amp']>=.06 else '3%至不足6%',
 'BTC 4小时':lambda a:direct(a['btcAligned']),
 '24小时相对BTC':lambda a:direct(a['relSigned']) if a['relSigned']!=None else 'BTC自身',
 '1小时OI变化':lambda a:'增加' if a['oi']>0 else '持平或减少',
 '主动买卖净占比':lambda a:direct(a['flowSigned']) if a['flowSigned']!=None else '未通过核对',
 '持仓方向资金费':lambda a:'不利' if a['signedRate']>0 else '收取或为零'
}
def pc(n,m):return round(100*n/m,2) if m else ''
def rr(x): return round(x,6)
def save(filename,rows):
 with (out/filename).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def count(a):return sum(i['stop'] for i in a)
def net(a):return sum(i['net'] for i in a)
def win(a):return [i for i in a if i['net']>0]
records=[];tab={}
for part,a in groups.items():
 tab[part]={}
 for title,func in {'全样本':lambda x:'全部',**fac}.items():
  for key in sorted(set(func(x) for x in h+r)):
   g=[x for x in a if func(x)==key];rest=[x for x in a if func(x)!=key]
   loss=[x for x in g if x['stop']];other=[x for x in g if not x['stop']]
   row={'时段':part,'特征':title,'取值':key,'组内笔数':len(g),'普通止损':len(loss),'非普通止损':len(other),'组内普通止损率%':pc(len(loss),len(g)),'组外普通止损率%':pc(count(rest),len(rest)),'该时段普通止损总数':count(a),'该时段非普通止损总数':len(a)-count(a),'占全部普通止损%':pc(len(loss),count(a)),'占全部非普通止损%':pc(len(other),len(a)-count(a)),'该组净额U':rr(net(g)),'均笔U':rr(net(g)/len(g)) if g else '','普通止损净额U':rr(net(loss)),'其余交易净额U':rr(net(other)),'拦截时错过盈利笔数':len(win(g)),'拦截时错过盈利总额U':rr(net(win(g))),'拦截时错过主动止盈笔数':sum(q['why']=='止盈' for q in g),'拦截时避开亏损绝对额U':rr(net(win(g))-net(g)),'拦截后剩余笔数':len(rest),'剩余净额U不补单':rr(net(rest)),'剩余净胜率%':pc(len(win(rest)),len(rest))}
   tab[part][title,key]=row;records.append(row)
   if g and part=='历史59天':
    print(title,key,*(row[k] for k in ['普通止损','组内笔数','组内普通止损率%','该组净额U','拦截时错过盈利笔数','拦截时错过盈利总额U','拦截时错过主动止盈笔数']))
save('各组止损与误伤.csv',records)
# 统计的输入仅包含在入场当时可以计算的字段。未使用未来价格分组。
dist=[]
for period,a in groups.items():
 for name,fn,k in [('ADX14','adx',1),('24小时振幅%','amp',100),('OI小时变化%','oi',100),('主动买卖净占比乘方向%','flowSigned',100),('相对BTC乘方向百分点','relSigned',100),('已结费率乘方向基点','signedRate',1e4)]:
  for typ,z in [('普通止损',True),('其他',False)]:
   b=[x[fn]*k for x in a if x['stop']==z and x[fn]!=None];q=st.quantiles(b,n=4,method='inclusive') if len(b)>=2 else [None]*3
   d={'时段':period,'特征':name,'样本':typ,'有效笔数':len(b),'四分位25':rr(q[0]) if q[0]!=None else '','中位数':rr(st.median(b)) if b else '','四分位75':rr(q[2]) if q[2]!=None else ''}
   if period=='历史59天':print(name,typ,d["有效笔数"],d["中位数"])
   dist.append(d)
save('连续特征分布.csv',dist)
def summary(row):
 n=row['组内笔数'];l=row['普通止损'];return f"{l}/{n}，{row['该组净额U']:+.2f}" if n else '—'
lines=[]
for key,row in tab['历史59天'].items():
 v=[summary(tab[part][key]) for part in groups]
 lines.append(f"| {key[0]} · {key[1]} | {v[0]} | {v[1]} | {v[2]} | {v[3]} | {row['拦截时错过盈利笔数']} 笔，{row['拦截时错过盈利总额U']:.2f} U |")
 print(key,*v)

report="""# 入场前特征能否识别普通止损

**没有找到可直接拦截且跨期稳定的条件。** 在 FXG 单账户 100 U、普通成本、无额外延迟的 114 笔历史交易中，46 笔普通止损净亏 90.92 U，其他 68 笔净赚 125.47 U。扣除全部已计费用后合计 +34.55 U，56 笔盈利。其余 68 笔含 25 笔主动止盈、30 笔移动止损和 13 笔超时，不能全部当作盈利。

## 证据与反例

- 止损组的小时 ADX14 中位数 22.31，其他组 28.68。46 笔普通止损有 26 笔 ADX 低于 25，占 56.52%。其余 68 笔有 23 笔低于 25，占 33.82%。在这批历史交易中，低 ADX 和震荡两组交易完全相同，不能当成两项独立证据。
- 若直接删去低 ADX 的 49 笔，会避开亏损 49.47 U，同时失去 20 笔盈利共 43.21 U，其中含 9 笔主动止盈。未补单时剩余胜率由 56/114（49.12%）升到 36/65（55.38%）。低 ADX 组前 30 天亏 18.17 U，后 29 天却赚 11.91 U，近期另赚 8.16 U。两组止损率差由前期 75.00% 对 21.88% 缩至后期 42.42% 对 39.39%。近期高 ADX 只有 3 笔，全部止损。
- 多单止损 17/40，空单 29/74。按方向看，空头的止损笔数更多，但占比更低。空头历史贡献 +30.90 U，近期 4 笔全部止损。方向不能单独作为禁入条件。
- 24 小时振幅在 3% 至不足 6%、至少 6% 两组，普通止损率分别为 40.28% 和 40.48%。本币 4 小时反向与同向的普通止损率也近似。信号与 BTC 4 小时方向相反组在前 30 天、后 29 天、近期分别为 −4.44、+1.45 和 +4.13 U，不能仅据全期净额排除。
- OI 未增长组的普通止损率高于增长组，46.67% 对 36.23%。该组仍赚 16.72 U，若全部排除将错过 20 笔盈利共 61.50 U。信号与主动成交方向相反组在两个历史子段都盈利，全期 +22.43 U。两项指标均不能简单用于拦截。

## 各组明细

每格按“普通止损笔数 / 该组总笔数，组内净额 U”展示。右列按历史 59 天汇总，所有净额大于零的交易均计为盈利。不同维度之间有重叠，不能相加。

| 入场维度 | 历史 59 天 | 前 30 天 | 后 29 天 | 近期 130 小时 | 若拦截该组会错过的盈利 |
|---|---:|---:|---:|---:|---:|
"""+'\n'.join(lines)+"""

## 数据和边界

时间为北京时间，按开仓时间分组。历史从 2026 年 10 月 20 日零点开始，11 月 19 日零点切分，12 月 18 日零点结束。近期独立重置，延续至 12 月 23 日 10 点，只有 12 笔。所有窗口含起点不含终点。仅对已有成交做静态分组，跳过交易后可能释放资金或让同柱其他币种入选，因此保留净额不等于策略重新运行的结果。

使用原始 follow-history.json 和 follow-recent.json 逐笔记录，依照 explore.mjs 解释变量。ADX、振幅、24 小时相对收益和 4 小时方向只取已收盘数据。OI 看本币未平仓张数的小时变化。主动买卖净占比按买量减卖量再除以总量，OI 与主动成交按前推两小时的小时起点取值，留至少一小时发布余量，实际发布时间未核验。原脚本对主动成交合计与同小时 5 分钟成交总量核对，历史 114 笔、近期 12 笔均在 1% 误差内。相对收益为本币过去 24 小时收益减 BTC 对应收益，BTC 本身不进入相对收益分布。费率只用入场前至少一小时已结的数据，且原规则已排除了不利费率达到 0.01% 的交易。

逐笔文件没有保存信号柱成交量比、收盘在高低区间的位置、突破距离或逐笔盘口，无法直接验证上述量价细节。分组使用既有条件和事先固定的对照值，未搜索阈值。特征来自已参与筛选的历史窗口，各笔可能相关，近期也不能视为独立盲测。更可靠的下一步是按原规则保留新样本并在开仓时记录这些字段，继续比较低 ADX 组在后续窗口的误伤成本。

[分组止损、收益与误伤](各组止损与误伤.csv) · [连续特征四分位](连续特征分布.csv) · [固定方案](plan.md)
"""
(out/'入场前特征诊断.md').write_text(report,encoding='utf8')
for path,n in [('各组止损与误伤.csv',len(records)),('连续特征分布.csv',len(dist))]:
 with (out/path).open(encoding='utf-8-sig') as fp:
  assert len(list(csv.DictReader(fp)))==n
assert all((x['adx']<25)==(x['regime']=='range') for x in h)
assert all(x['good'] for x in h+r)
print("PASS",len(records),len(dist))

