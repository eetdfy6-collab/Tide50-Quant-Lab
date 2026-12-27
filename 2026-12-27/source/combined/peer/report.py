from stats import *
from html import escape
from html.parser import HTMLParser
def table(head,data):
 def row(v,tag):
  return '<tr>'+''.join('<'+tag+'>'+escape(str(x))+'</'+tag+'>' for x in v)+'</tr>'
 return '<div class="scroll"><table><thead>'+row(head.split(),'th')+'</thead><tbody>'+''.join(row(i,'td') for i in data)+'</tbody></table></div>'
def money(x):return f'{x:.2f}'
def signed(x):return f'{x:+.2f}'
def pc(x):return money(x)+'%'
def end(n,g='carry'):return sums[g,n]['期末均值']
def grid(seq):
 for n in seq:
  v=sums['carry',n]
  yield [n+' · '+names[n],money(end(n)),money(v['最低权益']),pc(v['最大回撤']),f"{v['盈利']}/{v['笔数']}",pc(v['净胜率']),money(v['月均']),int(v['最多']),money(end(n+'2')),money(end(n,'y23')),money(end(n,'y24')),money(end(n,'recent'))]
def compare(seq):
 return table('方案 期末 最低权益 最大回撤 盈/总 净胜率 月均单 最多单 双倍期末 2023 2024 12月前25天',grid(seq))
