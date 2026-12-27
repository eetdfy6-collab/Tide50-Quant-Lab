from pathlib import Path
from html import escape
from html.parser import HTMLParser
from statistics import mean
import os,csv,sys,math
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError()
def read(f):
 with open(f+'.csv',encoding='utf-8-sig') as b:return list(csv.DictReader(b))
def table(header,rows):
 return '<div class="wrap"><table><thead><tr>'+''.join('<th>'+escape(k)+'</th>' for k in header.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def x(n):return '—' if n=='' else f'{float(n):.2f}'
z=read('交易账本');p=read('全部试探');cases=read('形态相近两笔');account=read('逐期余额')
r={(i['group'],i['n']):i for i in read('账户对照')}
path={(i['group'],i['rule']):i for i in read('路径分组')}
def get(n,k,g='month'):return r[g,n][k]
def num(n,k,g='month'):return x(get(n,k,g))
def name(n):return n+' '+get(n,'name')
def net(n,g):return get(n,'fills',g)+' 笔 / '+(num(n,'added',g) if int(get(n,'fills',g)) else '—')
def branch(ns):
 return table('分支 候选 成交 盈利 毛收益 手续费 滑点 资金收付 净收益 返65%净额 双倍成本净额',[[name(n)]+[get(n,k) for k in ('signals','fills','green')]+[num(n,k)for k in 'gross fee slip fund added added65'.split()]+[num(n+'2','added')]for n in ns])
def performance(ns):
 return table('账户 月均余额 相对D 胜率% 总单数 单月最多 盈利月 最差月末 回撤% 持仓时间% 双倍成本余额 返65%余额',[[name(n),num(n,'balance'),num(n,'vsD'),num(n,'winPct'),get(n,'count'),get(n,'maxCount'),get(n,'positive'),num(n,'worst'),num(n,'dd'),num(n,'heldPct'),num(n+'2','balance'),num(n,'reb65')]for n in ns])
def cross(ns):
 return table('分支 新增60天 2023年7月起 2023年9月起 2023年11月起 2024年 2025年 2026年前22期',[[name(n)]+[net(n,g)for g in ('holdMay','holdNew','holdOct','hold23','year24','dev','check')] for n in ns])
def symmetric(ns):
 return table('候选 总数 先上 先下 都未到 同分钟 不足60分钟 定时盈利 定时毛收益 定时净额',[[name(n)]+[path['month',n][k] for k in 'n green red neither both short win60'.split()]+[x(path['month',n][k])for k in ('gross','net')]for n in ns])
def chart(limit):
 lines=[[i for i in cases if i['entry']==key and int(i['minute'])<=limit]for key in sorted(set(i['entry']for i in cases))]
 low=math.floor(min(float(i['relative'])for s in lines for i in s));high=math.ceil(max(float(i['relative'])for s in lines for i in s))
 X=lambda t:56+790*(t+125)/(limit+125)
 Y=lambda price:22+236*(high-price)/(high-low)
 svg=['<svg viewBox="0 0 880 310" role="img" aria-label="两笔相近信号按入场时间对齐的标记价">']
 svg.append(f'<rect x="56" y="22" width="{X(0)-56}" height="236" fill="#eef3f8"/>')
 for k in range(low,high+1):
  color='#718390' if k==0 else '#dae3e7'
  svg.append(f'<path d="M56 {Y(k)} H846" stroke="{color}"/><text x="46" y="{Y(k)+5}" text-anchor="end">{k}</text>')
 for j in ([-120,-60,0,30,60,90,120] if limit==120 else [-120,0,120,240,360,480,600,720]):
  svg.append(f'<text x="{X(j)}" y="282" text-anchor="middle">{"开仓" if j==0 else j}</text>')
 svg.append(f'<path d="M{X(0)} 14 V260" stroke="#253b4d" stroke-dasharray="5 5"/>')
 for seq,color in zip(lines,['#b44622','#047969']):
  data=' '.join(f"{X(int(i['minute'])):.2f},{Y(float(i['relative'])):.2f}"for i in seq)
  svg.append(f'<polyline points="{data}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round"/>')
  for j in [int(seq[0]['first']),int(seq[0]['second']),-1,len(seq)-126]:
   row=seq[j+125];value=Y(float(row['relative']))
   svg.append(f'<circle cx="{X(j)}" cy="{value}" r="4" fill="{color}" stroke="white"><title>{row["time"]} · {row["mark"]}</title></circle>')
 svg.append('<text x="450" y="305" text-anchor="middle">距开仓分钟数</text></svg>')
 return ''.join(svg)
assert len(account)==3552 and len(r)==320
assert get('B','fills')=='22' and get('B','green')=='9' and num('B','added')=='-30.67'
assert all(float(i['net'])>=max(4,.8*float(i['margin']))-1e-6 for i in z if i['why']=='主动止盈')
assert all(sum(int(i[k])for k in ('green','red','neither','both','short'))==int(i['n']) for i in path.values())
ns='HDIEPTSFABYZKQUW'.replace(' ','')
for n in ns:
 t=[i for i in z if i['n']==n and i['g']=='month']
 assert abs(100+sum(float(i['net']) for i in t)/23-float(get(n,'balance')))<1e-6
assert all(int(get(n,'hit40'))==int(get(n,'hit75'))==0 for n in ns)
h=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BTC 前高与多次试探</title>
<style>body{{background:#f1f4f4;color:#182e39;font:16px/1.75 system-ui,"Microsoft YaHei",sans-serif;margin:0}}main{{max-width:1050px;margin:auto;padding:4vw;background:white}}header{{background:#123044;color:white;padding:24px;border-radius:14px}}small{{color:#b3dedb}}h1{{font-size:clamp(23px,4vw,34px);line-height:1.35}}h2{{font-size:21px;color:#106758;margin-top:36px}}b{{color:#a23b2c}}div.wrap{{overflow:auto}}table{{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px;font-variant-numeric:tabular-nums}}td,th{{text-align:right;border-bottom:1px solid #d9e5e8;padding:9px}}th{{background:#edf4f4}}td:first-child,th:first-child{{text-align:left}}code{{word-break:break-all}}aside{{border-left:4px solid #bb583f;padding:12px;background:#fff6ed}}a{{color:#09665f}}li{{margin:8px 0}}svg{{width:100%;height:auto;display:block;font-size:14px;fill:#445667}}@media(max-width:600px){{svg{{min-width:610px}}}}@media print{{main{{padding:0}}table{{font-size:10px}}td,th{{padding:3px}}svg{{max-height:260px}}}}</style>
<main><header><small>本地历史研究 · 北京时间 · 2026 年 12 月 27 日 · BTC 做多</small>
<h1>前高反复受试，回落变浅值得买入吗？</h1>本轮不切换。前高至少两小时、第三次试探、回落变浅的组合在 23 个自然月触发 26 次，成交 22 笔，9 笔盈利，合计亏 30.67 U。2024 年同规则有盈利，跨时段没有稳定复现。</header>
<h2>01　先看同一压力位能走到哪一步</h2>
<p>2025 年 1 月到 2026 年 11 月共 536 轮。272 轮有第二次试探，140 轮有第三次，67 轮有第四次。首次触及后固定关口，不随之后的高点移动。至少出现一根完整 5 分钟回落线才允许再次计数。第三次试探有 100 次通过小时方向和收盘距离检查。其中 56 次回落变浅，再要求前高至少两小时剩 26 次。1 次仓位或信号冲突，3 次价格复核未过，实际 22 笔。</p>
<p>22 笔中 12 笔止损、4 笔主动止盈、3 笔移动保护、3 笔超时。价格毛亏 4.51 U，手续费 11.63 U，滑点 13.95 U，资金净付 0.58 U。假设拿回 65% 手续费仍亏 23.11 U。即使去掉最亏的一笔也亏 21.96 U。下表仅看新增分支，各组账户独立运行，不能直接相加。</p>
{branch('EPTSFABY')}
<p>同样是第三次试探，回落变浅组 41 笔赚 18 笔，未变浅组 30 笔赚 10 笔。两组分别净亏 43.28 U 和 54.48 U。收窄组毛收益只有 3.37 U，远低于手续费与滑点合计 45.81 U。第二次试探加两小时门槛的 P 组损失较小，但返佣后仍为负。</p>
<h2>02　把观察起点放在可以下单的那一分钟</h2>
<p>每个满足信号的候选均纳入，包括账户未成交的候选。以延迟一分钟后的标记开盘价为中心，观察未来一小时先触及上方还是下方一个初始 ATR。另按 500 U 固定名义、成交价加成本，恰好持有一小时，不执行账户止损或其他冲突限制，只作价格诊断。</p>
{symmetric('EPTSFABY')}
<p>26 个主假设候选里 8 个先上、7 个先下、11 个均未触及，固定持有一小时只有 8 个盈利。不能只拿先触及的一部分算胜率。68 轮同时有合格的第二和第三次试探且时间完整。两种时点分别固定持有一小时，合计为 −48.72 U 和 −60.50 U。2024 年 49 轮对应 −49.98 U 和 −41.83 U。因为筛选时已知道后来会有第三次试探，这项对照只能解释等待成本。</p>
<h2>03　试探前看起来几乎一样的两笔</h2>
<p>对主假设的 22 笔按入场时已知的两次回落深度、前高形成时长、从首次到第三次的时长、最后两次间隔计算欧氏距离，尺度依次为 1 ATR、1 ATR、120、120、60 分钟，取距离最小的一对。选择公式是事后诊断，不含盈亏。纵轴为标记价相对固定前高的距离，单位为本轮初始 ATR。阴影表示入场前，虚线为开仓，三个圆点是试探收盘，最右圆点是图内最后记录。手机可横向滚动。</p>
<p><b>橙线　2025-04-02 01:36</b>　回落从 0.66 变为 0.57 ATR，止损 −6.52 U。<br><strong style="color:#047969">绿线　2025-11-27 07:46</strong>　回落从 0.66 变为 0.41 ATR，持仓超时 +3.31 U。</p>
<div class="wrap">{chart(120)}</div>
<p>两笔都先触及下方一个 ATR。首小时若按固定 500 U 名义退出，分别亏 2.16 U、1.63 U。下图跟踪到各自实际退出。</p>
<div class="wrap">{chart(720)}</div>
<p>入场两小时后，橙线低于关口 0.50 ATR，绿线高于关口 0.71 ATR。三小时后约为 −0.44 和 +3.37 ATR。两笔的分化出现在入场之后。若用这个差异建规则，必须从差异出现之后计算新成交收益。</p>
<h2>04　完整账户与对照</h2>
<p>H 为过滤原版，D 去掉 BTC 直接做多，保留回踩、BTC 空单和 ETH 双向。I 为上次较深回落且前高至少两小时的规则。所有新分支分别加回 D。每月 100 U 独立起算，持仓时间为至少持有一仓的分钟比例，胜率包含多空所有交易，回撤取月内最高。常规成本每侧手续费 0.05%、滑点 0.06%，双倍组同时翻倍再运行。返还仅在期末假设加回手续费的 65%，未验证实际能否到账。</p>
{performance('HDIEPTSFABY')}
<aside>主假设 B 平均比 D 少 0.82 U。23 个配对月份中有 5 个月更好、8 个月更差、10 个月相同。按月有放回抽取 5,000 次，均差 95% 百分位范围约 −2.92 到 +1.38 U，不能据此确定真实长期效果。交易时间重叠和多方案比较都会限制统计解释。B 的 359 笔合计净胜率 43.73%，每月最多 24 笔。16 组都没有一个月达到合并 40 笔，或达到 75% 的月净胜率。</aside>
<h2>05　追加检查，何时算满两小时？第四次还有效吗？</h2>
<p>第一次触及时前高已满 120 分钟，和通过等待才满 120 分钟，是两类不同的机会。原 B 的 22 笔里，前者 7 笔亏 7.94 U，后者 15 笔亏 22.73 U。下面 Z、K 是将这两类完全拆开、分别重算权益和仓位的结果。Q 在第四次试探入场，U 要求前三段回落深度严格递减，W 为其余第四次试探。这五组在看到部分旧样本后追加，只作探索。</p>
{branch('ZKQUW')}
{performance('ZKQUW')}
<h2>06　换时间段看能否重复</h2>
<p>以下为各分支在独立 15 天窗口中的新增成交次数和合计净额。新增留出为北京时间 2023 年 5 月 5 日至 7 月 4 日零点前，共四期。之后 2023 年三组分别从 7 月 4 日、9 月 2 日、11 月 1 日开始，各四期。2024 年 24 期、2025 年 24 期、2026 年 22 期。分期与自然月重复，不能相加。12 月两段短期结果在 CSV 中单列。0 笔表示不能判断。</p>
{cross('IEPTSFABYZKQUW')}
<p>新增四期内，第二次试探 E 的 7 笔赚 30.68 U，第三次未收窄 F 仅 3 笔全部盈利，合计 16.88 U。主假设 B 成交 {net('B','holdMay')} U，D 与 B 的平均期末余额分别为 {num('D','balance','holdMay')} U、{num('B','balance','holdMay')} U。留出期短，不能用一次或少数几笔推翻跨期不稳定的结果。前一轮 I 的自然月 8 笔与 6 胜仍可复现，其触发时刻在首次回落，和 B 第三次试探属于不同规则。</p>
<h2>07　可复算的规则与自查</h2>
<ul><li>每个完整 5 分钟时段起点，先看最近完整小时收盘处在过去 24 小时区间上部 35%，高于上行 EMA20。前 5 小时最高标记价记为 K，最后出现 K 的分钟起点为形成时间。以该时段起点以前 14 根完整 15 分钟真实波幅均值为 ATR，记为 A，A / 前收在 0.33% 至 1.5%。首根开在 K 下方、最高触及 K 且收在 [K−A,K+0.25A] 内，冻结 K 和 A。</li>
<li>同一轮最长 3 小时，收盘低于 K−2A 或高于 K+0.5A 结束。两次试探之间须有一根完整 5 分钟线收在 K−0.25A 或以下。随后最高达到 K−0.1A 才算下一次。回落深度等于 K 减去前一次试探根至本次试探前最低的 5 分钟收盘，再除以 A。至少两段完整回落才比较是否变浅，不以同根高低价猜先后。第三次的第二段小于第一段为 S，其余为 F。B 要求 S 且第三次收盘距前高形成至少 120 分钟。Y 要求 S 且不足 120 分钟。</li>
<li>各次入场仍须该时段开始可知的小时偏多，5 分钟收盘落在 K±0.25A 内，延迟 1 分钟的标记开盘价仍在该带内，绝对偏离不超过 0.5%。触发时有仓或待执行信号不重复做。同样的小时、ATR、方向条件约束意味着本实验不能回答所有未筛选行情的问题。</li>
<li>模拟用 OKX BTC、ETH USDT 永续，100 倍全仓，单笔保证金预算为开单前权益的 5%，按数量步长向下取整，同币不重复，最多两仓。止损距离按 2A / 参考价格限制在 0.8% 至 2%。主动止盈同时要求达到约两倍止损距离，净赚不低于 4 U 且不低于实际保证金 80%。移动保护、超时及被动退出仍可低于此值。滑点是固定假设。分钟线不能验证盘口、主动买卖量、强平或实际成交。</li>
<li>新增 OKX 公开历史数据每币 86,880 分钟，含 8 小时预热。每币 182 个资金费时点，按历史费率和之前一分钟标记价收盘近似计价。19 个 ETH 时间戳非整分钟，按所在分钟处理并检查是否与开平仓重合。用原始分钟数据合成 5 分钟线核验成交量与价格。Python 独立扫描每一轮及全部触发，复算成本、低点与回撤，重复运行 H、D、I 并核对旧账。既有止盈止损信号沿用原引擎。汇总含 {len(account)} 个账户窗口、{len(z)} 笔成交记录、{len(p)} 条试探记录和 {len(read('开仓复核'))} 条开仓判断，重叠窗口和重复方案不能视作独立交易。</li>
<li>压缩包解压后在根目录运行 <code>python -B -X utf8 waves/check.py</code>，追加 <code>--all</code> 可完整重放 JS。需要 Python、NumPy 和 Node.js。此次仅新增 waves 目录，源码变动保留 patch 和校验清单。复用前一版可运行 <code>python -B -X utf8 tap/check.py</code>。没有云端变更。</li></ul>
<p><a href="主假设自然月逐单.csv">22 笔明细</a>　<a href="连续收窄自然月逐单.csv">第四次连续收窄明细</a>　<a href="形态相近两笔.csv">图表数据</a>　<a href="账户对照.csv">账户对照</a>　<a href="路径分组.csv">价格路径</a>　<a href="全部试探.csv">全部试探</a>　<a href="交易账本.csv">交易账本</a></p></main></html>"""
class Check(HTMLParser):
 def handle_starttag(self,t,a):
  if t=='a':assert Path(dict(a)['href']).is_file()
Check().feed(h)
assert h.count('<svg ')==2 and h.count('<polyline ')==4
f=Path('前高与多次试探.html')
if '--check' not in sys.argv:f.write_bytes(h.encode())
assert f.read_bytes()==h.encode()
print('PASS report',len(account),len(z),len(p),len(cases),len(h.encode()))
