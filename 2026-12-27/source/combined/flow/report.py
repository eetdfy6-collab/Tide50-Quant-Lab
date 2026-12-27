from match import *
from html import escape
from html.parser import HTMLParser
import json
def read(f):return json.loads((root/f).read_bytes())
tape=read('book.json')
N=len(tape);minutes=N*5;days=len(load('逐笔来源'));ticks=sum(b['count'] for b in tape.values())
def fmt(v,d=2):
 if v is None:return '—'
 return f'{v:.{d}f}'
def ui(v):
 if v is None:return '—'
 return f'<span class="{"bad" if v<0 else "ok" if v>0 else ""}">{v:+.2f}</span>'
def per(v):return fmt(v)+'%' if v!=None else '—'
def table(head,rows):
 return '<div class="scroll"><table><thead><tr>'+''.join(f'<th>{x}</th>' for x in head.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{a}</td>' for a in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def dr(n,g='主区间'):return next(i for i in res if i['n']==n and i['g']==g)
def duo(a,b,g='主区间'):return next(i for i in paired if i['a']==a and i['b']==b and i['g']==g)
def summary(ns):
 return table('信号条件 候选 成交 盈利 胜率 单均U 新增净额U 返费65%后U 双倍成本U',[[i['n']+' '+i['name'],i['signals'],i['fills'],i['green'],per(i['hitRate']),ui(i['mean']),ui(i['net']),ui(i['reb65']),ui(dr(i['n']+'2')['net'])] for i in map(dr,ns)])
def acct(ns):
 return table('策略 期末均值U 较DU 总笔数 净胜率 最多月单数 最差月末U 最大回撤 持仓时间 双倍成本期末U',[[i['n']+' '+i['name'],fmt(i['balance']),ui(i['vsD']),int(i['trades']),per(i['winPct']),int(i['maxCount']),fmt(i['worst']),per(i['maxDD']),per(i['held']),fmt(dr(i['n']+'2')['balance'])] for i in map(dr,ns)])
def bands(ns):
 return table('比较项 余额均差U 95%区间U 变好月 变差月 持平月 去掉最好月后U',[[a+' 对 '+b,ui(z['diff']),'['+fmt(z['low'])+', '+fmt(z['high'])+']',z['positive'],z['negative'],z['equal'],ui(z['drop_best'])] for a,b in ns for z in [duo(a,b)]])
def dist(n):
 return [i for i in en if i['g']=='month' and i['n']==n]
v=dr('V');s=dr('S');e=dr('E');p=dist('V');o=dr('O')
assert v['fills']==31 and v['green']==10 and round(v['net'],2)==-77.09
assert o['signals']==N and len(ev)==402 and len(sub(ev,'主区间'))==187
assert N==187 and days==132
assert all(dr('O')[key]==dr('E')[key] for key in ('net','fills','balance','green','busy','badPrice'))
assert all(not r['count40'] and not r['win75'] for r in res if r['g']=='主区间')
def shared(k):return next(i for i in comparison if i['g']=='主区间' and i['n']=='V' and i['kind']==k)
def year(g):
 return [g+' · '+str(dr('V',g)['windows'])+' 期']+[str(r['fills'])+' 笔 / '+ui(r['net']) for r in [dr(n,g) for n in 'EVWS']]+[ui(dr('V',g)['vsD'])]
def timeline():
 items=sorted([i for i in ac if i['n']=='V' and i['g']=='month'],key=lambda i:i['start'])
 ref={i['start']:i['eq'] for i in ac if i['n']=='D' and i['g']=='month'}
 delta=[i['eq']-ref[i['start']] for i in items];m=max(map(abs,delta))
 s=['<svg viewBox="0 0 920 282" role="img" aria-label="逐月余额差，绿色比对照好，红色比对照差"><path d="M8 129H916" stroke="#889baf"/>']
 for j,(i,x) in enumerate(zip(items,delta)):
  px=10+j*39.4;h=abs(x)/m*94;color='#10735b' if x>0 else '#bc422c'
  s.append(f'<rect x="{px}" y="{129-h if x>0 else 129}" width="29" height="{h}" fill="{color}" rx="2"><title>{i["start"][:7]}  {x:+.2f} U</title></rect><text x="{px+14.5}" y="{120-h if x>0 else 145+h}">{x:+.1f}</text><text x="{px+14.5}" y="258">{i["start"][5:7]}</text>')
 return ''.join(s)+'<text x="236" y="278">2025</text><text x="704" y="278">2026</text></svg>'
def exitmix(n):
 z=[i for i in mix if i['n']==n and i['g']=='主区间']
 common=[i for i in z if i['newExit']=='一小时亏损复核' and i['old']!=None]
 added=[i for i in z if i['old']==None]
 return [n,len(common),wins(common,'old'),ui(tot(common,'change')),len(added),ui(tot(added,'new')),ui(dr(n)['balance']-dr('V' if n=='S' else 'E')['balance'])]
def path(n):
 z=next(i for i in diag if i['g']=='主区间' and i['n']==n)
 return [n,z['signals'],z['feasible'],z['up'],z['down'],z['untouched'],z['ambiguous'],ui(z['avg']),ui(z['median'])]
def loss(why):
 a=[i for i in p if i['why']==why]
 return [why,len(a),wins(a),sum(i['green'] for i in a),sum(i['hit'] for i in a),ui(tot(a)),ui(avg(a,'net'))]
def details():
 a=[]
 for i in p:
  j=next(r for r in ev if r['at']==i['signal'])
  a.append([i['entry'],fmt(i['R']),fmt(i['P']),fmt(i['eff']),per(j['buyShare']*100),fmt(i['entryPrice']-i['edge']),fmt(i['peak']),fmt(i['goal']),i['why'],ui(i['net'])])
 return table('北京时间 量比 推进 效率 主动买占比 成交减前高$ 最高净值增量U 门槛U 平仓 净额U',a)
def num(s):return int(s)
both=dr('B');fast=dr('T');blocked=dr('A');filt=dr('F')
def cross():
 return table('规则 2025净额U 2026年前11月净额U 全部净额U 双倍成本净额U',[[n+' '+names[n]]+[ui(dr(n,g)['net']) if dr(n,g)['fills'] else '—' for g in ['2025','2026','主区间']]+[ui(dr(n+'2')['net'])] for n in 'OAFBTK'])
def detailpos():
 return table('类别 成交 胜单 止损 触及过净额下限 净额U 单均U',[[r['pos'],r['count'],r['wins'],r['stops'],r['everGoal'],ui(r['net']) if r['count'] else '—',ui(r['mean'])] for r in summ if r['n']=='V' and r['g']=='主区间'])
def make():
 return f"""<!DOCTYPE html><html lang="zh-CN"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BTC 多单研究 · 量价与逐笔成交</title>
<style>
*{{box-sizing:border-box}}body{{background:#eff3f7;color:#19304a;font:16px/1.75 "Microsoft YaHei",sans-serif;margin:0}}main{{max-width:1140px;margin:auto;padding:20px}}section,header{{border-radius:16px;background:white;padding:28px;margin:16px 0}}header{{background:#112943;color:#fff}}h1{{font-size:clamp(24px,3.3vw,38px);margin:10px 0;line-height:1.4}}h2{{margin:0 0 12px;font-size:22px}}h3{{font-size:17px}}p{{margin:14px 0}}header small{{color:#7be0c2}}.cards{{display:flex;gap:24px;flex-wrap:wrap;margin-top:22px}}.cards b{{font-size:26px;display:block}}.cards div{{color:#dceafb}}.scroll{{overflow:auto;margin:12px 0 18px}}table{{width:100%;border-collapse:collapse;font:14px/1.55 'Microsoft YaHei',sans-serif;font-variant-numeric:tabular-nums;white-space:nowrap}}td,th{{text-align:right;padding:10px 8px;border-bottom:1px solid #e6edf3}}th{{background:#e8f0fa}}td:first-child,th:first-child{{text-align:left}}tr:hover{{background:#f4f8fc}}.ok{{color:#087154}}.bad{{color:#b02e23}}a{{color:#135e9b;text-decoration:none;margin-right:12px}}aside{{background:#e9f6f2;border-left:4px solid #12876c;padding:13px 18px}}small{{color:#4a627c}}svg{{width:100%;min-width:700px}}text{{font:11px sans-serif;text-anchor:middle;fill:#465a72}}summary{{cursor:pointer;color:#145897}}nav{{padding:4px 10px}}@media(max-width:600px){{main{{padding:5px}}section,header{{padding:16px}}.cards{{gap:15px}}td,th{{font-size:13px}}}}
</style><main><header><small>潮汐研究室　/　OKX 永续合约　/　2026-12-27　/　离线模拟</small>
<h1>放量冲前高，值得提前买入吗？</h1>
<p>本轮答案是暂时放弃这条开仓规则。筛选后交易次数少了，但留下的订单平均损失更大。使用实际逐笔成交再分组，最接近持平的一组 30 笔仅赚 0.06 U，双倍成本下亏 47.28 U。</p>
<div class="cards"><div>量价新增多单<b>10 胜 / 31 笔</b></div><div>新增多单合计<b>−77.09 U</b></div><div>组合较跳过多单<b>{v['vsD']:+.2f} U / 月</b></div><div>逐笔记录<b>{ticks:,}</b></div></div></header>
<nav><a href="#volume">量价拆分</a><a href="#flows">主动买卖</a><a href="#exit">持仓与退出</a><a href="#acct">完整账户</a><a href="#check">自查</a><a href="#data">逐单</a></nav>
<section id="volume"><h2>01　成交量和上涨速度能帮忙吗</h2>
<p>2025 年 1 月至 2026 年 11 月，每月从 100 U 重置。以下只加总各月新增的 BTC 第二次试探多单，账户独立重跑，不能把各行加在一起。总亏损可超过一份月初本金。所有金额为 USDT。</p>
{summary('EJGCVW')}
<aside>V 要求量比至少 1 且单位量比的推进至少 0.25 个 ATR。筛选前 E 单均 {fmt(e['mean'])} U，筛选后 V 单均 {fmt(v['mean'])} U。在 E 账本中，后来也开了的 {shared('共享信号')['count']} 笔平均 {fmt(shared('共享信号')['mean'])} U，另 {shared('未再开')['count']} 笔平均 {fmt(shared('未再开')['mean'])} U。V 因仓位空出来还多开了 {shared('另开')['count']} 笔。</aside>
<p>V 毛盈亏 {fmt(v['gross'])} U，减手续费 {fmt(v['fee'])} U、滑点 {fmt(v['slip'])} U，再加资金费净收付 {fmt(v['fund'])} U。即使忽略交易成本，方向上的损失仍在。65% 返费只算期末假设，不增加中途可用资金。双倍成本重新模拟，可能改变数量、开单和出场。</p>
<h3>同一规则换时期</h3>
{table('区间 E笔数/净额U V笔数/净额U W笔数/净额U S笔数/净额U V账户较D每期U',[year(g) for g in ['2025','2026','2024','2023','新增留出']])}
<small>2026 只算前 11 个月。2024、2023 是已用历史，分别为 24 个、16 个 15 天窗口，不等同完整年份。新增留出是此前本实验未用的 2023-03-06 至 05-05 零点前的四个 15 天窗口。它比主区间更早，不是面向未来的验证。V 只成交 5 笔，不能据此估算长期胜率。</small></section>
<section id="flows"><h2>02　主动买得多，价格却上不去</h2>
<p>覆盖主区间 {days} 个信号日、{N} 个候选、{minutes} 分钟，逐笔共 {ticks:,} 行。每个信号仅取刚结束的 5 分钟，成交量按合约张数计算。买卖方向来自逐笔字段，不能直接推断被动挂单、撤单或某个人的意图。</p>
{summary('OAFBTK')}
<p>O 复现 E。A 看主动买入量大于主动卖出、价格推进小于 0.25 ATR。F 剔除 A。B 看主动卖出量更大、价格却没跌。T 看主动买入量更大且推进至少 0.25 ATR。K 看主动买入量不小于卖出且价格没有跌。分组有重叠，独立运行后占仓也会变化。</p>
{cross()}
<aside>最接近持平的 A 组，在 2025 年亏 27.27 U，2026 年前 11 个月赚 27.33 U。去掉盈利最多的一笔后余下合计 {ui(blocked['net']-max(i['net'] for i in dist('A')))} U。即使按固定 500 U 名义把原成交等比例换算，也只有 {ui(blocked['same500'])} U。T 组两段都为负。不能靠主动买入占比判断真假突破。</aside>
<p>剔除 A 使完整账户相对 O 平均每月变化 {ui(duo('F','O')['diff'])} U。B 成交 {both['fills']} 笔，相对 D 月末余额变化 {ui(both['vsD'])} U。逐笔分类仅在已看过的自然月探索，没有把该结果向其他年份外推。</p>
<h3>同样持有一小时会怎样</h3>
{table('组 候选 可比较 先涨1ATR 先跌1ATR 都没碰到 同分钟双触 单均净U 中位净U',[path(n) for n in 'EVWAFTBK'])}
<small>以延迟 1 分钟复核时的标记价为中心，检查未来 60 分钟哪个方向先走出一倍初始 ATR。仅保留通过价格复核且有完整 60 分钟的信号。用固定 500 U 名义、成交行情、双边成本和资金费估算，不检查资金冲突，无止损或止盈。该项只用于方向诊断，不能与实际模拟账本相加。</small></section>
<section id="exit"><h2>03　进入时真的还没突破吗</h2>
{detailpos()}
<aside>信号收盘越过前高，一分钟复核时却回到关口或下方，主区间 V 组 8 笔全部亏损，合计 −41.24 U。反例是 2024 年同类 6 笔中有 3 笔盈利，合计 +10.89 U。下表列的是已有成交的事后拆分，不能据此承诺直接剔除会增加同样的收益。</aside>
{table('窗口 越过又跌回 胜单 合计净U',[[r['g'],r['count'],r['wins'],ui(r['net']) if r['count'] else '—'] for r in summ if r['n']=='V' and r['pos']=='越过又跌回'])}
<p>本节首表前四行按信号收盘及一分钟后复核的标记价区分。最后三行另按含滑点的模拟成交价统计，与前四行重叠。V 只有 {sum(i['entryPrice']<=i['edge'] for i in p)} 笔成交价不高于关口，不能把 31 笔都当成在突破前买入。成交位置只做事后归因，不能提前用未知成交价选单。</p>
<h3>中途赚过，和最终留下多少</h3>
{table('退出原因 订单 盈利 曾经净浮盈 曾达净额门槛 净额U 单均U',[loss(k) for k in ('止损','移动保护','主动止盈','持仓超时')])}
<p>按每个可退出分钟的成交开盘价扣除双向成本及已经结算的资金费。31 笔中 {v['everGreen']} 笔曾净浮盈，{v['lossGreen']} 笔后来变成净亏损或持平。只有 {v['everGoal']} 笔曾达到净额门槛，其中 {v['lostAfterGoal']} 笔最终未盈利。触及门槛与原程序的主动止盈不同，后者还须达到两倍止损距离的目标价。分钟间的极值和真实成交队列未知。</p>
<h3>追加实验 · 满一小时还在亏就退出</h3>
{summary('ERSV')}
{table('新组 共有信号里提前退出 原本能赢 共有提前退出变化U 额外开单 额外净额U 组合月均变化U',[exitmix(n) for n in 'RS'])}
<p>R 对 E，S 对 V。先按旧订单直接替换，V 一小时亏损退出估算 {fmt(tot(p,'cut60'))} U。完整账户改为第 60 分钟净亏，下一分钟仍净亏才撤，并保留新开单机会和原有优先止损。S 实际 {fmt(s['net'])} U，与 V 相比，平均每月账户变化 {ui(s['balance']-v['balance'])} U。共有信号的差额包含仓位变化。提前退出会错失回升，少亏不等于策略转正。</p></section>
<section id="acct"><h2>04　多空合并账户能否达标</h2>
<p>每个窗口持有独立的 100 U。D 停止 BTC 直接突破多和新增二试多，保留其他信号，包括回踩、空单、ETH 双向。H 为前轮旧策略。持仓时间为有任一持仓的分钟比例，最大回撤为各独立月份内最差的含浮盈亏分钟回撤。</p>
{acct('DHEJGCVWRSOAFBTK')}
<p>V 完整账户累计 {num(v['trades'])} 笔，净胜率 {per(v['winPct'])}，平均每笔 {fmt(v['avgNet'])} U。单月最多 {num(v['maxCount'])} 笔，月末平均 {fmt(v['balance'])} U，按 65% 交易费期末返还假设为 {fmt(v['balance65'])} U，同口径 D 为 {fmt(dr('D')['balance65'])} U。所有常规版本均未同时达到合并月开 40 笔、净胜率 75% 和主动止盈下限。</p>
<h3>逐月 · V 月末余额减去 D 月末余额，单位 U</h3><div class="scroll">{timeline()}</div>
{bands([('V','D'),('V','E'),('V','C'),('V','W'),('S','V'),('F','O'),('B','D'),('T','D')])}
<small>按月配对，固定随机种子 23650，重抽 5,000 次月份求 95% 分位区间。跨月市场状态可能有关联，且做过多项对比，区间只作不确定性说明。单项偶然为正不构成上线依据。</small></section>
<section id="check"><h2>05　怎样复算，哪些地方还不确定</h2>
<p><b>信号。</b>沿用上轮冻结的最近 5 小时最高标记价 K 和此前完整 15 分钟 ATR14。5 分钟线从关口下方触及 K，收在 K−ATR 至 K+0.25 ATR 内，首次只记录。波动率 0.33% 至 1.5%。完整小时收盘位于 24 小时区间上部 35% 且高于向上的 EMA20。最多等三小时，先有完整一根收盘退至 K−0.25 ATR 或更低，此后首次最高价回到 K−0.1 ATR 或更高计第二次。收盘超出 K−2 ATR 至 K+0.5 ATR 终止。第二次仍要求小时偏多，收盘在 K±0.25 ATR，延迟 1 分钟复核仍在带内并检查价格偏离、仓位占用和余额。</p>
<p><b>公式。</b>R 为当前 5 分钟量除以前 20 根 5 分钟量中位数，P 为当前减前一根 5 分钟标记收盘之差除以 ATR。J 看 R≥1，G 看 P≥0.25，C 同时满足两者，V 看 R≥1 且 P/R≥0.25，W 看 R≥1 且 P/R&lt;0.25。量比基准不含信号根。每次试探只触发一次。</p>
<p><b>账户。</b>100 倍全仓模型，每笔最多用开仓前权益 5% 作保证金，按档位取整，每币一仓，合计至多两仓。参考止损距离为 2×ATR/信号价，限制在 0.8% 至 2%。多头达到一倍风险距离后，移动保护线设在成交价上方 0.25%。主动止盈同时要求达到两倍风险距离且净额至少为 max(4 U, 实际初始保证金×80%)。不含止损、保护退出、反向信号、12 小时超时和到期。先检查已收盘分钟是否穿止损，按可执行分钟成交开盘价模拟。手续费单边 0.05%、滑点单边 0.06%，双倍场景各自翻倍。资金费采用历史费率和前一分钟收盘标记价近似。最高杠杆、保证金档位和流动性没有逐历史时点复原，不能精确推算交易所强平或排队成交。</p>
<p><b>自查。</b>Python 独立从分钟线重建各轮试探、门槛和延迟成交复核，按原始行情重算净额、持仓时间、保证金、权益最低值和回撤。Node 重放原引擎。共 {len(ac):,} 组账户区间、{len(tr):,} 条平仓记录、{len(ev)} 个跨期候选，包含同一行情重复比较的策略和压力测试，不代表同等数量独立样本。两种成交文件表头均已核验。2023 年 3 月 17 日两处包含零成交分钟的区间，逐笔分别与有成交的一分钟及整根五分钟线一致，模拟没有在零成交分钟开平仓。新增区间的 ETH 部分资金费时间戳偏离整分 1 至 2 秒，按所在分钟处理，未与开平仓冲突。</p>
<p><b>范围。</b>本轮只读本地历史和公开数据。没有读取当前云端余额，也未修改云端策略。没有测真实挂单深度、撤单、队列或真实费用返还。新增留出只验证量价规则，主动方向仅在主区间探索。对照月均、合计和主动止盈下限分别统计。下一步可在独立样本验证入场前到上一层阻力的净利润空间，不能按回看盈利的订单反选阈值。</p>
<p>资料核验截至 2026-12-27　<a href="https://www.okx.com/historical-data">OKX 官方历史数据</a><a href="https://www.okx.com/docs-v5/en/#order-book-trading-market-data-get-trades-history">OKX 成交字段定义</a>本报告的过滤条件均为项目实验设计。</p></section>
<section id="data"><h2>06　31 笔新增订单</h2>{details()}
<p>单笔最高净值增量是按持仓期分钟开盘报价估算的最高可退出净盈亏，包含最终结算。负数表示观察到的全部退出时点都在亏损。</p>
<p>{' '.join('<a href="'+f.name+'">'+f.stem+'</a>' for f in sorted(root.glob('*.csv')))}</p>
</section></main></html>"""
class Validator(HTMLParser):
 def handle_starttag(self,tag,attrs):
  if tag=='a':
   link=dict(attrs)['href']
   if link.startswith('#'):assert 'id="'+link[1:]+'"' in html
   elif not link.startswith('https://'):assert (root/link).is_file()
html=make()
Validator().feed(html)
assert html.count('<table>')==html.count('</table>') and 'nan' not in html.lower()
p=root/'量价与逐笔成交.html';b=html.encode()
if '--check' not in sys.argv:p.write_bytes(b)
assert p.read_bytes()==b
print('PASS report',len(ac),len(tr),len(ev),ticks,len(b))
