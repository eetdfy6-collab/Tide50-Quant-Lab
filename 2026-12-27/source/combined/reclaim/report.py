from summarize import *
from html.parser import HTMLParser
from html import escape
def table(headers,rows):
 def pack(row,tag):
  assert len(row)==len(headers.split())
  return '<tr>'+''.join('<'+tag+'>'+escape(str(v))+'</'+tag+'>' for v in row)+'</tr>'
 return '<div class="scroll"><table><thead>'+pack(headers.split(),'th')+'</thead><tbody>'+''.join(pack(i,'td') for i in rows)+'</tbody></table></div>'
def num(x):return f'{float(x):.2f}'
def sig(x):return f'{float(x):+.2f}'
def pct(x):return num(x)+'%'
names=dict(A='A　上轮原版',B='B　多单过滤对照',G='G　跳过快速空',D='D　确认后追空',M='M　查三次',U='U　只查第 5 分钟',S='S　避开高波动')
stress=fetch('延迟与漏单')
def val(n,g='carry',k='期末'):return float(next(i[k] for i in stress if i['代码']==n and i['区间']==g))
def range1(n):
 d=summary[n]
 return [names[n],num(d['期末']),sig(d['净利']),num(d['最低权益']),pct(d['回撤']),str(d['盈利'])+'/'+str(d['交易']),pct(d['净胜率']),num(d['月均']),d['最高月单'],num(amt(n+'2'))]
def range2(n):
 r=summary[n]
 return [n,num(r['笔均净']),pct(r['持仓时间占比']),pct(r['双仓时间占比']),r['盈利月'],num(r['最差重置期末']),num(r['毛利']),num(r['手续费']),num(r['滑点']),sig(r['资金费']),num(r['返现期末']),pct(r['返现胜率'])]
def window(n):
 return [n]+[num(amt(n+s,g)) for g in ['y23','y24','carry','recent'] for s in ('','2')]
def move(n):
 r=next(i for i in fetch('换单影响') if i['版本']==n and i['区间']=='carry')
 return [n]+[str(r[k+'数'])+' / '+sig(r[k+'影响']) for k in ['新增','取消','改时','同刻']]+[sig(r['总差'])]
def group(s,typ='快速',cost='常规',g='全部'):
 return next(i for i in agg if i['区间']==g and i['类型']==typ and i['成本']==cost and i['首次收回']==s)
def reduction(x):
 s,typ,cost=x;i=group(s,typ,cost)
 return [typ+' · '+cost,{'5':'第 5 分','稍晚':'第 10 或 15 分','任意':'三次合计'}[s],str(i['触发'])+'/'+str(i['信号']),i['改善'],i['原盈变亏'],sig(i['变化']),sig(i['每笔按5变化']),sig(i['去掉最佳后']),sig(i['触发均值']),sig(i['低端'])+' ～ '+sig(i['高端']) if i['低端'] is not None else '—']
def disp(i):
 return [i['信号'],i['首次收回'],num(i['前低']),num(i['判定收盘']),num(i['复核标记']),i['原退出'],sig(i['原净']),sig(i['同手数新净']),sig(i['同手数改善'])]
def late(g,lab):
 return [lab]+[num(val(n,g)) for n in ('B','U','UL','M','ML','B2','U2','UL2')]
def loss(n):
 return [n]+[num(val(n[0]+suffix+n[1:])) for suffix in ('','X','Y','Z')]+[sig(val(n[0]+'Z'+n[1:])-val('B'+n[1:]))]
def one(n):
 v=[float(i['期末']) for i in stress if i['区间']=='carry' and i['对照']==n and i['行动']=='关闭一次退出' and abs(float(i['差额']))>1e-7]
 return [n,len(v),num(val(n)),num(min(v)),num(max(v)),sig(min(v)-val('B'+n[1:]))]
def peak(n):
 i=next(i for i in fetch('峰谷') if i['区间']=='carry' and i['规则']==n)
 return [n,i['峰值时刻'],num(i['峰值']),i['谷底时刻'],num(i['谷底']),sig(i['ETH空']),sig(i['BTC空']),pct(i['回撤'])]
