from stats import *
from html import escape
from html.parser import HTMLParser
import json,math
C=ix(read('连续账户'),lambda i:i['n']);Y=read('连续月末');B=read('连续交易');O=ix(read('漏单压力'),lambda i:i['n'])
mon={n:[i for i in Y if i['方案']==n] for n in C}
def v(n,k,g='主样本'):return summ[g,n][k]
def num(x):
 if x==None:return '—'
 if isinstance(x,float):return f'{x:.2f}'
 return escape(str(x))
def pct(x):return num(x)+'%'
def table(head,rows):
 h=''.join('<th>'+escape(k)+'</th>' for k in head.split())
 res='<div class="scroll"><table><thead><tr>'+h+'</tr></thead><tbody>'
 for row in rows:
  assert len(row)==len(head.split()),row
  res+='<tr>'+''.join('<td>'+num(x)+'</td>' for x in row)+'</tr>'
 return res+'</tbody></table></div>'
def caption(n):return n+' · '+labels[n]
def plot():
 svg='<svg viewBox="0 0 860 305" role="img" aria-label="连续模拟月末权益，单位 USDT">'
 for val in range(0,201,50):
  y=260-val*1.18
  svg+=f'<path d="M58 {y}H793" stroke="{("#698682" if val==100 else "#e1e7e6")}" stroke-dasharray="4 3"/><text x="44" y="{y+5}" text-anchor="end">{val}</text>'
 for j,label in [(0,'起始'),(3,'25/03'),(6,'06'),(9,'09'),(12,'12'),(15,'26/03'),(18,'06'),(21,'09'),(23,'11')]:
  svg+=f'<text x="{58+j*31.8}" y="288" text-anchor="middle">{label}</text>'
 for n,col,adj in [('V','#8e668e',14),('A2','#c2462b',-10),('A','#007764',4)]:
  z=[100]+[r['月末权益'] for r in mon[n]]
  pts=[(58+j*31.8,260-y*1.18) for j,y in enumerate(z)]
  d=' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)
  svg+=f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="3" stroke-linejoin="round"/>'
  for j,(x,y) in enumerate(pts):
   svg+=f'<circle cx="{x}" cy="{y}" r="3.4" fill="{col}"><title>{n} {mon[n][j-1]["月份"] if j else "起始"} · {z[j]:.2f} U</title></circle>'
  svg+=f'<text x="800" y="{pts[-1][1]+adj:.1f}" style="fill:{col}">{z[-1]:.2f}</text>'
 return svg+'</svg>'
car=table('方案 笔数 赢单 净胜率 月均单 月最多 期末U 最低权益 最大回撤 双倍期末 双倍回撤',[[caption(n),int(C[n]['count']),int(C[n]['win']),pct(pc(C[n]['win'],C[n]['count'])),C[n]['count']/23,int(max(i['开单'] for i in mon[n])),C[n]['eq'],C[n]['low'],pct(C[n]['dd']),C[n+'2']['eq'],pct(C[n+'2']['dd'])] for n in 'VDTA'])
months=table('月份 V期末 D期末 T期末 A期末 A变化 A开仓 A月末持仓 A双倍期末',[[i['月份'],*[mon[n][j]['月末权益'] for n in 'VDT'],i['月末权益'],i['变化'],int(i['开单']),int(i['留仓']),mon['A2'][j]['月末权益']] for j,i in enumerate(mon['A'])])
top=sorted([i for i in B if i['n']=='A'],key=lambda i:-i['net'])[:2]
cost=table('连续方案 价差毛额 手续费 滑点 资金费 净盈亏 期末 返60%假设 返65%假设',[[n,sm([r for r in B if r['n']==n],'gross'),i['fee'],i['slip'],i['fund'],i['net'],i['eq'],i['eq']+.60*i['fee'],i['reb']] for n in ['V','D','A','A2','T'] for i in [C[n]]])
def tab(codes):
 return table('方案 均末U 中位末 最差月末 盈利月 净胜率 月均单 最多单 二试赢/总 二试净 最差回撤 双倍均末',[[caption(n),v(n,'均末'),v(n,'中位末'),v(n,'最低末'),v(n,'正收益期'),pct(v(n,'净胜率')),v(n,'每期单'),int(v(n,'最多单')),f"{v(n,'二试胜')}/{v(n,'二试数')}",v(n,'二试净'),pct(v(n,'最差回撤')),v(n+'2','均末')] for n in codes])
