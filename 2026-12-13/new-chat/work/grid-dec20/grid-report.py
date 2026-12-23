import csv,json
from pathlib import Path
w=Path(__file__).resolve().parent
root=(w/'../../outputs/Tide50Cloud').resolve()
r=json.loads((w/'grid-replay.json').read_text(encoding='utf8'))
variants=json.loads((w/'grid-comparison.json').read_text(encoding='utf8'))
assert r['results']==variants['D']['results']
with (root/'BTC网格历史对照.csv').open('w',newline='',encoding='utf-8-sig') as f:
 wr=csv.writer(f)
 wr.writerow('方案 本金U 首单保证金U 起始北京时间 结束不含 成本倍数 净额U 期末权益U 最大回撤 平仓轮数 盈利轮数 胜率 平均净额U 交易费U 资金费U 最多补仓次数 持仓分钟占比 整轮止损次数'.split())
 for v,z in variants.items():
  for x in z['results']:
   wr.writerow([v,200,.5,x['from'],x['untilExclusive'],x['cost'],round(x['net'],6),round(x['equity'],6),format(x['dd'],'.3%'),x['closed'],x['wins'],format(x['winRate'],'.2%'),round(x['avgNet'],6),round(x['fees'],6),round(x['funding'],6),x['maxLayer']-1,format(x['exposure'],'.1%'),x['stops']])
with (root/'BTC网格21层.csv').open('w',newline='',encoding='utf-8-sig') as f:
 wr=csv.writer(f)
 wr.writerow('层数 已补次数 多头触发价除以锚点 空头触发价除以锚点 本层初始保证金U 本层名义U 累计初始保证金U 累计名义U'.split())
 total=0
 for i in range(21):
  amt=.5*1.01**i;total+=amt
  wr.writerow([i+1,i,round(1-.002*i,3),round(1+.002*i,3),*[round(x,8) for x in (amt,30*amt,total,30*total)]])
text="""# BTC 永续 · 200 U 马丁网格模拟

**已在原手机看板增加独立网格。** 北京时间 2026 年 12 月 20 日 05:57:11 开始，2026 年 12 月 29 日 04:29:49 到期。资金与交易记录单独存储，行情采样和自动唤醒独立。原双向波段仍为两个各 50 U 的单向账户。网格自行选方向，与波段持仓互不限制。所有交易均为模拟。

[最新本机状态](cloud-report-grid/状态.md) · [模拟成交](cloud-report-grid/trades.csv) · [21 层金额](BTC网格21层.csv) · [历史对照](BTC网格历史对照.csv)

## 运行规则

采用你给出的“小首单”方案，保留 200 U 虚拟本金。BTC-USDT 永续模拟 30 倍全仓，首单 0.5 U 保证金，名义金额 15 U。最深为首单加 20 次补仓，满层累计保证金 11.619597 U、开仓名义金额 348.587911 U。满层名义额约为初始权益的 1.74 倍，仍可能损失超过已用保证金。模型只读取 [OKX 公开市场数据](https://www.okx.com/docs-v5/en/)。分层和整轮退出概念参考 [OKX 合约马丁说明](https://www.okx.com/en-gb/help/iv-futures-dca-martingale)，以下参数和判断由本次模拟定义。

1. **选择方向。** 每分钟取 BTC 标记价。用最近 100 根已完成小时线算 EMA20，第一根收盘作初值。最新小时收盘在均线上方且均线高于 3 小时前时看多，低于均线且均线下降时看空。其余时间不发起新一轮。
2. **首单。** 看多时，前次观测价在当前小时 EMA20 或以下，当前标记价向上穿回，且距离不超过 0.2%。看空时相反。等待两次连续有效观测，间隔超过 150 秒时不推测跨越过程。
3. **补仓。** 首单信号标记价为锚点 P。多单第 n 个补仓格为 P × (1 − 0.002n)，空单为 P × (1 + 0.002n)。每层保证金 0.5 × 1.01ⁿ U，n 从 0 至 20。首次触碰后须在后续观测中往盈利方向穿回该格，回穿距离小于一格才补。单次最多成交一层，跨格不追补，禁止多空同时持仓。可用保证金不足时不补。
4. **退出。** 整轮止盈按含入场滑点的加权均价顺向 0.8% 触发。止损按锚点逆向 4.6% 触发。小时方向确认反转时整轮退出。平仓后最早在下一个 15 分钟时点重新等首单信号，方向可以更换。没有每日停开或亏损暂停。
5. **记账。** 单边手续费 0.05%、单边滑点 0.06%，均按模拟成交计。资金费按 OKX 已结算费率、结算前持有的净数量与上一根小时线收盘标记价估算。数据延迟时可能后补，到期后不再继续采集。到期以最后有效标记价及滑点结算全部剩余持仓。

### 为什么降低首单

5 U 首单配上直接逆向补仓，在最初原型的三个独立回放窗口都接近或超过 200 U 亏损。模拟没有执行交易所强平，允许出现负权益。按保守方案把首单改为 0.5 U，同时改为等待回穿再补。合成的极端行情中，若逐层补满并在整轮止损价附近退出，多头约亏 9.70 U，空头约亏 9.47 U。若 BTC 在约 5 万美元附近再逆向跳空 900 美元，损失扩大到约 16.10 U 和 15.63 U。测试未含资金费。止损线不能保证实际最大亏损。

## 65 天历史对照

本次读取保存在本机的 OKX 历史数据，含 93,600 根分钟标记价、1,560 小时和 195 次资金费结算，额外用 100 根小时线预热。每段起点重新设置 200 U，右端不含，按北京时间计算。每分钟用当分钟开盘标记价观测一次，末尾按最后观测价结算。价格变动会影响能否补到下一格。下表采用 0.5 U 首单和同样的 20 次补仓上限。

| 方案 | 10/14 至 11/13 | 11/13 至 12/13 | 12/13 至 12/18 | 最差段回撤 | 双倍成本最差段回撤 |
|---|---:|---:|---:|---:|---:|
"""
for v,label in [('A','A　顺小时趋势开仓，直接到格补'),('B','B　在 A 上增加小时反向平仓'),('C','C　在 B 上增加首单均线回穿'),('D','D　在 C 上要求每层回穿再补，已启用')]:
 a=variants[v]['results']
 base=a[::2]
 text+='| '+label+' | '+' | '.join(format(x['net'],'+.2f')+' U' for x in base)+f" | {max(x['dd'] for x in base):.2%} | {max(x['dd'] for x in a[1::2]):.2%} |\n"
