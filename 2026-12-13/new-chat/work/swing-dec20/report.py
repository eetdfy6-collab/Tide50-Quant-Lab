from pathlib import Path
import json,datetime,csv
w=Path(__file__).resolve().parent
target=(w/'../../outputs/Tide50Cloud').resolve()
assert (target/'review48.py').exists()
import os
os.chdir(target)
import json
rows=sum([json.loads((w/(name+'.json')).read_text()) for name in ['train','test']],[])
def stats(v,k,js,c=1):
 z=[r for r in rows if r['rule']==v and r['cost']==c and r['k']==k and r['j'] in js]
 return [sum(r[col] for r in z) for col in ['n','w','pnl','fees','funding','pull']]+[max(r['dd'] for r in z)]
trades=sum([json.loads((w/(name+'-trades.json')).read_text()) for name in ['train','test']],[])
def pick(v,k,js,c=1):
 return {(r['j'],r['s'],r['open']):r for r in trades if r['rule']==v and r['cost']==c and r['k']==k and r['j'] in js}
def details(r):
 return [len(r),sum(x['net']>0 for x in r)]+[round(sum(x[col] for x in r),6) for col in ['net','fees','slippage','fd']]
import datetime,csv
dates=['10-14','10-29','11-13','11-28','12-13','12-18']
cn=lambda t:datetime.datetime.fromtimestamp(t/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
def slug(j):return ['筛选','筛选','留出','留出','追加'][j-1]
def side(k):return '只做多' if k=='long' else '只做空'
with open('突破与回踩对照.csv','w',encoding='utf-8-sig',newline='') as f:
 wr=csv.writer(f)
 wr.writerow("组别 窗口 起点北京时间 终点不含 版本 方向 手续费及滑点倍数 初始权益U 平仓数 获利笔数 回踩笔数 净胜率 净盈亏U 最大回撤 手续费U 资金费净额U 有持仓分钟占比".split())
 for r in rows:
  j=r['j']; n=r['n']
  wr.writerow([slug(j),j,'2026-'+dates[j-1]+' 00:00','2026-'+dates[j]+' 00:00',r['rule'],side(r['k']),r['cost'],50,n,r['w'],r['pull'],format(r['w']/n,'.2%') if n else '',round(r['pnl'],8),format(r['dd'],'.3%'),round(r['fees'],8),round(r['funding'],8),format(r['exp'],'.2%')])
  if r['rule'] in ('A','C'):
   z=pick(r['rule'],r['k'],[j],r['cost'])
   assert len(z)==n and abs(sum(t['net'] for t in z.values())-r['pnl'])<1e-7
with open('突破与回踩历史逐笔.csv','w',encoding='utf-8-sig',newline='') as f:
 wr=csv.writer(f)
 wr.writerow('组别 窗口 版本 方向 手续费及滑点倍数 币种 入场类型 入场时间北京时间 平仓时间北京时间 含滑点入场价 含滑点平仓价 有向数量 量比 退出原因 手续费U 已含滑点估算U 资金费净额U 净盈亏U 两版同时入场'.split())
 keys={(t['j'],t['k'],t['rule'],t['cost'],t['s'],t['open']) for t in trades}
 for t in sorted(trades,key=lambda r:(r['j'],r['cost'],r['open'],r['k'],r['s'],r['rule'])):
  j=t['j']; other='A' if t['rule']=='C' else 'C'
  same=(j,t['k'],other,t['cost'],t['s'],t['open']) in keys
  wr.writerow([slug(j),j,t['rule'],side(t['k']),t['cost'],t['s'],t['kind'],cn(t['open']),cn(t['close']),round(t['entry'],10),round(t['exit'],10),round(t['qty'],12),round(t['vr'],6),t['why'],*[round(t[k],9) for k in ['fees','slippage','fd','net']],'是' if same else '否'])
print(len(rows),len(trades),cn(1796560200000))

doc="""# 潮汐第三轮 · 双向波段的突破与回踩

**启用时间为北京时间 2026 年 12 月 20 日 03:21:32。** 这次在原 OKX 云端模拟账本上更新。两户均从本轮起点 00:52:04 延续，切换时各 50.00 U、零持仓、零成交。旧信号不补开。原定 12 月 29 日 04:29:49 结束。保持只读公开行情，不接入交易账户。

**判断**　新版在留出的 30 天里空头少亏 6.33 U，多头少赚 14.50 U，合计比旧版少赚 8.17 U。65 天分段净额相加，旧版 −10.86 U，新版 −15.33 U。继续运行的目的，是在后续行情上检验这两种入场方式。历史结果未证明新版更好，更没有证明适合实盘。

[逐段对照表](突破与回踩对照.csv) · [历史模拟成交明细](突破与回踩历史逐笔.csv) · [本轮每两天复核](cloud-report-v4/每两天复核.md) · [云端账本的本机副本](cloud-report-v4/index.html)

## 一、改了哪些判断

旧版 A 用小时区间决定方向，再等 15 分钟通道突破得到下一根收盘和放量确认。当前运行的 C 增加小时均线过滤，并允许趋势行情在首次回踩均线后重新启动时入场。两套条件同时出现只算一次，标为突破。止盈止损、仓位和到期日沿用原配置。

| 公开方法 | 本项目取用的部分 | 适用边界 |
|---|---|---|
| [Kristjan Kullamägi 的整理突破](https://qullamaggie.com/my-3-timeless-setups-that-have-made-me-tens-of-millions/) | 顺着已经形成的趋势寻找区间突破 | 原文主要研究股票。项目用通道和收盘确认近似，不复刻其选股、持有周期和仓位 |
| [Linda Raschke 访谈，第 78 页](https://lindaraschke.net/wp-content/uploads/2026/03/raschke_pt2_0304.pdf#page=3) | 动量趋势里的 EMA20 回踩 | 访谈用 ADX 判断强度。这里用小时区间和均线斜率筛选，条件由本项目定义 |
| [TradingRiot Adam 的市场拍卖理论](https://education.tradingriot.com/auction-market-theory) | 看价格走出区间后市场是否继续接受新价位 | 用收盘延续和合约张数量比近似。无法据此直接识别挂单吸收、主动买卖或真实成交密集区 |
| [Charles Le Beau 的吊灯止损，StockCharts 说明](https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-overlays/chandelier-exit) | 试验按波幅跟踪有利方向的价格 | 试验版 D、E 在达到 1R 后跟踪最有利收盘价与 2 倍 ATR，保留 2R 止盈。筛选期没有充分理由替换原退出法，未启用 |

以上资料说明方法的出处。作者个人收益未经本项目核验，以下具体周期和数值也不能归为作者原参数。

## 二、可复核的执行条件

研究标的为 OKX 的 BTC、ETH、BNB、SOL、XRP 五个 USDT 永续合约。以下按多头说明，空头反转所有方向判断。每分钟观测标记价，入场仅看已收盘的数据。策略源码见 [rules.mjs](rules.mjs)、[engine.mjs](engine.mjs) 与 [okx.mjs](okx.mjs)。

1. **定方向**　最近 24 根完整小时线的最高、最低记作 H、L，最近小时收盘为 P。要求 (P−L)/(H−L) > 0.65，且 P 高于小时 EMA20、小时 EMA20 高于 3 小时前。空头要求区间分位 < 0.35 且价在均线之下、均线下降。零振幅不参与。均线以窗口首个收盘价为初值，递推系数 2/21，小时用 100 根，15 分钟用 32 根。
2. **过滤波幅**　ATR 取最近 14 根 15 分钟真实波幅的算术均值，每根为 max(最高价, 前收盘) − min(最低价, 前收盘)。要求 ATR / 当前收盘在 0.33% 至 1.50% 之间，当前柱最高与最低相差不超过 3 ATR。
3. **通道突破**　前一根 15 分钟收盘高于再前面 20 根的最高点。最新收盘继续升高，且两次收盘之差不超过 1.5 ATR。空头看跌破最低点后延续。
4. **首次回踩**　前一根 K 线低点触及或下穿该时刻 EMA20，其前连续 6 根低点均高于各自均线。当前均线高于 6 根前，当前收阳，收盘超过前一根最高点，同时位于均线上方 1.5 ATR 内。空头相反。这里的“首次”只相对之前 6 根判断。
5. **量价和时效**　确认柱成交张数 / 此前 20 根成交张数中位数 ≥ 1.5。只为价格条件成立的币种取量，限流退避并按需补量，缺失或未收盘的量不放行。入场信号有效期小于 5 分钟，当前标记价偏离信号收盘价不得超过 0.5%。同一信号不重复用。
6. **仓位**　每户 50 U 模拟全仓，单笔 5 U 初始保证金 × 30 = 150 U 名义金额，每户最多 5 个不同币种，同时开仓名义总额上限 750 U。两户同币互斥。每日不限次数，亏损不暂停，仍须满足可用保证金及合约数量条件。
7. **退出**　初始距离 R = min(2%, max(0.8%, 2 × ATR / 信号收盘价))。以模拟成交价为基准，逆向 1R 止损、顺向 2R 止盈，触发价按合约价格步长取整。后续 15 分钟收盘达到顺向 1R 时，把止损移至顺向 0.25%。小时区间转到相反一端或持有满 12 小时也退出。按观测时标记价叠加滑点执行，移动止损仍可能净亏。12 月 6 日 20:30 的 ETH 回踩多单即以移动止损退出，净亏 0.6995 U。

## 三、同一批行情如何比较

本次补取历史接口遇到 HTTP 403，使用之前保存的 OKX 公开行情。北京时间 2026 年 10 月 14 日 00:00 起至 12 月 18 日 00:00 止，不含终点。每币有 93,600 根 1 分钟标记价、18,720 根 5 分钟成交量和 195 个结算费率。5 分钟成交张数按三根相加形成 15 分钟量。历史数据与之后的云端交易分开统计。

- 前 30 天选方案。A 为旧版，B 为 A 加小时均线，C 为 B 加首次回踩，D 为 C 加波幅跟踪止损，E 为 A 加同一跟踪止损。确定 C 后只对 A、C 做后续对照。按时间留出的 30 天以前研究过，最后 5 天另列，均不能当作从未看过的盲测。
- 依次切分 15、15、15、15、5 天。每段每个方向以 50 U 独立重置，末尾对未平仓位模拟结算。以下跨段金额为各段净额之和，回撤取单段内最坏值，不能把跨段数字当成一个账户连续运行的复利曲线或爆仓记录。
- 在每分钟开盘观测上一周期已收盘的信号，模拟入场及退出，段末用最后一分钟收盘结算。单边手续费 0.05%，单边滑点 0.06%，一进一出约 0.33 U。资金费按已公布费率与结算前一根小时收盘标记价估算。压力情景将单边手续费调至 0.10%、滑点调至 0.12%，资金费口径不变。模拟成交价改变会改变退出时间和后续开仓机会。
- 未重现云端网络延迟、逐笔盘口、分钟内触价、强平及严格合约步长。多币可同时向同一方向波动，5 U 初始保证金不构成单笔亏损上限。回测与实时模拟都可能低估风险。

### 筛选期的结果

| 方案 | 多头净额 U | 空头净额 U | 多头最坏回撤 | 空头最坏回撤 | 双倍成本两户净额合计 U |
|---|---:|---:|---:|---:|---:|
"""
for v in 'ABCDE':
 l=stats(v,'long',[1,2]);s=stats(v,'short',[1,2])
 both=sum(stats(v,k,[1,2],2)[2] for k in ['long','short'])
 doc+=f'| {v} | {l[2]:+.2f} | {s[2]:+.2f} | {l[-1]:.2%} | {s[-1]:.2%} | {both:+.2f} |\n'
doc+="""
C 在正常成本下比 A 两个方向均少亏，最差多头回撤降低，空头回撤相同。D 的双倍成本合计略好，但正常成本多空净额均弱于 C。所有候选筛选期合计亏损，因此本轮仅做模拟观察。

### 新旧策略分段结果

| 时段 | 方案 | 方向 | 平仓 | 回踩 | 胜率 | 净额 U | 最坏回撤 | 双倍成本净额 U |
|---|---|---|---:|---:|---:|---:|---:|---:|
"""
for group,js in [('10/14 至 11/13 筛选',[1,2]),('11/13 至 12/13 留出',[3,4]),('12/13 至 12/18 追加',[5])]:
 for k in ['long','short']:
  for v in ['A','C']:
   n,wins,pnl,fees,fund,pull,dd=stats(v,k,js)
   doc+=f'| {group} | {v} | {side(k)} | {n} | {pull} | {wins/n:.1%} | {pnl:+.2f} | {dd:.2%} | {stats(v,k,js,2)[2]:+.2f} |\n'
doc+="""
## 四、差异集中在哪里

按窗口、方向、币种、入场时间配对。留出 30 天中，两版同一时刻入场的 39 笔多单和 116 笔空单净额逐笔相同。下列少量不同交易解释了净额差异。入场过滤和同币占用都可能改变后续成交，不能把差异全归给均线。

| 留出期 | 仅旧版入场 | 仅新版入场 | 新版相对变化 |
|---|---:|---:|---:|
| 多头 | 4 笔，4 胜，+15.9246 U | 4 笔，1 胜，+1.4204 U | −14.5042 U |
| 空头 | 2 笔，0 胜，−3.8733 U | 2 笔，1 胜，+2.4561 U | +6.3295 U |

最后 5 天两版收益相同，没有回踩成交。全 65 天正常成本下，新版 269 笔中仅 7 笔回踩。回踩多单 3 笔全亏，合计 −4.1811 U，回踩空单 4 笔中 3 胜，合计 +3.2603 U。两者总共 −0.9209 U，不能据此断定某一方向更适用。这些回踩单只涉及 6 个不同入场时刻，部分跨币交易可能相关。

| 新版正常成本 | 平仓 | 交易手续费 U | 已计入成交价的滑点 U | 资金费净额 U | 最终净额 U |
|---|---:|---:|---:|---:|---:|
"""
for k in ['long','short']:
 z=pick('C',k,[1,2,3,4,5]).values()
 n,win,net,fees,slip,fund=details(z)
 doc+=f'| {side(k)} | {n} | {fees:.3f} | {slip:.3f} | {fund:+.3f} | {net:+.3f} |\n'
doc+="""
净额已扣手续费并计入模拟滑点和资金费。双倍成本下，留出期新版多头 −6.07 U、空头 −50.49 U，后者是两个独立 15 天窗口的净额之和。模拟的交易频率对成本敏感。

### 补充检验 · 新仓晚一分钟

为检验取量延迟的影响，固定原信号和正常成本，仅在每次 15 分钟收盘时禁止第一分钟开新仓，已有仓位仍每分钟管理。信号仍在原收盘时间后第 5 分钟失效。此项为选型后的敏感性检验，没有改动线上参数，不代表真实接口每次都会延迟一分钟。

| 11/13 至 12/13 | 即时多头 U | 即时空头 U | 即时合计 U | 延迟多头 U | 延迟空头 U | 延迟合计 U |
|---|---:|---:|---:|---:|---:|---:|
"""
delayed=sum([json.loads((w/(name+'-delayed.json')).read_text()) for name in ['train','test']],[])
for v in 'AC':
 base=[stats(v,k,[3,4])[2] for k in ['long','short']]
 lag=[sum(t['pnl'] for t in delayed if t['j'] in [3,4] and t['cost']==1 and t['rule']==v and t['k']==k) for k in ['long','short']]
 doc+='| '+v+' | '+' | '.join([f'{a:+.2f}' for a in [*base,sum(base),*lag,sum(lag)]])+' |\n'
doc+="""
新版多头在延迟情景下改善，空头恶化，合计由 +6.70 U 降到 −1.31 U。延迟会改变能否开仓、成交价与后续持仓，不能把差额直接视作一笔固定费用。后续复核应查看信号收盘与实际入场的间隔。

## 五、下一次复核

首次完整 48 小时截至 12 月 22 日 03:21:32，之后为 24、26、28 日同一时间，最后一段至原到期日。以云端最后有效采样时间判定是否已满 48 小时。本机每次同步会刷新[复核表](cloud-report-v4/每两天复核.md)。按平仓时间归段，按开仓原因区分突破和回踩。权益含未实现浮盈亏，与分段平仓净额可能不同。

1. 核对最后完整收盘、成交量候选和请求次数、限流次数、过期未开数及观测缺口。没有候选时，零请求无法验证真实取量是否恢复。
2. 分多空和两种入场比较成交笔数、净额、胜率、费用、单笔均值、回撤及同向并仓。优先检查回踩多单和移动止损后的净亏。
3. 一两笔交易或暂时无交易只描述现象。若要判断被过滤的突破是否会盈利，需要相同时间段的完整行情重跑 A 版，现有成交账本本身无法回答这个问题。每两天复核一次，不自动重调参数。

### 复现文件

[筛选计划](../../work/swing-dec20/plan.md) · [选型记录](../../work/swing-dec20/choice.txt) · [对照程序](../../work/swing-dec20/backtest.mjs) · [逐笔核对](../../work/swing-dec20/attribution.mjs) · [延迟试验](../../work/swing-dec20/delayed.mjs) · [版本比对](../../work/swing-dec20/compare.mjs)

回放统一使用改版前的引擎和固定的候选信号函数。用当前项目目录作工作目录，PowerShell 可按下列方式复现，结果写入研究目录，云端账本不受影响。历史行情依赖本机原研究文件夹。

~~~powershell
$work = (Resolve-Path '../../work/swing-dec20').Path
$study = 'STUDYPATH'
node "$work/backtest.mjs" "$work/before" "$study" train A B C D E
node "$work/backtest.mjs" "$work/before" "$study" test A C
node "$work/attribution.mjs" "$work/before" "$study" train A C
node "$work/attribution.mjs" "$work/before" "$study" test A C
node "$work/delayed.mjs" "$work/before" "$study" train A C
node "$work/delayed.mjs" "$work/before" "$study" test A C
node "$work/compare.mjs" "$PWD" "$study" test C
python -B "$work/report.py"
~~~

对照程序逐周期核验旧版 A 的信号。版本比对逐币、逐 15 分钟比较部署源码与候选 C 的方向、波幅及关键价，核验了后 35 天的 16,800 组信号。另有离线测试覆盖多空方向、同币互斥、保证金、反转、限流退避、量未确认、超时与到期结算。
"""
Path('突破与回踩策略.md').write_text(doc.replace('STUDYPATH',r'../../../../2026-12-18/crypto-trading-framework-skill-okx-1/study'),encoding='utf8')
