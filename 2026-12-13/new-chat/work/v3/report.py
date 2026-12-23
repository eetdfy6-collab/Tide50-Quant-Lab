import json,csv
from pathlib import Path
from datetime import datetime,timedelta,timezone
root=Path(__file__).resolve().parent
out=root.parent.parent/'outputs/Tide50Cloud'
def read(file):return json.loads((root/file).read_text(encoding='utf8'))
dev=read('selection.json')['seg']
hold=read('holdout.json')['seg']
def cn(t):return datetime.fromtimestamp(t/1000,timezone(timedelta(hours=8))).strftime('%m-%d')
labels={'old5':'旧短线','old15':'旧波段','reclaim':'5 分钟假突破','pullback':'5 分钟首次回踩','washout':'5 分钟两根反转','band5':'5 分钟波动带回归','confirm':'15 分钟确认突破','squeeze':'15 分钟收缩突破','reject':'15 分钟两根反转','band15':'15 分钟波动带回归','stress-reclaim':'短线成本翻倍','stress-confirm':'波段成本翻倍'}
rows=[]
def table(segments,label):
 lines=['| 方案 | 平仓 | 盈利笔数 | 净盈亏 U | 手续费 U | 滑点 U | 资金费 U | 最差单段回撤 |','|---|---:|---:|---:|---:|---:|---:|---:|']
 for k in segments[0]['result']:
  group=[s['result'][k] for s in segments]
  n,w,p,f,s,u=[sum(a[x] for a in group) for x in ('n','win','pnl','fees','slip','funding')]
  dd=max(a['dd'] for a in group)
  lines.append(f'| {labels[k]} | {n} | {w} | {p:+.4f} | {f:.4f} | {s:.4f} | {u:+.5f} | {dd:.2%} |')
  if len(segments)==1:rows.append([label,cn(segments[0]['start']),cn(segments[0]['end']),labels[k],n,w,p,f,s,u,dd])
 return '\n'.join(lines)