def plot():
 vals={n:[100]+[r['月末权益'] for r in M[n]] for n in ('A','B','G','G2')}
 dy=int(max(max(s) for s in vals.values())//50+1)*50
 def x(i):return 43+i*29
 def y(v):return 250-v/dy*223
 ss=['<svg role="img" aria-label="三种规则及 G 双倍成本的月末权益" viewBox="0 0 785 290">']
 for v in range(0,dy+1,50):
  ss.append(f'<path d="M40 {y(v)}H720" stroke="{"#8b99ae" if v==100 else "#dee5eb"}" stroke-dasharray="4 4"/><text x="6" y="{y(v)+5}">{v}</text>')
 for i in [0,4,8,12,16,20,23]:
  label='起点' if i==0 else M['A'][i-1]['月份'][2:].replace('-','/')
  ss.append(f'<text x="{x(i)-17}" y="275">{label}</text>')
 for n,c in zip(vals,['#506585','#007877','#5847bd','#c74a23']):
  points=' '.join(f'{x(i)},{y(v):.2f}' for i,v in enumerate(vals[n]))
  extra='stroke-dasharray="6 4"' if n=='G2' else ''
  ss.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.6" {extra} points="{points}"/><text font-weight="bold" x="722" y="{y(vals[n][-1])+4}" fill="{c}">{n} {vals[n][-1]:.0f}</text>')
 return ''.join(ss)+'</svg>'
def cost(n):
 r=sums['carry',n];b=rows(n)
 return [n,money(total(b,'gross')),money(r['手续费']),money(r['滑点']),signed(r['资金费']),signed(total(b)),signed(total(pos(n))),signed(total(pos(n,d=-1))),r['盈利月']]
def rebate(n,g):
 return end(n,g)+.65*sums[g,n]['手续费']
def trial(n):
 b=[i for i in pos(n,'BTC') if i['type']=='tap']
 return [n+' · '+names[n],len(b),w(b),signed(total(b)),money(end(n)),signed(end(n)-end('A'))]
def front():
 for i in focus:
  if i['区间']=='carry' and i['币']=='BTC':
   why='保留' if i['B保留'] else '、'.join(s for k,s in [('双币同涨','不同涨'),('前高空间','空间小')] if not i[k])
   yield [i['入场'],'回踩' if i['类型']=='retest' else '均线回调',i['退出'],signed(i['净额']),signed(i['最高净额']),money(i['门槛']),why,signed(i['B实际净']) if i['B实际净']!=None else '—']
def pairs():
 allrows=read('同刻对照')
 for s in ['BTC','ETH']:
  for d in [60,180,720]:
   rows0=[i for i in allrows if i['触发']==s and i['时长']==d]
   yield [s,d,len(rows0),sum(i['本币净']>0 for i in rows0),sum(i['两者亏'] for i in rows0),sum(max(i['BTC毛'],i['ETH毛'])<0 for i in rows0),signed(st.mean(i['本币净'] for i in rows0)),signed(st.median(i['本币净'] for i in rows0))]
def resets(n):
 b=A['month',n]
 return [n,sum(i['eq']>100 for i in b),money(st.mean(i['eq'] for i in b)),money(st.median(i['eq'] for i in b)),money(min(i['eq'] for i in b)),money(min(i['low'] for i in b)),money(min(i['eq'] for i in A['month',n+'2']))]
def diff(n):
 v=pick('carry',n)
 return [v['对照']+' → '+n]+[str(v[k+'数'])+' / '+signed(v[k+'影响']) for k in ['跳过','新增','改时','仓位']]+[signed(v['总差'])]
def drop(n):
 b=[i for i in read('逐日漏单') if i['规则']==n and i['跳过日期']!='无']
 z=min(b,key=lambda i:i['期末'])
 assert len(b)==31
 return [n,money(end(n)),z['跳过日期'],money(z['期末']),signed(z['期末']-end(n)),money(max(i['期末'] for i in b))]
trials=read('等额试探')
def probe():
 for label,k in [('全部',lambda i:True),('已站上',lambda i:i['站上']),('未站上',lambda i:not i['站上'])]+[('未站上＋'+s,lambda i,s=s:not i['站上'] and all(i[j] for j in s.split('＋'))) for s in ['量价','同涨','空间','压缩','同涨＋空间＋压缩','同涨＋空间＋压缩＋量价']]:
  v=[i for i in trials if k(i)]
  yield [label,len(v),sum(i['净额']>0 for i in v),sum(i['触标'] for i in v),signed(st.mean(i['毛额'] for i in v)),signed(st.mean(i['净额'] for i in v)),signed(st.median(i['净额'] for i in v))]
def ddrow(i):
 return [i['规则'],i['峰值时刻'],money(i['峰值']),i['谷底时刻'],money(i['谷底']),pc(i['回撤'])]+[signed(i[k]) for k in ['BTC多','ETH多','BTC空','ETH空']]
def links(files):
 return ''.join(f'<a href="{s}">{s}</a> ' for s in files.split())
assert len(trials)==432 and list(probe())[2][1:4]==[283,88,32] and list(pairs())[0][2:6]==[29,3,24,19]
assert all(end(n,g)<100 for n in codes for g in ['y23','y24']) and all(end(n+'2')<100 for n in codes)
assert max(sums['carry',n]['最多'] for n in codes)==24 and max(codes,key=lambda n:sums['carry',n]['净胜率'])=='G'
assert sum(i['笔数'] for (g,n),i in sums.items() if g=='next')==0
assert abs(total([i for i in read('回撤期间逐单') if i['区间']=='carry' and i['规则']=='B' and i['币']=='ETH' and i['方向']=='空' and i['类型']=='fast'],'贡献')+108.16)<.005
head="""<!doctype html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>潮汐研究｜做多时机与回撤</title>
<style>
*{box-sizing:border-box}body{background:#eff3f6;color:#142f44;font:16px/1.75 "Microsoft YaHei",system-ui,sans-serif;margin:0}main{max-width:1150px;margin:24px auto;padding:0 15px}
header,section{background:#fff;border-radius:16px;padding:clamp(17px,3vw,36px);margin:16px 0}header{background:#112f44;color:#f9ffff}
h1,h2,h3,p{margin:.4em 0 .7em}h1{font-size:clamp(24px,4vw,39px);line-height:1.35}h2{font-size:23px;line-height:1.4}h3{font-size:18px}small,.note{font-size:14px;color:#526878}header small,header a{color:#85e7d3}a{color:#006864;margin-right:14px;display:inline-block}b,strong{font-weight:700}
.scroll{overflow:auto;margin:16px 0}table{font-size:14px;white-space:nowrap;width:100%;border-collapse:separate;border-spacing:0;font-variant-numeric:tabular-nums}td,th{padding:8px 11px;text-align:right;border-bottom:1px solid #e3e9ef;background:#fff}td:first-child,th:first-child{text-align:left;position:sticky;left:0}th{background:#edf5f6;color:#165956}tr:hover td{background:#f2f6f9}svg{width:100%;min-width:610px;font:13px system-ui}
.warn{background:#fff4e8;border-left:4px solid #d77331;padding:14px}.box{background:#ebf7f4;border-left:4px solid #158476;padding:14px}summary{cursor:pointer;color:#17605d;font-weight:bold}details{padding:10px 0}li{margin:7px 0}
@media print{main,header,section{padding:5px;margin:0}body,header,header a,header small{background:#fff;color:#142f44}table{font-size:9px}td,th{padding:4px}.scroll{overflow:visible}tr,svg,h2{break-inside:avoid}h2,h3{break-after:avoid}details>*{display:block}}
</style><main>"""
html=head+f"""
<header><small>潮汐 · 研究记录　2026 年 12 月 27 日　｜　仅本地历史模拟</small>
<h1>为什么 BTC 多单亏钱，能否提前看出突破？</h1>
<p>这轮先不换策略。主段 9 笔 BTC 多单只有 2 笔赚钱，7 笔亏损都没摸到净止盈门槛。筛掉部分信号能少亏，但提前进场的 6 种做法全都拖累主段收益。最大回撤还暴露了另一处问题，ETH 跌破低点后直接追空。</p>
<a href="#long">逐笔看多单</a><a href="#early">提前入场</a><a href="#dd">回撤来源</a><a href="#all">20 版对照</a><a href="#src">复算与数据</a></header>
<section><h2>01　100 U 在相同历史里能剩多少</h2>
<p>主段按北京时间从 2025 年 1 月 1 日连续跑到 2026 年 11 月 30 日结束，共 699 天。BTC 和 ETH 共用一个账户，多空合计。金额均为 USDT，含模拟手续费、滑点及历史资金费，默认无返现。</p>
<p><b>A</b> 沿用上一轮研究基准。<b>B</b> 只收紧多单，两币近一小时都上涨，且按前高估算有空间覆盖止盈门槛，或入场已到前高。<b>G</b> 在 B 上再跳过 ETH 快速跌破后直接做空的信号。</p>
{compare('ABG')}
<p class="note">表格可横向滑动。最低权益从头到尾找最低点，最大回撤从此前最高点算跌幅。双倍期末只把手续费和滑点翻倍。右侧三个时段各自从 100 U 重新起算。</p>
<h3>每月末账户权益</h3>
<div class="scroll">{plot()}</div>
<p class="note">G2 为 G 的双倍成本重跑。图取月末含浮盈亏的权益，月中峰谷见第 4 节。</p>
<div class="warn"><b>更新条件未通过。</b> 主段 20 版最高净胜率为 47.93%，任何版本任一自然月最多 24 笔。两项目标分别是合并净胜率 75% 和每月最少 40 笔。两段更早历史中 20 版全部亏损，主段把成本翻倍后也全部亏损。</div></section>
<section id="long"><h2>02　先看入场时间，再看币种</h2>
<p>实测 · A 的 BTC 多单在不扣成本时已亏 27.35 U，手续费 5.61 U、滑点 6.73 U、资金费净支出 0.32 U，最终亏 40.01 U。B 避开其中 5 笔亏损，留下 4 笔，2 胜 2 负，仍亏 12.63 U。</p>
{table('A开仓时间 形态 退出 A净额 期间最高净额 主动门槛 B判断 B净额',front())}
<p>最高净额取原持仓期间模拟报价，含成本。2025 年 3 月 1 日这一笔曾到 +8.77 U，最后只留 +0.67 U，主动止盈还要满足价格条件。其余 8 笔都没到最低净额。只改止盈无法解决这 7 笔亏损的入场问题。</p>
<h3>同一时刻换成另一种币，能否赚钱？</h3>
<p>将四段不重叠历史的 A 多单逐个取出，同一时刻分别买 500 U 名义价值 BTC 或 ETH，固定持有以下时长。允许连续数量，计双边成本和资金费，不带原止盈止损，不相加为账户收益。</p>
{table('触发币 分钟 有效对数 本币赚 两币净亏 两币毛亏 本币净均 净中位',pairs())}
<p class="box">29 个 BTC 信号中，持有一小时只有 3 次净赚，24 次换成 ETH 也一样亏，19 次两币在扣费前都亏。原策略实际退出为 18 次止损、6 次超时、5 次移动保护，共 9 笔净赚，0 笔主动止盈。两种胜笔数对应不同退出规则。</p>
<p>推测 · 这批信号往往在两个币一起转弱前入场。直接等一小时的 H 版也没有解决问题，主段 10 次进入观察，最终成交 3 次，全部亏损，合计 −18.65 U。等待会改变后续机会，10 次观察与原 9 笔不能一一对应。</p>
<h3>ETH 多单的利润集中在一天</h3>
<p>A 的 ETH 多单 24 笔赚 21.62 U，其中 2026 年 3 月 1 日两笔赚 68.76 U。剔除这两笔的账面贡献，其余 22 笔共亏 47.14 U。B 两币多单实际净赚 17.18 U，但按原进出价等比例折为每笔 5 U 保证金后，合计亏 1.46 U。这项折算只用于分辨仓位影响。</p>
<p>从 31 个多单信号日中每次跳过一天，完整重跑资金、占仓和后续交易。以下列出影响最大的一天以及最有利的结果。</p>
{table('版本 原期末 最不利漏单日 漏单后期末 差额 最有利期末',(drop(n) for n in ['A','B','A2','B2']))}
</section>
<section id="early"><h2>03　突破还没确认，提前买是否有优势</h2>
<p>四段历史共找到 432 次 BTC 在 5 分钟级别第二次试探前高的机会。信号收完后等一分钟，用成交价开盘值模拟入场，固定名义 500 U，观察一小时。不同事件可以重叠。触标指期间按分钟报价模拟退出至少一次净赚 4 U，不等同于实际止盈成交。</p>
{table('信号条件 样本 一小时净赚 曾触标 毛均 净均 净中位',probe())}
<p>283 次还没站上前高的试探，平均毛利约 0.30 U，双边手续费和滑点约 1.10 U，计入资金费后净亏约 0.81 U。四项都满足的只有 7 次，其中 4 次净赚，平均仍亏约 0.13 U。没有足够证据提前放开。</p>
<h3>放回真实交易顺序的历史模拟</h3>
{table('版本 二试成交 盈利笔 二试本身净额 整户期末 较A变化',(trial(n) for n in 'TEJCWR'))}
<p>这里用主段的实际模拟手数与原退出规则。交易占用仓位，盈亏又改变下一单手数。单看新增交易和看整户差额会得出不同数字。W 只有 4 笔，不能据此断言永远不行。</p>
<details><summary>展开判断条件和计算公式</summary>
<p>二次试探沿用上轮候选生成器。T 的成交量要求当根 5 分钟量 V ≥ 前 20 根的中位数 M，且 (本根收盘 − 上根收盘) ÷ ATR × M ÷ V ≥ 0.25。E 去掉这两项。J 在 T 上加同涨与空间，C 在 T 上加压缩。W 在 T 上加全部三项，R 在 E 上加三项。</p>
<p>同涨要求两个币的标记收盘价各自高于 60 分钟前。压缩要求不含信号最后 5 分钟的最近 30 分钟最高减最低，不超过再前 30 分钟同口径高低差。用过去 24 根完整小时标记价最高点 P 作空间代理。入场成交价为 e，币数 q，费率 f，滑点 s，止盈净额下限 H。若 e ≥ P 或 [e × (1 + f) + H ÷ q] ÷ [(1 − s) × (1 − f)] ≤ P 则通过。此处不预知未来资金费，空间充足也不代表上涨必然发生。</p></details></section>
<section id="dd"><h2>04　为什么最后赚得更多，途中却亏得更深</h2>
{table('版本 峰值时间 峰值 谷底时间 谷底 回撤 BTC多 ETH多 BTC空 ETH空',(ddrow(i) for i in read('最大回撤拆解') if i['区间']=='carry' and i['规则'] in ('A','B','G','D')))}
<p>逐分钟重建峰谷，跨边界持仓只算区间内的浮动和结算。B 从 390.64 U 回落到 152.02 U，减少 238.62 U。ETH 空单贡献 −184.69 U，占跌幅 77.4%。其中快速破位空单涉及 17 笔，只有 1 笔在区间内贡献为正，贡献合计 −108.16 U。</p>
<p>B 全段 ETH 快速破位空单 41 笔净亏 39.73 U，普通破位空单 63 笔净赚 106.89 U。G 只删快速破位空单，主段期末多 19.65 U，但最深回撤移至 2025 年春季，BTC 空单贡献 −53.33 U，账户一度仅剩 59.98 U。D 等 5 分钟确认后再复核，期末 209.08 U，最大回撤也有 61.94%。</p>
<h3>把账户差额拆回每笔交易</h3>
{table('版本 跳过笔数/影响 新增笔数/影响 改时笔数/影响 同时进出笔数/影响 净差',(diff(n) for n in 'BGD'))}
<p>匹配币种、方向、形态和信号时刻，统计新旧账本差异。A 到 B 跳过 9 笔亏单也放走 6 笔盈利单。198 笔进出时刻相同的交易因账户权益和手数变化多赚 23.71 U，约占全部改善的 47%。</p>
</section>
<section><h2>05　本金能扛多久，成本有多大</h2>
<p>同一段历史再按每个自然月各投 100 U、空仓起步，逐月独立模拟，观察不同入场月份的差异。23 次重置复用了主段数据。</p>
{table('版本 赚钱月 月末均值 月末中位 最差月末 月内最低 双倍最差月末',(resets(n) for n in 'ABG'))}
<h3>主段 23 个月连续运行费用</h3>
{table('版本 毛额 手续费 滑点 资金费收支 净利润 多单净 空单净 赚钱月',(cost(n) for n in 'ABG'))}
<p>按每边 0.05% 手续费、0.06% 滑点作研究假设。双倍成本分别为 0.10% 和 0.12%，重跑所有决策与仓位，资金费沿用历史值。</p>
<h3>若手续费的 65% 最终返还</h3>
{table('版本 2023期末 2024期末 主段期末 主段净胜率',([n]+[money(rebate(n,g)) for g in ['y23','y24','carry']]+[pc(100*sum(i['net']+.65*i['fee']>0 for i in rows(n))/len(rows(n)))] for n in 'ABG'))}
<p>只做账后加回，按每一笔的手续费分别计算，不滚入开仓本金，不返还滑点或资金费。实际返还条件和到账情况未核验。即使采用这一假设，三版在两段较早历史中都还亏损。</p></section>
<section id="all"><h2>06　保留所有试验，避免只看赢家</h2>
{compare(codes)}
<p>先固定 A 至 R 的前 14 个对照，B 为主假设。X、Y、Z 用于定位亏损方向。L 要求本币 60 分钟收益为正且不弱于另一币。后续看到结果才加入 H、Q、K 和 F、G、D，属于探索。Q 为 H 再验双币同涨，K 为 B 再等一小时。F、G 分别在 A、B 中跳过 ETH 快速破位空单。D 在 B 中延后复核该类空单，要求 ETH 仍低于原低点、BTC 同步走弱，且限制追价。</p>
<p>2023 段自 1 月 5 日起至 12 月 31 日零点前，2024 段为完整自然年。近期段为 2026 年 12 月 1 日至 25 日。旧数据曾被研究过，跨时期复测不能替代未看过的行情。旧版每年 24 个 15 天窗口另记在汇总表，和连续计算有重叠。</p>
<p class="box">新增检查 · 北京时间 2026 年 12 月 26 日 20:00 到 27 日 18:00 前另取 22 小时，从空仓开始。17 版 × 两种成本均无交易，也没有二试候选。H、Q、K 未在此段单列。没有新交易可供判断稳定性。</p>
<h3>下一轮优先查什么</h3><p>先查 ETH 快速跌破后迅速收回的行情，尤其是为何整段删除会在另一个时期放大回撤。用交易当时能看到的历史波动和第一次收回低点的时间做分组，保留普通破位作对照。在新数据上同时记录避亏、错失盈利、最低权益和双倍成本结果。保留 A 作为固定基准，B 和 G 只作研究对照。</p></section>
<section id="src"><h2>07　数据、假设和逐笔复核</h2>
<p>静态 · 本轮按独立合并模拟户计算，100 U、100 倍全仓，每笔按开仓前含浮盈亏权益的 5% 作保证金预算，按合约手数向下取整，同币不叠仓，最多两仓。主动止盈净额门槛为 max(4 U, 0.8 × 实际保证金)。原始止损距离为 2 × ATR ÷ 参考价，限制在 0.8% 至 2% 之间，目标距离为两倍止损距离。满足一倍距离后按原规则移动保护至入场价有利侧 0.25%。止损、反向、保护和 12 小时超时退出可能低于主动门槛。</p>
<p>使用本机历史缓存及新增的 OKX 公开 BTC/ETH USDT 永续标记价、成交 K 线、成交量和已结资金费，字段见 <a href="https://www.okx.com/docs-v5/en/">OKX 官方 API 文档</a>。分钟标记价判断与模拟成交有差异，缺少逐笔盘口、实际延迟、真实强平和账户费率。未用真实委托、订单流或持仓量推断原因。杠杆倍数只用于手数预算，结果不能验证实盘可成交性。</p>
<p>独立校核 A、T 和两者双倍成本版与旧账本共 292 个账户窗口、2,746 笔完全一致。本轮合计 {len(a):,} 条账户记录，{len(t):,} 条跨方案交易记录，含重复窗口和不同规则，不能当成独立交易样本。以下为本地相对链接。</p>
<p>{links('多单核对.csv 同刻对照.csv 等额试探.csv 逐日漏单.csv 分币归因.csv 换单明细.csv 最大回撤拆解.csv 回撤期间逐单.csv 试验汇总.csv 逐笔.csv 延时交易.csv 破位交易.csv 逐月权益.csv 破位月末.csv')}</p>
<p>{links('研究约定.md 同刻复核.md 自查约定.md 新增窗口.md 延时约定.md 回撤对照.md 复算说明.md')}</p>
</section></main></html>"""
class Verify(HTMLParser):
 def handle_starttag(self,tag,attrs):
  if tag!='a':return
  h=dict(attrs)['href']
  if not h.startswith(('#','https://')):assert (root/h).is_file(),h
  if h.startswith('#'):assert 'id="'+h[1:]+'"' in html
checker=Verify();checker.feed(html);checker.close()
assert html.count('<table>')==html.count('</table>')==12
p=root/'双币联动与回撤.html';b=html.encode()
if '--check' not in sys.argv:p.write_bytes(b)
assert p.read_bytes()==b
print('PASS report',len(a),len(t),len(sums),len(b))