def graph():
 seq=sorted([i for i in raw if i['类型']=='快速' and i['成本']=='常规' and i['首次收回']],key=lambda i:(int(i['首次收回']),i['信号']))
 assert len(seq)==19
 h=55+26*len(seq);z=['<svg viewBox="0 0 770 '+str(h)+'" role="img" aria-label="19 次收回前低各自减少或增加的亏损">']
 z.append(f'<path d="M550 28V{h-10}" stroke="#95abbd"/><text x="8" y="19">信号时间</text><text x="148" y="19">收回</text><text x="243" y="19">损益变差 ←</text><text x="546" y="19">0</text><text x="592" y="19">→ 损益改善</text>')
 for j,i in enumerate(seq):
  y=34+26*j;money=float(i['同手数改善']);c='#007466' if money>0 else '#b44328'
  z.append(f'<text x="8" y="{y+13}">{i["信号"]}</text><text x="151" y="{y+13}">{i["首次收回"]} 分</text>')
  if j in (7,14):z.append(f'<path d="M0 {y-5}H769" stroke="#c9d7df"/>')
  x=550+money*6.8;tx=x+6 if money>0 else x-55
  z.append(f'<rect x="{min(x,550):.2f}" y="{y}" width="{abs(550-x):.2f}" height="15" rx="2" fill="{c}"/><text x="{tx:.2f}" y="{y+13}" fill="{c}">{sig(money)}</text>')
 return '<div class="scroll">'+''.join(z)+'</svg></div>'
w=sorted([i for i in raw if i['成本']=='常规' and i['类型']=='快速' and i['首次收回']],key=lambda i:(int(i['首次收回']),i['信号']))
assert len(w)==19 and len(deals)==7685 and len(stress)==94
assert all(summary[n]['旧23']<100 and summary[n]['旧24']<100 and amt(n+'2')<100 for n in 'UMS')
assert num(group('5',g='carry')['变化'])=='22.88' and num(group('稍晚',g='carry')['变化'])=='-46.06'
assert all(amt(n,'next','count')==0 for n in names)
assert all(i['同手数新净'] and float(i['同手数新净'])<0 for i in w[:7])
assert all(val(n+'Z')==val(n) for n in 'BU')
assert num(val('MZ'))=='182.26' and num(val('U'))=='249.75'
def anchors(doc):
 return ' '.join(f'<a href="{f}">{f}</a>' for f in doc.split())
