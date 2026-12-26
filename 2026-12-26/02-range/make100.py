from init import *
import csv,html,json,datetime,subprocess
def read(n):
 with Path('results',n+'.csv').open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
def money(s):return f'{float(s):.2f}'
def tab(head,rows):
 def cells(a,t):return '<tr>'+''.join(f'<{t}>{html.escape(str(v))}</{t}>' for v in a)+'</tr>'
 return '<div class="box"><table><thead>'+cells(head.split(),'th')+'</thead><tbody>'+''.join(cells(r,'td') for r in rows)+'</tbody></table></div>'
a={r[0]:r for r in read('100倍主对照')};m=read('分月汇总')
def stats(ids):return tab('做法 开仓 净胜率 余额 最大回撤 返65%余额 双倍成本余额',[[a[k][1],int(float(a[k][2])),money(a[k][4])+'%',money(a[k][6]),money(a[k][7])+'%',money(a[k][12]),money(a[k][15])] for k in ids])
cloud=json.loads(Path('evidence/100x.json').read_bytes())
assert cloud['policy']['leverage']==100 and cloud['mobile'] and cloud['policy']['strategy']=='pull'
doc=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>100 倍独立波段 · 反复做震荡能否增收</title>
<style>body{{background:#f3f5f4;color:#192f32;margin:0;font:16px/1.75 system-ui,"Microsoft YaHei",sans-serif}}main{{max-width:970px;padding:26px 18px 55px;margin:auto}}header{{background:#124b47;color:white;padding:20px 22px;border-radius:12px}}h1{{font-size:clamp(23px,4vw,35px);line-height:1.35;margin:.4em 0}}h2{{font-size:21px;margin:28px 0 10px}}p{{margin:10px 0}}small{{font-size:14px}}.box{{overflow:auto;background:white;border-radius:8px}}table{{width:100%;white-space:nowrap;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}}td,th{{padding:9px 12px;text-align:right;border-bottom:1px solid #e1e9e5}}th{{background:#dce9e6}}td:first-child,th:first-child{{text-align:left}}.warning{{background:#fff2da;padding:12px 15px;border-left:4px solid #b67925}}a{{color:#16645a}}details{{padding:12px 0}}summary{{cursor:pointer;font-weight:bold}}</style>
<main><header><small>独立波段模拟　/　BTC · ETH　/　2026 年 12 月 26 日</small><h1>100 倍已生效，交易规则未切换</h1>
<p>北京时间 08:38:13 改为 100 倍全仓。08:40:14 复查时权益 100 U，零成交、空仓，手机看板和自动采样均通过。原定 2027 年 1 月 9 日 21:04:07 结束。其他账户未改。</p></header>
<h2>震荡单提高了频率，没提高净收益</h2>
<p>以下都是本地模拟，和云端实际余额分开。BTC、ETH 共享 100 U，每笔按当时权益 5% 预算，100 倍，开仓数量向下取整，同币不双向，最多两仓。首单目标仓位约 500 U。主段为 2026 年 6 月 1 日至 12 月 23 日 10:00，系已多次研究的历史样本。</p>
{stats(['A','AT','AS','AW','T','S','W'])}
<p>触边指接近区间边缘后收回，刺破要求越过边界再收回。触边反手叠加原版后多开 143 笔，余额少了 104.13 U。前一笔震荡交易结束后 6 小时以内同币反向开仓的 23 笔净亏 42.09 U。这个差额含仓位变化与信号冲突，不能全部算作新增交易的直接损益。</p>
<p class="warning">原版在上述连续回放中盈利 38.47 U，但最大回撤 72.43%，交易成本翻倍后期末只剩 38.65 U。若选不同日期启动，每次只跑 15 天，191 个重叠区间中仅 72 个盈利，中位净亏 8.78 U。不能据此判断实盘能稳定盈利。</p>
<h2>100 U 的每一趟要走多远</h2>
<p>按单边手续费 0.05%、滑点 0.06% 估算，500 U 往返约消耗 1.10 U。忽略资金费、步长与出场价差的细小影响，净赚 4 U 需要顺向走约 (4+1.10)/500＝1.02%。原版还要求行情走到两倍初始止损距离，按止损 0.8% 至 2% 计算，主动目标通常要走 1.6% 至 4%。</p>
<p>以原版加触边为例，价格毛利 120.33 U，手续费 84.56 U，滑点 101.47 U，资金费净收约 0.04 U，最后净亏 65.66 U。即使按期末返还实付手续费 65% 计算，仍只剩 89.30 U。返佣未核实，不计入实时复利。原版加刺破在同一返还假设下剩 106.08 U，仍显著落后于原版同口径的 199.53 U。</p>
<h2>按 13 个完整月分别重启</h2>
<p>从 2025 年 11 月到 2026 年 11 月，每月第一天从 100 U 独立重算，月底结清。这样能单独观察每个月，不能把这些月收益直接相加。胜率为扣费后净赚大于零的平仓占比。</p>
{tab('策略 盈利月 达40单月 达75%月 同时满足月 月净利中位数 最差月 最好月',[[r[1],*r[3:7],*[money(v) for v in r[7:10]]] for r in m])}
<p>原版加触边每月都能达到 40 单，13 个月全部亏损。单独做刺破收回只有 3 个月盈利。主段 71 笔刺破中 56 笔硬止损，其中 22 笔的止损仍位于触发 K 线的极值以内。将止损改到影线外，期末从 36.50 U 变为 35.80 U。</p>
<p>2025 年 12 月在第一步未参与规则制定，单做刺破赚 14.93 U，叠加原版亏 17.92 U。调整影线止损前另取 2025 年 11 月，单做原刺破亏 36.33 U，影线版亏 47.19 U。两段都是较早的历史，不代表未来检验。</p>
<details><summary>只作诊断的小止盈实验</summary>
<p>仅下表取消 4 U 和保证金 80% 的门槛，保留两倍止损空间、扣费有利以及对侧区域的目标。未用于云端。这不是挂单网格，也未假定每次挂单都能成交。</p>{stats(['X','Y'])}</details>
<details open><summary>可复核的入场和退出条件</summary>
<p>每 15 分钟检查一次。24 小时首尾收盘差绝对值除以逐小时变动绝对值之和，小于 0.30 时试震荡。用信号前 24 根 15 分钟线定义 6 小时区间。T 需从内侧新触及上下 15% 的边缘，收盘回到区间且未过中线。S 额外要求刺破上沿或下沿。两边都碰就放弃。上沿做空，下沿做多，平仓后须有新信号才可再次开仓。与原版同时触发时原版优先。</p>
<p>入场前固定边界，目标在对侧 15% 区域内缘。T、S 的硬止损设在原边界外 0.25 ATR，W 移到信号线极值外 0.25 ATR。距离超过 2%、不足两倍止损空间或按对侧估价净收益不足 max(4 U, 实际保证金 × 80%) 时放弃。持仓期间触发止损、收出不利边界、超时 12 小时、期末结算均可退出。云端仍用原版波段规则。</p>
<p>信号只用已收线，至少 1 分钟后以分钟成交开盘近似执行，使用标记价检查止损并计实际历史资金费率。双倍情形为单边手续费 0.10%、滑点 0.12%，另测 3 分钟延迟、单边 0.06% 费用与 0.06% 或 0.12% 滑点。回撤含分钟开盘及收盘浮动权益，不能还原逐笔成交、盘口冲击、真实强平和实际网络延迟。费用及滑点为模型输入，不能当作个人账户费率。</p>
<p>行情与计算依据见 <a href="https://www.okx.com/docs-v5/en/">OKX 公开接口</a>、<a href="https://www.okx.com/zh-hans/help/how-to-calculate-the-contract-transaction-fee">合约手续费</a>与<a href="https://www.okx.com/zh-hans/help/perps-funding-fee-mechanism">永续资金费</a>。报告所有交易结果来自本地回放和独立模拟户的脱敏快照。</p></details>
<p><small>归档含 406 组不同检验、40,085 条场景成交行与 2,169 个窗口。相同历史时点在不同假设下反复出现，不能将它们看作独立真实订单。没有把历史盈利写入云端账户。</small></p></main></html>"""
store('results/100倍独立波段复核.html',doc.encode())
print('PASS HTML',len(doc.encode()),sha(doc.encode()))
