from pathlib import Path
import os,sys,csv,html
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError()
def read(k):
 with open(k+'.csv',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def table(head,rows):
 return '<div><table><thead><tr>'+''.join('<th>'+html.escape(v)+'</th>' for v in head.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
r={(i['group'],i['n']):i for i in read('账户对照')}
q={(i['group'],i['rule'],i['delay']):i for i in read('价格路径分组')}
def v(n,k,g='month'):
 a=r[g,n][k]
 return '—' if a=='' else f'{float(a):.2f}'
def text(n,k,g='month'):return r[g,n][k]
def trials(ns):
 return table('方案 复核数 成交 盈利 毛盈亏 费用与滑点 净盈亏 假设返65%后 去掉最大盈利后',[[n+' '+text(n,'name'),text(n,'signals') or '—',text(n,'fills'),text(n,'green'),v(n,'gross'),f"{float(text(n,'fee'))+float(text(n,'slip')):.2f}",v(n,'added'),v(n,'added65'),v(n,'dropBest')]for n in ns])
def portfolio(ns):
 return table('方案 月均余额 相对D 净胜率 总笔数 盈利月 最差月末 月内最大回撤 有仓时间 双倍成本余额 假设返65%余额',[[n+' '+text(n,'name'),v(n,'balance'),v(n,'vsD'),v(n,'winPct')+'%',text(n,'count'),text(n,'positive'),v(n,'worst'),v(n,'dd')+'%',v(n,'heldPct')+'%',v(n+'2','balance'),v(n,'reb65')]for n in ns])
def validation(ns):
 return table('新增分支净额 新增60天 2023年9至10月分期 2023年末分期 2024分期 2025分期 2026前22期',[[n+' '+text(n,'name')]+[text(n,'fills',g)+'笔 / '+(v(n,'added',g) if int(text(n,'fills',g)) else '无成交')for g in ['holdNew','holdOct','hold23','year24','dev','check']]for n in ns])
def path(g):
 rows=[]
 for name,delay in [('浅','5'),('较深','5'),('浅抬高','10'),('浅未抬高','10'),('浅抬高缩量','10'),('浅抬高未缩量','10'),('浅收复','10'),('浅未收复','10')]:
  i=q[g,name,delay]
  rows.append([name,delay,i['events'],i['firstUp'],i['firstDown'],i['neither'],i['symUp'],i['symDown'],i['symNone'],i['symShort'],f"{float(i['fixedNet']):.2f}"])
 return table('分组 观察分钟 候选 关口先上 关口先下 关口未触 下单价先上 下单价先下 下单价未触 数据不足 定时净额',rows)
c=read('全部候选');z=read('交易账本');logs=read('开仓复核')
assert len(r)==216 and len([i for i in c if i['g']=='month'])==236
for (g,n),row in r.items():
 a=[i for i in z if i['g']==g and i['n']==n] if g=='month' else []
 if g=='month':
  assert abs(sum(float(i['net'])for i in a)/23+100-float(row['balance']))<1e-6
  assert all(float(i['net'])>=max(4,float(i['margin'])*.8)-1e-6 for i in a if i['why']=='主动止盈')
for i in q.values():
 assert int(i['events'])==sum(int(i[k])for k in ('firstUp','firstDown','tie','neither','short'))==sum(int(i[k])for k in ('symUp','symDown','symTie','symNone','symShort'))
assert v('S','added')=='-41.33' and v('C','added')=='-58.37'
ns='HDJRSFPVCABI'
from html.parser import HTMLParser
import io
sample=[i for i in z if i['n']=='I' and i['type']=='tap' and i['g']=='month']
assert len(sample)==8 and sum(float(i['net'])>0 for i in sample)==6
for fn,rows in [('八笔较深回落',sample),('自然月候选',[i for i in c if i['g']=='month'])]:
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 f=Path(fn+'.csv');b=s.getvalue().encode('utf-8-sig')
 if '--check' not in sys.argv:f.write_bytes(b)
 assert f.read_bytes()==b
h=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BTC 试探前高后的回落</title>
<style>body{{background:#f1f4f4;color:#162d39;font:16px/1.75 system-ui,"Microsoft YaHei",sans-serif;margin:0}}main{{max-width:1060px;margin:auto;padding:4vw;background:white}}header{{background:#103042;color:white;padding:24px;border-radius:14px}}small{{color:#b3dedb}}h1{{font-size:clamp(23px,4vw,34px);line-height:1.35}}h2{{font-size:21px;color:#12665e;margin-top:36px}}b{{color:#a23b2c}}div{{overflow:auto}}table{{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px;font-variant-numeric:tabular-nums}}td,th{{text-align:right;border-bottom:1px solid #d9e5e8;padding:9px}}th{{background:#edf4f4}}td:first-child,th:first-child{{text-align:left}}code{{word-break:break-all}}aside{{border-left:4px solid #bb583f;padding:12px;background:#fff6ed}}a{{color:#09665f}}li{{margin:8px 0}}</style>
<main><header><small>历史模拟 · BTC 多单 · 北京时间 · 2026 年 12 月 27 日</small>
<h1>触碰前高后回落，怎样区分调整和失败？</h1>下一根五分钟收盘有没有抬高，能帮助判断价格能否守住原关口。等到收复关口再买，剩余涨幅常常不够。扩大入场范围后，23 个月均值上，六种预先设定的新规则均落后于不加单的对照。继续保留原账户。</header>
<h2>一、方向判断与下单收益分开看</h2>
<p>2025 年 1 月至 2026 年 11 月共 236 次候选。125 次浅回落里，下一根收盘抬高 63 次，其中 11 次先跌至关口下方 1 个 ATR。其余 62 次未抬高，36 次先跌至下方。前者为 17.46%，后者为 58.06%。2024 年分期的对应数为 13/48 和 43/57。这是按关口观察的关联，不能提前知道下一根怎么收。</p>
<p>以两种起点分别观察接下来 60 分钟。关口组看前高上下各 1 个 ATR，按观察完成时计时。下单价组等一分钟，以当时标记开盘价上下各 1 个 ATR 为界。均按先触及哪个方向计，不等同于盈利。观察 5 分钟组和 10 分钟组嵌套，不能相加。定时净额假设每个候选都以 500 U 名义仓位持有 60 分钟，按成交价加双边费用、滑点、资金费，忽略止损和仓位冲突。</p>
{path('month')}
<aside>浅回落后收复关口的 46 次中，按关口量，25 次先上、5 次先下。按下单时点等距量，13 次先上、20 次先下。第一个指标看起来很好，部分原因是判断时价格已涨过关口。实际 C 账户 27 笔新交易中仅 9 笔盈利。</aside>
<details><summary>展开 2024 年对照</summary>{path('year24')}</details>
<h2>二、把新增交易单列</h2>
<p>下表只算 BTC 新增分支。D 移除直接突破做多，保留回踩及其他方向。R 至 C 都从 D 起步。J 是旧版特定量速和收盘位置等条件的重放，允许第 6 分钟才触及，不是 R 至 C 的严格子集。各方案独立运行，会相互挤占原有交易机会，所以全账户增量与新增交易之和可能不同。金额均为 U。</p>
{trials('JRSFPVC')}
<p>所有回落组 R 共 236 次候选，36 次因已有持仓或待处理信号等冲突放弃，95 次未通过价格复核，成交 105 笔。S 浅回落 44 笔，毛收益 13.97 U，手续费和滑点合计 54.90 U，再计资金费后净亏 41.33 U。V 缩量抬高在 2024 年赚 30.97 U，23 个自然月亏 53.43 U，跨时段未复现。与 S 都成交的 10 个 V 信号，S 净亏 6.34 U，V 净亏 28.73 U。该对照按信号配对，账户权益和数量可能不同。</p>
<h2>三、完整账户与双倍成本</h2>
<p>多空合并，每个自然月重置 100 U。同一币种只持一个方向，BTC 和 ETH 最多两仓。下表每月独立计算，净胜率按净赚笔数除以全部平仓，回撤包含浮盈亏。H 是此前研究基准，D 是本轮新增交易的对照。每组都保留原退出规则。数值不代表线上账户表现。</p>
{portfolio('HDJRSFPVC')}
<p>上轮 J 的三笔全胜得到复现，但其 23 个月账户只有 8 个盈利月。删除最好月，月均 98.01 U。双倍成本下均值 87.67 U。J 与 D 的交易结果差异集中在极少数信号，不能推广。</p>
<h2>四、追加检验前高形成的时间</h2>
<p>看到旧行情分组后，额外比较较深回落 F 之前的最高价最近出现于至少 30、60、120 分钟前，分别记为 A、B、I。以当前 15 分钟起点减去前 5 小时内最近一次最高价的分钟开始时刻。属于事后探索，只有新增 60 天没有参与门槛选择。</p>
{trials('ABI')}
{portfolio('ABI')}
<p>I 新入场 8 笔中 6 笔盈利，净赚 10.18 U。双倍成本为 2 胜、净亏 3.19 U。完整账户月均 {v('I','balance')} U，去掉最佳月份为 {v('I','omit')} U。去掉盈利最大的 10.82 U 那笔后，分支合计亏 0.64 U。2024 年 5 笔合计赚 5.38 U，去掉最好一笔也转亏。完整账户净胜率 44.80%，月最多 23 单。12 个版本的 23 个自然月内，单月最高为 31 单，均未达到 40 单或 75% 净胜率。</p>
{table('开仓 平仓 原因 净收益U',[[i['entry'],i['exit'],i['why'],f"{float(i['net']):+.2f}"]for i in sample])}
<h2>五、换时间段后的表现</h2>
<p>按 15 天为一期，只列新增分支的笔数与净盈亏。各时段期数分别为 4、4、4、24、24、22，覆盖不满完整年份，与月度结果重叠，不累计。另保留 2026 年 12 月 1 至 15 日、16 至 25 日两期。新增历史留出为 2023 年 7 月 4 日至 9 月 2 日零点前，没有用来调参。没有成交时无法验证。</p>
{validation('JRSFPVCABI')}
<p>新增 60 天共 5 个候选，R 成交 2 笔合计亏 12.06 U，J、S、V、I 均没有新增成交。样本无法确定小样本盈利能否重复。后续检验可把“前高间隔至少两小时”固定下来等待新行情，不能把一次命中的阈值当作稳定规律。</p>
<h2>六、计算规则及自查</h2>
<ul><li>固定每个 15 分钟时段之前 20 根完整 15 分钟标记价最高点 K、14 根平均真实波幅 A，A / 前收在 0.33% 至 1.5% 之间。BTC 最近完整小时收盘位于 24 小时区间上部 35%，在上行 EMA20 之上。上一根 15 分钟收盘和本段开盘都低于 K，头 5 分钟最高触及 K 且收盘在 K−A 至 K 之间。首次指该窗口内首次触及，每次合格事件后 60 分钟内去重，无法保证更早时段没有试探。</li>
<li>回落深度 = (K − 首 5 分钟收盘) / A。≤0.25 算浅，超过 0.25 至 1 算较深。R 两者都做，S 只做浅，F 只做较深。第 6 分钟复核仍在对应区间才执行。A、B、I 沿用 F 并限制前高形成时间。</li>
<li>P、V、C 都只看浅回落。第 2 根 5 分钟收盘高于第 1 根为 P，V 再加第 2 根总成交量较少，C 要求第 2 根收盘高于 K。第 11 分钟报价须高于首根收盘、不超过 K+0.5A，C 还须保持高于 K。各组顺向偏移不超过 0.5A，绝对偏移不超过最近确认收盘的 0.5%。J 沿用上轮门槛，详情见原研究包 edgeLong。</li>
<li>100 倍全仓模拟，按下单前权益 5% 预算向下取整。主动止盈须满足原价位条件，净额至少为 4 U 与实际初始保证金 80% 的较大者。止损、移动保护和到期退出沿用旧版。手续费每侧 0.05%，滑点每侧 0.06%，双倍组两项都翻倍，按重新模拟的成交和退出记录结算。返佣为假设期末一次性返还手续费 65%，没有验证实际到账。资金费使用历史结算率及上一分钟标记收盘。价格判断看标记价，模拟成交看成交行情的分钟开盘价。无法还原真实盘口、订单流、秒级顺序或强平。</li>
<li>新增 OKX 公开历史行情每币含预热 86,880 分钟，核对五分钟成交量和 OHLC、182 个资金费时点。39 个 ETH 时间戳延后 1 至 3 秒，归入对应整分钟，未与开平仓冲突。独立 Python 从分钟数据复算候选、执行条件、净额、浮动权益及最大回撤。旧基准 H、D、J 与此前结果逐笔相同。原始基础信号和退出没有全部另写第二套引擎。价格路径若同分钟双触或观察不足分别记录，不能取较有利结果。重复样本不当作独立交易。</li>
<li>汇总共 {len(read('逐期余额'))} 个账户窗口、{len(z)} 条模拟交易、{len(c)} 条候选记录和 {len(logs)} 条开仓复核。代码和原始缓存都在压缩包。解压后根目录用 Python、NumPy、Node.js 运行 <code>python -B -X utf8 tap/check.py</code>，加 <code>--all</code> 可重放全部 JS。改动为 tap 下的独立副本和 patch。未修改 edgeLong，回到上一版可运行 <code>python -B -X utf8 edgeLong/check.py</code>。</li></ul>
<p><a href="自然月候选.csv">236 个候选</a>　<a href="八笔较深回落.csv">8 笔较深回落</a>　<a href="价格路径分组.csv">价格路径分组</a>　<a href="账户对照.csv">账户对照</a>　<a href="交易账本.csv">完整账本</a></p></main></html>"""
class Test(HTMLParser):
 def handle_starttag(self,t,a):
  if t=='a':assert Path(dict(a)['href']).exists()
Test().feed(h)
f=Path('压力位试探与回落.html')
if '--check' not in sys.argv:f.write_bytes(h.encode())
assert f.read_bytes()==h.encode()
print('PASS report',len(z),'trades',len(c),'events',len(logs),'attempts',len(h.encode()),'bytes')