seq='ABUMSGD'
head="""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>潮汐研究 · 破位后又涨回来，要不要提前平空？</title>
<style>
*{box-sizing:border-box}body{background:#eef3f5;color:#192f42;font:16px/1.75 "Microsoft YaHei",system-ui,sans-serif;margin:0}
main{max-width:1120px;margin:22px auto;padding:0 14px}section,header{background:white;border-radius:16px;margin:14px 0;padding:clamp(16px,3vw,34px)}
header{background:#132f40;color:#fff}header a,header small{color:#8be3cd}
h1,h2,p{margin:0 0 13px}h1{font-size:clamp(24px,4vw,38px);line-height:1.4}h2{font-size:22px}h3{font-size:18px;margin:16px 0 8px}
a{display:inline-block;color:#006755;margin-right:10px}small,.note{font-size:14px;color:#496174}.scroll{overflow:auto;margin:12px 0 18px}
table{border-spacing:0;white-space:nowrap;width:100%;font-size:14px;font-variant-numeric:tabular-nums}td,th{border-bottom:1px solid #dce6eb;padding:8px 10px;text-align:right;background:#fff}th{background:#e6f2f1;color:#1c5250}
td:first-child,th:first-child{position:sticky;text-align:left;left:0}tr:hover td{background:#f1f7fc}svg{font:14px system-ui;min-width:660px;width:100%;max-width:910px}
.call{padding:14px;background:#e7f5f1;border-left:4px solid #147665}.warn{padding:14px;background:#fff3e6;border-left:4px solid #c95729}
summary{cursor:pointer;font-weight:bold;color:#005c58}details{padding:5px 0}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(153px,1fr));gap:9px;margin:15px 0}
.cards div{background:#20465a;padding:11px;border-radius:9px;font-size:14px}.cards strong{display:block;font-size:24px;color:#a9f8df}
@media print{body,header,header small,header a,.cards strong{color:#132f40;background:white}.cards div{background:white}section,header{margin:4px;padding:7px}table{font-size:9px}td,th{padding:3px}.scroll{overflow:visible}tr,svg{break-inside:avoid}h1,h2,h3{break-after:avoid}details>*{display:block}}
</style></head><body><main>"""
html=head+f"""
<header><small>潮汐研究　·　2026 年 12 月 27 日　／　本地模拟　／　BTC、ETH 永续</small>
<h1>ETH 跌破前低又涨回来，要不要提前平空？</h1>
<p>只在第 5 分钟检查，值得继续观察。往后再查两次，容易把后来能赚钱的单子提前平掉。三种新做法都没达到切换标准。</p>
<div class="cards"><div>只查一次 · 期末权益<strong>249.75 U</strong></div><div>相对 B 的净改善<strong>+34.07 U</strong></div><div>账户净胜率<strong>45.00%</strong></div><div>最大回撤<strong>60.16%</strong></div><div>双倍成本剩余<strong>57.28 U</strong></div></div>
<a href="#cash">账户结果</a><a href="#why">19 笔复查</a><a href="#stress">延迟和漏单</a><a href="#risk">回撤与成本</a><a href="#data">证据和复算</a>
</header>
<section id="cash"><h2>01　同一笔 100 U，改变一条规则</h2>
<p>沿用多空合并模拟户，主段为北京时间 2025 年 1 月 1 日至 2026 年 11 月 30 日，共 699 天。所有结果含假设手续费、滑点和已结资金费，默认不算返现。下表金额单位为 USDT。</p>
<p>本轮直接对照是 B。它在上轮 A 的多单规则上增加两币近一小时同涨和前高空间检查。U、M、S 各自从 B 出发，只改 ETH 直接快速破位空单。A、B、G、D 沿用上轮账本核对。</p>
{table('版本 期末 净赚 最低权益 最大回撤 赢/总 净胜率 月均单 最高月单 双倍期末',(range1(n) for n in seq))}
<p class="call"><b>U 的优势是部分亏单少亏。</b> 同样的 200 笔，B 和 U 都赢了 90 笔。5 笔提前平仓仍是亏单，按各自账户实际手数合计改善 20.30 U，其他 195 笔进出时刻相同，因权益和手数变化再多赚 13.77 U。ETH 快速空单本身由亏 39.73 U 缩小到亏 29.86 U。</p>
<p>预先选定的主检验是 M，U 只是对照之一。S 的回撤比例有所降低，最低权益却从 89.62 U 降至 66.52 U。按原约定，没有方案通过。主段所有新版本都没达到多空合并净胜率 75% 和每月最少 40 笔。</p>
<h3>不同年份重新放入 100 U</h3>
{table('版本 2023 2023双倍 2024 2024双倍 主段 主段双倍 12月前25天 近期双倍',(window(n) for n in seq))}
<p class="note">2023 段自 1 月 5 日零点到 12 月 31 日零点前，2024 覆盖全年，近期指 2026 年 12 月 1 日至 25 日。另从 12 月 26 日 20:00 独立模拟至 27 日 18:00 前，22 小时各组均无开仓，胜率无法计算。旧行情在此前研究中已使用。</p></section>
<section id="why"><h2>02　同一手数提前退出，究竟省了多少钱</h2>
<p>把 B 的原仓位固定，只改变某一笔的平仓时间，其他交易不动。四段不重叠的历史共 76 笔 ETH 快速空单。19 笔在原退出前满足条件。下图一条代表一笔，正值为少亏或多赚，负值为损失扩大或放走利润。各段本金独立，下图和下面各笔的和只作归因。</p>
{graph()}
<p>第 5 分钟触发的 7 笔，6 笔少亏，1 笔原本小赚变成亏钱，提前退出后 7 笔全部亏损。原手数合计从 −55.80 U 变成 −33.76 U，差额按未四舍五入的值计算为 +22.03 U。只看主段 5 笔则为 +22.88 U。第 10 或 15 分钟才触发的 12 笔却合计损失 45.67 U，主段 4 笔损失 46.06 U。</p>
<p>2025 年 4 月 7 日 11:45 的信号最能说明代价。前低为 1536.89，10 分钟后收盘 1542.99，再过一分钟仍在 1542.35。此时按原手数平仓会亏 7.29 U，原规则继续持有到 14:44 主动止盈赚 33.58 U，差额 −40.86 U。</p>
<details><summary>展开 19 笔明细，按首次收回时间排序</summary>
{table('信号时刻 第几分 前低 判定收盘 复核标记 原退出 原净额 早退出净额 影响',(disp(i) for i in w))}</details>
<h3>按每笔保证金 5 U 折算，再检查极端交易</h3>
{table('分组 首次收回 触发/总计 改善笔 盈转亏 原手数变化 折5合计 去最佳后 触发均值 均值重采样区间',(reduction((k,typ,c)) for typ,c in [('快速','常规'),('快速','双倍'),('普通','常规')] for k in ['5','稍晚','任意']))}
<p class="note">折算值 = 每笔原手数变化 × 5 ÷ 原实际保证金。仅按退出时间重估，未改变入场、目标门槛或后续手数。最后一列按信号日整日有放回抽样 20,000 次，列出折算后每笔均值的 2.5% 和 97.5% 分位数。日期过少、跨日相关和历史反复选择均限制解释力。普通破位仅作价格对照，前低取两根确认线之前的 20 根 15 分钟线，快速破位取一根信号线之前的 20 根。</p>
<p>第 5 分钟常规成本只有 7 个信号日。双倍成本下触发均值的重采样范围含负数。普通破位 112 笔中只有 1 笔在第 5 分钟触发，不能把这条规则推广到所有空单。</p></section>
<section id="stress"><h2>03　晚一分钟，或者漏掉后续盈利单</h2>
<p>以下重跑整个账户。每次平仓后重新考虑可用仓位、实际手数与后续信号。各类变化统计笔数和 U 金额。改时包含入场或出场时间改变，信号时刻相同。</p>
{table('对照B 新增笔/影响 取消笔/影响 改时笔/影响 同刻笔/影响 期末差',(move(n) for n in 'UMS'))}
<h3>只把新退出推迟一分钟</h3>
{table('窗口 B U U延迟 M M延迟 B双倍 U双倍 U延迟双倍',(late(g,h) for g,h in [('carry','699 天'),('y23','2023'),('y24','2024'),('recent','12 月前 25 天')]))}
<p>主段 U 延迟后剩 244.17 U，仍高于 B。2024 年 U 从 68.35 U 降到 62.23 U，落到 B 的 66.99 U 以下。延迟没有同时施加到所有委托，只是检查新增退出对时点的敏感性。</p>
<h3>假设两笔新机会没成交</h3>
{table('版本 原期末 错过1月27日 错过4月7日 都错过 相对B',(loss(n) for n in ['B','U','M','M2']))}
<p>M 释放了仓位，随后接到 2025 年 1 月 27 日 14:00 和 4 月 7 日 14:30 的两个新信号，合计赚 47.61 U。两笔都错过，期末就从 246.71 U 降至 182.26 U。B、U 原来就没有这两笔。所选信号来自事后观察，不能当作未来漏单概率。</p>
<details><summary>每次只取消一次提前退出，重新模拟主段</summary>
{table('版本 有影响次数 期末 最低期末 最高期末 最低期末相对B',(one(n) for n in ['U','U2','M','M2']))}
<p>U、M 常规与双倍成本实际触发过的信号时刻取并集，共 9 个。每次只关闭其中一个信号的提前退出，剔除对当前版本没有影响的情形，逐个重跑。</p></details></section>
<section id="risk"><h2>04　守住本金，仍然是最大的难题</h2>
{table('版本 峰值时刻 峰值 谷底时刻 谷底 ETH空贡献 BTC空贡献 回撤',(peak(n) for n in 'BUMS'))}
<p class="warn">U 在主段从 442.26 U 一路回撤到 176.22 U，约 60%。这和全程最低权益 89.62 U 是两个指标。前者从此前高点计算，后者只看绝对数值。U 在 2023 年段更是从 100 U 剩下 24.17 U。</p>
{table('版本 笔均净 持仓时间 双仓时间 盈利月 最差重置月末 毛额 手续费 滑点 资金费 返现后期末 返现后胜率',(range2(n) for n in 'BUMS'))}
<p>盈利月来自连续账户月末含浮盈亏权益。最差重置月末为 23 个月分别以 100 U 空仓开始，挑最差的月末，不能相乘。手续费返现 65% 仅做账后加回，不影响手数或信号，实际返现资格和结算未核验。U 即使按该比例加回，2023 和 2024 两段期末也仅为 34.24 U 和 88.60 U。</p>
</section>
<section id="data"><h2>05　复查口径和可复算文件</h2>
<p>每笔按开仓前含浮盈亏权益的 5% 作保证金预算，100 倍全仓，合约数量向下取整，最多同时两仓，同币不重复。主动止盈净额下限为 max(4 U, 80% × 实际保证金)。所有版本保留原止损和退出顺序，新增的结构失效退出可能亏损。每边假设手续费 0.05%、滑点 0.06%，双倍测试同时翻倍，资金费按历史结算。无真实订单、无账户改动。</p>
<p>U 在快速破位信号收盘后第 5 分钟，检查已收完的标记价收盘是否回到前低或以上。第 6 分钟执行时若标记开盘仍在前低或以上，按该分钟成交 K 线开盘加不利滑点平仓。M 对第 10、15 分钟再做同样的检查。S 在开仓前比较信号 K 线之前一小时标记价振幅与再前 24 个小时的中位数，前者更高则跳过。三版都先执行原止损、移动保护、止盈、反向和到期退出。</p>
<p>使用本机 OKX 永续历史快照。公开接口字段见 <a href="https://www.okx.com/docs-v5/en/">OKX API 文档</a>。标记价和成交价分开，分钟线无法确认逐笔成交顺序、盘口深度或真实滑点。持仓压力按研究引擎的名义价值 × (0.004 + 单边费率) 模拟，未验证交易所实际强平、保证金分档、费率或交易可行性。</p>
<p>主回放 392 个账户窗口、7,685 条交易记录。其中 224 个对照窗口、4,381 笔与上轮一致。追加压力复算 94 个账户窗口、14,502 条交易记录。各组大量复用同一历史，不能用汇总笔数充当独立样本量。只把 U 留作下一次新行情对照，保持现有云端不变。</p>
<p>{anchors('版本对照.csv 原手数对照.csv 同手数汇总.csv 延迟与漏单.csv 换单影响.csv 换单明细.csv 峰谷.csv 峰谷明细.csv 账户核对.csv 所有交易.csv 月末权益.csv 波动过滤.csv')}</p>
<p>{anchors('研究约定.md 复核约定.md 延迟与漏单.md 复算说明.md')}</p>
</section></main></body></html>"""
class Links(HTMLParser):
 def handle_starttag(self,t,a):
  if t!='a':return
  h=dict(a)['href']
  if h.startswith('#'):assert 'id="'+h[1:]+'"' in html
  elif not h.startswith('https:'):assert (root/h).is_file(),h
p=Links();p.feed(html);p.close()
assert html.count('<table>')==html.count('</table>')==10
emit(root/'ETH破位后平空复查.html',html.encode())
print('PASS report',len(acct),len(deals),len(stress),len(w),len(html.encode()))