s="""# 潮汐 · 第 2 轮策略研究和模拟记录

**结论**　15 分钟确认突破的净收益在两个留出窗口内一正一负，合计 +0.5229 U。手续费和滑点同时翻倍后合计 −0.1358 U。5 分钟假突破同期合计 −1.1423 U。没有证据说明系统能持续盈利。第二轮仅用虚拟资金，保留亏损的短线组检验其在新行情中的表现。

## 第一轮为什么亏损

[旧 OKX 账本](../第1轮结算-20261214/OKX/final.md)和[逐笔成交](../第1轮结算-20261214/OKX/trades.csv)均已封存。5 分钟和 15 分钟组各 4 笔全亏。按旧模型反算成交前的标记价，8 笔中 7 笔在计费前就已亏损。BTC 和 ETH 两次同向仓位有时间重叠，不能视作 8 次相互独立的判断。

| 第一轮 | 价格变动损益 U | 手续费 U | 滑点 U | 净资金费 U | 净盈亏 U |
|---|---:|---:|---:|---:|---:|
| 5 分钟 | −0.069400 | 0.037452 | 0.044943 | −0.000151 | −0.151946 |
| 15 分钟 | −0.152240 | 0.027110 | 0.032531 | −0.000406 | −0.212287 |

## 使用了哪些公开方法

- [Linda Raschke 的 Turtle Soup 规则介绍](https://www.whselfinvest.com/en-lu/trading-platform/free-trading-strategies/tradingsystem/38-turtle-soup)讨论突破区间后失败反转的现象。5 分钟对照组参考这个思路，观察前 20 根的边界，要求刺穿后反向收回、实体方向确认、距中点至少 0.66%，排除强逆势。另测试了[首次回踩思路](https://lindaraschke.net/wp-content/uploads/2026/03/raschke_pt2_0304.pdf#page=4)。
- [Rob Carver 的区间突破](https://qoppac.blogspot.com/2016/05/a-simple-breakout-trading-rule.html)用价格相对区间中点的位置衡量趋势。15 分钟主观察组要求上一根收盘越过此前 20 根的高点或低点，下一根收盘继续同向，最近一小时收盘处于过去 24 小时区间上方或下方的 35% 区域。禁止仅凭短均线交叉反复出入。
- [John Bollinger 的方法 IV](https://www.bollingerbands.com/tradenavigator-bbtk)把低波动、带外收盘和随后确认分开处理。对照测试了收缩突破和回归两类规则。上述周期和数值均为本次实验改写，任何交易员的业绩都没有被当作本实验的收益。
- [Wen 等关于加密资产日内动量与反转的研究](https://doi.org/10.1016/j.najef.2022.101733)指出两种现象会随市场状态变化。[Svogun 与 Bazán-Palomino 的研究](https://doi.org/10.1016/j.intfin.2022.101601)讨论交易成本对不同加密资产规则的影响。因此同时评估正反方向、扣费和压力场景。

## 数据和选取过程

使用币安 BTC、ETH、BNB、SOL、XRP 的 USDT 永续合约[标记价格 K 线](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Mark-Price-Kline-Candlestick-Data)与[历史资金费](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Get-Funding-Rate-History)。2026 年 9 月 9 日至 12 月 14 日零点，按北京时间计算，结束时刻不含在内。每币 27,648 根连续 5 分钟线，288 次资金费。前 6 天预热，其余分成 6 个单独的 15 天窗口。每段、每组独立从 50 U 起算。跨段金额只作算术汇总，不代表一笔连续投资，回撤列为各段中的最大值。

先在 9 月 15 日至 10 月 30 日测试四个候选，增加两根反转和波动带回归两类后共八个。初版按总盈亏与回撤评分时，极少交易的方案因交易少而占优，单笔净损失却更高。最后在开发期要求每种候选至少平仓 30 笔，按（合计净盈亏 − 25 U × 各段最大回撤比例之和）÷ 总平仓数排序。开发期改过候选和打分法，有过拟合风险，且每个候选的开发期合计净收益均为负。选定后固定规则，未根据留出成绩再次选参数。此前对旧策略用过 11 月 29 日后的行情，最后一段单列，不作为全新样本。

## 留出检验 · 10 月 30 日至 11 月 29 日

"""+table(hold[:2],'留出')+"""

较旧版，两组平仓笔数由 139 和 120 降至各 43。降低成本与减少暴露本身也会降低亏损。窗口数量和笔数有限，不能由此认定存在稳定盈利优势。

## 开发期候选汇总 · 9 月 15 日至 10 月 30 日

"""+table(dev,'开发')+"""

## 逐段结果

"""
for i,seg in enumerate(dev+hold):
 label='开发' if i<3 else '留出' if i<5 else '已见时期复查'
 s+=f"### {cn(seg['start'])} 至 {cn(seg['end'])} · {label}\n\n"+table([seg],label)+'\n\n'
s+="""## 计算方法与局限

- 信号只取当时已收盘的 K 线，下一根 5 分钟线开盘标记价模拟成交。每段结束按末根收盘标记价与滑点结算。每笔单边手续费 0.05%、滑点 0.06%，资金费按历史记录处理。表内已扣费，不再扣第二遍。压力测试把手续费和滑点同时翻倍，重新计算仓位和成交。
- 历史回放每 5 分钟观察一次，无法反映分钟内触价、跳空、盘口深度、排队和真实订单成交。下单单位用近似值，未重建各交易所历史规则。线上用 OKX 每分钟标记价和实际合约规则，估算结算时点的标记价。未模拟强平。二者口径不同，历史收益不并入模拟账户。
- 同组同时只持一个币种。日内最多开仓 2 笔，连续亏损 2 笔暂停新开仓 6 小时。日初权益回落 1% 时按下一次有效观察退出并暂停至次日，较初始本金回落 3% 后退出并锁定该组。行情中断、价格跳跃和成交费用可导致实际模拟损失超过阈值。
- [逐段可下载 CSV](第二轮逐段回放.csv) · [原始数据清单](../../work/v3data/manifest.json) · [回放脚本](../../work/v3/replay.mjs) · [新策略源代码](rules.mjs)。
"""
(out/'第二轮研究与回放.md').write_text(s,encoding='utf8')
with (out/'第二轮逐段回放.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['阶段','开始日期','截止日期不含','策略','平仓数','盈利笔数','净盈亏USDT','手续费USDT','滑点USDT','净资金费USDT','最大回撤比例']);w.writerows(rows)
print(len(rows),len(s))