text+="""
**四种方案的三个窗口净额都为负。** 按每段最大回撤和费用增加后的表现选用 D，仅做前向模拟。三个窗口正常成本合计 120 轮，盈利 46 轮，分段净额相加 −9.32 U。双倍手续费及滑点共 115 轮，各段净额相加 −16.40 U。分段相加无法代替单账户连续收益。正常成本历史中最多只补 4 次，20 次补满通过合成路径测试，真实尾部风险仍未知。

选择规则时已见过这些历史数据，未提供全新样本外证据。模拟使用小数 BTC，合约最小数量按公开规则检查，未还原严格下单步长、真实盘口、分钟内路径、强平、网络故障或费率公布延迟。历史回测记录与线上模拟账本分开。

## 查看与核对

手机沿用原地址和查看权限。点击“BTC 马丁网格”展开层数、均价、下一格、整轮止盈止损及最近 24 条成交。电脑双击“04-同步BTC网格.cmd”可独立刷新本机状态、完整成交和快照。网格到期后同步将同时生成 final.md。“03-提前结束云端模拟.cmd”只处理原波段，无法停止网格。手动结算网格需使用独立的“05-提前结算BTC网格.cmd”并输入指定确认词，结算后无法重开本轮。

[网格引擎](grid.mjs) · [云端读取与存储](grid-runtime.mjs) · [历史回放](../../work/grid-dec20/grid-replay.mjs) · [方案对照](../../work/grid-dec20/grid-compare.mjs) · [合成场景测试](../../work/grid-dec20/grid-test.mjs)

复现使用本机既有历史数据。以下命令从本项目目录执行，仅运行离线测试和生成报告。

~~~powershell
node ../../work/grid-dec20/grid-test.mjs
node ../../work/grid-dec20/grid-replay.mjs
node ../../work/grid-dec20/grid-compare.mjs
python -B ../../work/grid-dec20/grid-report.py
~~~
"""
(root/'BTC马丁网格.md').write_text(text,encoding='utf8')
print('Report written',total,30*total)