def direction(n,selected):
 out=[]
 for coin,d in [('BTCUSDT',1),('ETHUSDT',1),('BTCUSDT',-1),('ETHUSDT',-1)]:
  z=[i for i in selected if i['n']==n and i['s']==coin and i['d']==d]
  out.append([coin[:3]+('多' if d==1 else '空'),len(z),win(z),*[sm(z,k) for k in ['gross','fee','slip','fund','net']]])
 return table('方向 笔数 净赢 毛额 手续费 滑点 资金费 净额',out)
drops=table('漏掉的信号 成交数 期末U 最大回撤 双倍期末',[[nm,int(O[n]['count']),O[n]['eq'],pct(O[n]['dd']),O[n+'2']['eq']] for n,nm in [('A','不漏'),('X','只漏 3 月多'),('J','只漏 1 月空'),('O','两笔都漏')]])
cross=table('方案 2023半月 2024半月 2025整月 2026前11月 12月前25天 该25天双倍',[[caption(n),*[v(n,'均末',g) for g in ['2023','2024','2025','2026','最近25天']],v(n+'2','均末','最近25天')] for n in 'DVskpgUZEGAFTL'])
diff=table('方案 对比 改善月 更差月 平均差 去掉最佳差月份 95%下界 95%上界',[[caption(n),which(n),*[v(n,k) for k in ['改善期','变差期','配对差','去最好一期','差下界','差上界']]] for n in 'VskpgUZEGAFTL'])
detail=table('进场 退出 净额 最高可平 门槛 低点止损净 回吐保护净 归类',[[i[k] for k in ['入场','退出','净额','最高净','门槛','V 结构低点','V 达标后回吐','结论']] for i in longs])
case=table('规则 止损价 平仓时刻 退出 净额',[[n,r['stop'],r['exit'],r['why'],r['net']] for n in ['V','V2','k','k2','s','s2'] for r in R['2023',n] if r['entry']=='2023-01-14 06:41' and r['type']=='tap'])
def links(names,ext='csv'):return ' '.join(f'<a href="{k}.{ext}">{k}</a>' for k in names.split())
codes15=table('方案 配对二试 赢变亏 亏变赢 不同时点退出影响 新增成交影响 消失成交影响 其他变动 总影响',[[caption(n),*[ar[k] for k in ['配对二试','胜转负','负转胜','改出场合计','新增影响','消失影响']],ar['同进出仓位变化']+ar['入场变动'],ar['总差']] for n in 'skpgUZA' for ar in [attr['主样本',n]]])
assert len(longs)==31 and sum(i['结论']=='未达门槛且亏损' for i in longs)==19 and len(events)==434
assert max(v(n,'最多单') for n in codes)==32 and max(v(n,'净胜率') for n in codes)==v('Z','净胜率')
assert all(len(mon[n])==23 and abs(mon[n][-1]['月末权益']-C[n]['eq'])<1e-6 for n in C)
assert len(ac)==3234 and len(tr)==33210 and len(B)==2283 and len(read('漏单逐单'))==1680
assert len([r for r in mon['A'] if r['变化']>0])==9
loss=sum(r['net'] for r in B if r['n']=='A' and r['d']==1)
a=attr['主样本','g']
html=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>潮汐研究 · 多单为什么亏，以及止盈能否补救</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f2f5f3;color:#183737;font:16px/1.75 "Microsoft YaHei",sans-serif}}main{{max-width:1150px;margin:auto;padding:22px}}
header,section{{padding:26px 32px;background:white;border-radius:16px;margin-bottom:16px;border:1px solid #dfebe7}}header{{background:#103d40;color:white}}h1,h2,h3{{line-height:1.4;margin:8px 0 14px}}h1{{font-size:clamp(24px,4vw,36px)}}h2{{font-size:22px}}h3{{font-size:17px;margin-top:24px}}p{{margin:10px 0 16px}}small{{color:#557271}}header small{{color:#b2e4da;letter-spacing:1px}}
a{{color:#00695e;text-underline-offset:4px;margin-right:10px}}nav a{{color:#c6f9eb;white-space:nowrap}}.scroll{{overflow-x:auto;margin:12px 0 16px}}table{{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px;text-align:right;font-variant-numeric:tabular-nums}}td,th{{border-bottom:1px solid #dce6e3;padding:8px 12px}}th{{background:#e8f1f0}}td:first-child,th:first-child{{text-align:left}}tr:hover{{background:#f1fcf8}}.warn{{border-left:4px solid #cd643a;padding:12px 16px;background:#fff4eb}}summary{{cursor:pointer;color:#00695e;font-weight:bold}}text{{font-size:14px;fill:#4e6368}}svg{{width:100%;min-width:595px}}.legend{{font-weight:bold;font-size:14px}}.legend span{{margin-right:20px}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}.cards b{{font-size:28px;display:block}}.cards div{{background:#205053;padding:14px;border-radius:8px}}.cards span{{font-size:13px}}@media(max-width:650px){{main{{padding:10px}}header,section{{padding:18px}}.cards{{gap:5px}}.cards div{{padding:8px}}.cards b{{font-size:19px}}.cards span{{font-size:12px}}}}@media print{{body{{background:white}}main{{max-width:none;padding:0}}.scroll{{overflow:visible}}td,th{{font-size:9px;padding:3px}}section{{padding:10px}}tr,svg{{break-inside:avoid}}}}
</style></head><body><main>
<header><small>潮汐研究　·　2026-12-27　/　历史模拟　/　北京时间</small>
<h1>多单为什么亏，改止损和止盈能补救吗？</h1>
<p>在 23 个月的独立月测试里，BTC 二试多单有 21 笔亏损，其中 19 笔从未达到主动止盈线。改出场时机很难挽救这批入场。过滤部分直接突破多单后，连续账户有改善，但仍过不了成本和回撤检查。</p>
<div class="cards"><div><span>筛选版连续期末</span><b>{C['A']['eq']:.2f} U</b></div><div><span>最大回撤</span><b>{C['A']['dd']:.2f}%</b></div><div><span>双倍成本期末</span><b>{C['A2']['eq']:.2f} U</b></div></div>
<p>上面三项来自同一段 699 天历史，期初 100 U。筛选版是看过盈亏后追加的探索。未部署，未接真实资金。</p>
<nav><a href="#carry">连续账户</a><a href="#entry">亏损拆解</a><a href="#exit">止损止盈</a><a href="#compare">分期复核</a><a href="#sources">复算材料</a></nav></header>
<section id="carry"><h2>01　如果只放一次 100 U</h2>
<p>2025 年 1 月 1 日至 2026 年 12 月 1 日零点前，跨月延续仓位、信号与余额。D 保留原有回踩、回调和空单等，但不新增 BTC 二次试探做多。V 在 D 上增加量价筛选后的二试多单。A 在 D 上同时跳过 ETH 快速和普通直接突破做多。T 在 V 上跳过这两类 ETH 多单。A、T 都保留 ETH 回踩和空单。</p>
{car}
<div class="legend"><span style="color:#007764">● A 筛选版</span><span style="color:#8e668e">● V 量价二试</span><span style="color:#c2462b">● A 双倍成本</span></div><div class="scroll">{plot()}</div>
<small>图为月末标记权益。回撤按分钟标记权益从历史高点向下计算，月末折线看不到月内低点。最低权益为绝对金额，最大回撤从当时峰值算起。双倍成本包含手续费和滑点，资金费不翻倍。</small>
<p class="warn">A 共 213 笔，95 笔净盈利，净胜率 44.60%。每月平均 9.26 单，最多 16 单。23 个月只有 9 个月权益上升。2025 年 3 月末有 155.88 U，4 月末降到 92.71 U。尚未达到净胜率 75% 和每月合计 40 笔的要求。</p>
<details><summary>展开 23 个月的余额和开仓数</summary>{months}</details>
<h3>筛选版主要在哪里赚钱</h3>{direction('A',B)}
<p>A 的多单净额合计 {loss:.2f} U。收益主要来自空头，特别是 ETH 空单。最赚钱的多单为 2026 年 3 月 1 日 04:51 的 ETH 回踩，赚 {top[0]['net']:.2f} U。第二笔为 2026 年 1 月 31 日 22:46 的 ETH 突破空，赚 {top[1]['net']:.2f} U。两笔共赚 {sm(top):.2f} U，超过全期净收益。只从原利润中扣除两笔会忽略仓位变化，所以下表重新从头运行。</p>
{drops}<p>按常规 A 的事后排名排除特定信号，双倍成本也排除同样的两笔。后续资金、手数、开仓和平仓全部重算。该试验只看收益集中度，不是可事前识别的跳单规则。实际可能漏掉大单的概率无法从这两笔估算。</p>
<h3>把手续费、滑点和返现分开看</h3>{cost}
<p>常规假设每边手续费 0.05%、滑点 0.06%。净额为价差毛额减双边费滑再加带符号资金费。返现仅按期末一次加回实付手续费的 60% 或 65%，不返滑点、不滚仓、未验证资格和到账。双倍成本同时改变成交价、止损、后续仓位和交易次数。各项从未四舍五入的账本计算。</p></section>
<section id="entry"><h2>02　把入场亏损和交易成本拆开</h2>
<p>这里改用每月从 100 U 开始的 23 次独立试验，方便对齐同月的不同策略。以下合计是各独立试验相加，不能当成一个 100 U 账户的累计收益。V 共 369 笔，159 笔盈利。</p>
{direction('V',R['主样本','V'])}
{table('V多单信号 笔数 赢 毛额 费 滑点 资金费 净额',[[r['币'][:3]+' '+{'breakout':'突破','fast':'快速突破','retest':'回踩','pullback':'回调','tap':'二试'}[r['信号']],*[r[k] for k in ['数','盈利','毛','手续费','滑点','资金费','净']]] for r in bytype if r['组']=='主样本' and r['代号']=='V' and r['方向']=='多'])}
<p><b>BTC 二试多。</b>31 笔中仅 10 笔净赢，原始价差合计已亏 39.91 U，手续费 16.73 U、滑点 20.07 U，资金费再扣 0.39 U，合计亏 77.09 U。即使不计费滑，原有进出场组合仍亏钱。这里没有单独证明亏损由哪一个信号变量造成。</p>
<p><b>ETH 直接突破多。</b>快速和普通两类合计 125 笔。两类毛额都为正，净额都为负。回踩多单 17 笔却净赚 15.87 U，所以追加试验只跳过两类直接突破，其他信号保留。该选择用过本样本结果，存在事后挑选偏差。</p>
<p><b>达到门槛后又亏的两笔。</b>2026 年 2 月 2 日 20:06 进场，最高可平净额 4.99 U，移动保护出场亏 0.22 U。3 月 1 日 04:51 进场，最高 5.02 U、门槛 4.61 U，最终止损亏 7.82 U。两笔都没能在原退出前连续两次达到门槛。最高值只是按当时分钟报价估算，不能倒选成交。</p>
<details><summary>查看 31 笔 BTC 二次试探多单，包括 21 笔亏损</summary>{detail}</details></section>
<section id="exit"><h2>03　改止损和止盈有没有用</h2>
<p><b>结构低点太近。</b>把止损放在首试到二试之间的最低标记价下方一跳，原来赚钱的 10 笔里有 6 笔变亏，没有一笔由亏变赢。2025 年 5 月 8 日 05:46 的一单从赚 7.85 U 变成亏 2.34 U。连续达标就止盈、回吐后再止盈，也都没有让 V 组的月均余额提高。</p>
<p><b>用信号收盘定止损。</b>k 令月均余额提高 {v('k','配对差'):.2f} U。去掉改善最大的一月后变成 {v('k','去最好一期'):.2f} U。2026 年 6 月 11 日 14:16 的一笔从亏 5.36 U 改为赚 6.36 U，不能据此断定普遍有效。</p>
<p><b>动态止盈的连锁影响。</b>g 有 3 笔改了出场，合计多赚 {a['改出场合计']:.2f} U。3 月 6 日 13:21 提前腾出仓位新增一单，亏 {-a['新增影响']:.2f} U，后续仓位变化再少 {-a['同进出仓位变化']:.2f} U。23 次月度试验总差为 {a['总差']:.2f} U。全户使用时，V 到 U 的净胜率从 43.09% 升至 47.24%，平均月末反而从 96.49 U 降至 92.47 U。</p>
{codes15}<small>同币、同方向、同信号时刻、同形态起点和同类型配对。退出变化的金额含仓位变化，归因汇总另提供按原数量折算的结果。其他变动含入场时刻变化及相同进出时间的仓位差。</small>
<h3>同一笔遇到双倍成本，为什么会从赢变亏</h3>
<p>2023 年 1 月 14 日 06:41 的 BTC 多单，原止损随成交价上移，由 19738.7 变为 19750.5，提前被扫掉。改用收盘锚定能修复这一例。低点止损在两种成本下都太早。这里的 2 后缀表示双倍成本。</p>{case}</section>
<section id="compare"><h2>04　所有方案的分期检查</h2>
<p>常规成本，均末和中位末按每月独立 100 U 计算，二试净为 23 个独立月相加，双倍均末来自完整重跑。D、V、E 是对照，小写改 V，大写 S、K、C、P、G、B 改 E。U 和 Z 改全账户。F、L、A、T 是追加研究。</p>
{tab(codes)}
<p>独立月的 21 个方案中，最高汇总净胜率为 48.63%，最多的一个月开 32 笔，两个纪录来自不同方案。A 的平均月末为 103.73 U，中位数 98.54 U。去掉最赚的两个月，剩余 21 个月平均为 {(sum(i['eq'] for i in A['主样本','A'])-sum(sorted(i['eq'] for i in A['主样本','A'])[-2:]))/21:.2f} U。</p>
<h3>同一个规则，换时间再看</h3>{cross}
<p>2023、2024 各 24 个独立 15 天区间。2025 年取 12 个月，2026 年取 1 至 11 月。12 月单独取 1 日零点到 26 日零点前的 25 天。不同长度只在同列内比较。各历史阶段均用于过往研究。A 在 2023 与 2024 两组的均末都低于起始本金，最近 25 天不能单独证明有效。</p>
<details><summary>展开同月配对差及稳定性检查</summary>{diff}<p>差额为同一月两方案的期末余额之差。整月等概率有放回抽取 23 次，重复 5,000 轮，固定种子 1227，取均差的 2.5% 和 97.5% 附近分位。只作波动描述，未消除市场相依、反复研究及多方案选择偏差。A 相较 D 的区间包含零。</p></details>
<h3>新增历史有多少能用</h3>
<p>原定 2022 年 11 月 6 日至 2023 年 1 月 5 日，12 月 18 至 19 日 BTC 连续 610 分钟、ETH 连续 611 分钟零成交。两币都有 02:54 结算记录。没有按八小时强行补齐。调整到 2022 年 10 月 7 日至 12 月 6 日后，四个 15 天期均含连续零成交，量差 2 根、OHLC 差 1 根。原定整段验证未通过。</p>
<p>两币同时检查，剔除当日或向前 100 小时有零成交、量价不合或分钟资料不全的日期。10 月 7 至 8 日因预热缺完整分钟记录再次剔除。最终只保留 5 段共 14 天，期限为 8、2、2、1、1 天。出现 2 次二试候选，E 成交 1 笔，V 成交 0 笔。短段用于检查流程，无法验证 V 的盈利能力。没有合格的新整段样本外证据。</p></section>
<section id="sources"><h2>05　计算口径与复算材料</h2>
<p>仅使用 OKX 的 BTC 和 ETH 的 USDT 永续历史数据。公开数据入口见 <a href="https://www.okx.com/docs-v5/en/">OKX API 文档</a>和<a href="https://www.okx.com/historical-data">历史资金费率</a>。请求与原始响应随复算包保存。模拟参数仅是模型设定，未核实个人账户真实费率、实际返现、逐笔盘口深度或真实成交延迟。</p>
<details open><summary>开仓、止损和止盈公式</summary>
<p>每次初始保证金预算为开仓前权益的 5%，100 倍全仓，合约数量按步长向下取整。同币同时一仓，最多两币。取 100 U 时首笔名义仓位约 500 U。用实际成交分钟开盘价加不利滑点，方向判断与止损使用标记价。最久持仓 12 小时。单分钟穿过止损后按下一次检查的价格平仓。末分钟以收盘结算。模拟压力线为全部名义仓位乘以 0.4% 加单边费率，未复现真实分档强平、盘口和分钟内路径。</p>
<p>在小时收盘高于近 24 小时区间的 65% 分位线和上行 EMA20 时，以前 60 根五分钟高点为基准。首试触高，收盘在前高下 1 ATR 至上 0.25 ATR 之间。用已收完的 14 根 15 分钟真实波幅均值，ATR 占比限 0.33% 到 1.5%。三小时内有后续五分钟收盘回落至少 0.25 ATR，再试到前高下 0.1 ATR 以内、收盘距前高不超 0.25 ATR 并保持多头趋势，构成 E 候选。V 另要求相对量 R＝本根量÷此前 20 根量的中位数 ≥ 1，且本根收盘涨幅的价格差÷ATR÷R ≥ 0.25。下一分钟复核价格仍在前高 ±0.25 ATR，距信号收盘不超 0.5%，不追高超过 0.5 ATR，服从已有持仓和信号优先级。</p>
<p>原始距离 d＝min(2%, max(0.8%, 2×ATR÷信号收盘))。二试多单原止损为成交价×(1−d) 向上取整到 0.1。S 取首试收完后至二试收完间分钟最低标记价下方一跳，C 取 S 与原止损较高者，K 将原公式的成交价换为信号收盘价。以上变体若止损不低于标记价或成交价，或距离超过 2%，拒绝开仓。初始止损变化不改变原 1 倍距离移动保护、2 倍距离止盈的计算。</p>
<p>主动止盈净额下限 H＝max(4 U, 0.8×实际保证金)。P 要求连续两次分钟可平净额 ≥ H。G 要求连续两次既 ≥ H，又比此前可平净额峰值少至少 H/4。B 合并 S 和 G。U、Z 将 G 作用于 V、D 全部仓位。先处理止损、保护、原止盈、趋势反向、超时及到期。非主动退出可以低于 H，也可能亏损。</p></details>
<p>初始 17 组和追加 4 组各两种成本，77 个窗口合计 3,234 条账户结果和 33,210 条模拟成交。与上轮逐笔一致的基准为 432 条账户、4,853 条成交。另验连续账本 8 条和 2,283 条成交，漏单压力 8 条和 1,680 条成交，其中含复用对照。不能把它们视为独立市场机会。Python 从分钟价格复核二试候选、初始止损、可平净额、账本及回撤，未独立重写所有旧信号逻辑。</p>
<p><b>下一项优先研究。</b>先固定 A 为对照，检查 BTC 回踩多单和 ETH 回踩多单为何方向相反，预先定义 BTC、ETH 同向确认与交易前净空间，再用后续未参与选规则的连续行情核验。当前 A 的 BTC 多单只有 9 笔，不能直接据此删除全部 BTC 多单。没有调整云端或资金。</p>
<p>{links('连续月末 连续账户 连续交易 漏单压力 漏单逐单 方案汇总 三十一笔复核 分币损益 归因汇总 同信号归因 完整逐单 逐期账户 追加账户 追加逐单 候选 开仓核对 异常明细 零成交检查')}</p>
<p>{links('复算说明 预先约定 窗口调整 停盘复核 分段复核 追加归因 连续复核','md')}</p>
</section></main></body></html>"""
class Parse(HTMLParser):
 def handle_starttag(self,tag,attrs):
  if tag!='a':return
  href=dict(attrs)['href']
  if href.startswith('#'):assert 'id="'+href[1:]+'"' in html
  elif not href.startswith('https://'):assert (root/href).is_file()
Parse().feed(html)
assert html.count('<table>')==html.count('</table>') and 'nan' not in html.lower()
p=root/'多单亏损与利润保护.html';b=html.encode()
if '--check' not in sys.argv:p.write_bytes(b)
assert p.read_bytes()==b
print('PASS report',len(summ),len(longs),len(Y),len(b))
