from audit import *
target=p.parent/'outputs'/'稳定性复核'
target.mkdir(exist_ok=True,parents=True)
def write(name,header,rows):
 with (target/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(header.split('|'))
  for row in rows:
   assert len(row)==len(header.split('|'))
   w.writerow([round(x,8) if isinstance(x,float) else x for x in row])
def met(z):
 return [groups[z['group']],variants[z['variant']],costs[z['cfg']],terms.get(z.get('term'),'滚动30天'),dt(z['lo']),dt(z['hi']),z['openN'],z['w'],share(z)*100 if z['openN'] else None,z['pnl'],z['pnl']/z['openN'] if z['openN'] else None,z['bottom'],100*z['dd'],z['feeTotal'],z['funding'],z['pt'],z['least'],z['blocked']]
hd='本金规则|策略|场景|期间|北京时间开始|结束不含|笔数|净胜数|净胜率%|净额U|每笔净额U|最低权益U|回撤%|手续费U|资金费净收U|主动止盈数|最小主动止盈U|保证金不足检查数'
write('滚动窗口',hd,map(met,r))
write('各期明细',hd+'|滑点U|扣除最大五笔净盈利后U|在场分钟比例%|最大仓位名义额U|平均初始保证金U',(met(z)+[sum(x['slip'] for x in z['trades']),drop(z,5),z['on']*6000000/(z['hi']-z['lo']),z['maxN'],statistics.mean(t['margin'] for t in z['trades']) if z['openN'] else None] for z in records))
write('交易记录','仓位|策略|成本及延时|期间|合约|方向|信号类型|信号|开仓|退出|张数|保证金估值U|名义额U|含滑点开价|含滑点平价|手续费U|已含滑点U|净资金费U|净额U|退出方式',([groups[z['group']],variants[z['variant']],costs[z['cfg']],terms[z['term']],t['s'],'多' if t['side']==1 else '空',t['type'],dt(t['bar']),dt(t['start']),dt(t['end']),t['contracts'],t['margin'],t['notional'],t['entry'],t['exit'],t['fees'],t['slip'],t['fund'],t['net'],t['why']] for z in records for t in z['trades']))
iso=json.loads(Path('isolated.json').read_text())
write('只改超时退出','仓位|币种|方向|开仓时间|入场价|合约张数|12小时净额|24小时净额|48小时净额|24小时退出原因|48小时退出原因|48小时与12小时差值',([groups[u['group']],x['s'],'多' if x['side']==1 else '空',dt(x['start']),x['entry'],x['contracts'],x['net'],y['net'],z['net'],y['why'],z['why'],z['net']-x['net']] for u in iso for x,y,z in [u['points']]))
def f(x):return f'{x:.2f}' if x is not None else '—'
def pct(x):return f'{x*100:.2f}%' if x is not None else '—'
def results(g,v):
 z=rec(g,v);q=group(g,v)
 return [variants[v],z['openN'],pct(share(z)),*[f(rec(g,v,c)['pnl']) for c in costs],pct(z['dd']),f(drop(z,5)),sum(t['cash']>100 for t in q),f(min(t['cash'] for t in q))]
def detail(g,v):
 z=rec(g,v)
 return [variants[v],*[f(rec(g,v,'base',t)['pnl']) for t in months],f(rec(g,v,'high','Jul')['pnl']),f(rec(g,v,'base','old')['pnl'])]
def tab(head,rows):
 return '<div class="wrap"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in head.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div>'
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>100 U 波段稳定性 · 持仓期限与成本检验</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f0f4f4;color:#183541;line-height:1.72;font:16px/1.77 'Microsoft YaHei',system-ui,sans-serif}}main{{max-width:1110px;margin:auto;background:white;padding:4% 5% 6%}}h1,h2,h3,b{{line-height:1.36;color:#0c3640}}h1{{font-size:clamp(27px,4.6vw,43px);margin:14px 0}}h2{{margin:36px 0 13px;border-top:1px solid #d8e4e4;padding-top:21px;font-size:23px}}h3{{font-size:18px;margin:22px 0 4px}}p{{margin:9px 0}}a{{color:#006962}}.eyebrow{{color:#126656;letter-spacing:1px;font-weight:700}}.warning{{border-left:5px solid #b44521;background:#fff3ec;padding:14px 18px;margin:20px 0;color:#742b12}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}.cards div{{padding:14px 16px;background:#eef7f6;border-radius:8px}}.cards b{{display:block;font-size:30px;color:#006b67}}small,.note{{display:block;font-size:14px;color:#526974}}.wrap{{overflow:auto;margin:15px 0;border:1px solid #dde7e8;border-radius:7px}}table{{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}}td,th{{padding:9px 11px;text-align:right}}th{{background:#164651;color:white}}td:first-child,th:first-child{{text-align:left}}tbody tr:nth-child(even){{background:#f3f7f7}}tbody tr:hover{{background:#e1f1ee}}svg text{{font:14px system-ui;fill:#425965}}svg{{min-width:580px;display:block}}.leg{{font-size:14px;margin:10px}}li{{margin:6px 0}}@media(max-width:660px){{main{{padding:22px 15px}}.cards{{grid-template-columns:1fr}}.cards div{{padding:10px 14px}}.cards b{{display:inline;font-size:22px;margin-right:10px}}body{{font-size:15px}}table{{font-size:13px}}td,th{{padding:7px}}}}@media print{{main{{padding:0}}h2,h3{{break-after:avoid}}tr,.wrap{{break-inside:avoid}}.wrap{{overflow:visible}}td,th{{font-size:10px;padding:4px}}body{{font-size:12px}}}}
</style></head><body><main>
<div class="eyebrow">研究记录　/　2026 年 12 月 23 日　/　OKX USDT 永续</div>
<h1>哪些改动能让 100 U 账户少依赖几笔大赚？</h1>
<p>多空共用 100 U，同币互斥，最多 5 币。北京时间 2026 年 7 月 1 日至 12 月 23 日 10 时前。观察 BTC、ETH、BNB、SOL、XRP。云端方向账户与马丁网格没有改动。</p>
<div class="warning"><b>暂缓上线。</b> 最值得继续验证的是到 12 小时时检查趋势，再决定是否让盈利交易继续持有。它改善了单笔净期望，但 9 月和 10 月仍然连续亏损，收益集中在 12 月，成本翻倍仍亏损。条件延长是在看过本轮结果之后追加的实验，没有独立的未来验证。</div>
<div class="cards"><div><b>+0.217 U</b>条件延长每笔平均净额</div><div><b>71 / 146</b>该组期末亏损的首月窗口</div><div><b>−19.68 U</b>该组双倍成本全期净额</div></div>
<h2>1　先看能否把盈利单留住</h2>
<p>以下动态组按账户权益估算下单量，同时过滤目标前方存在阻力或支撑的信号。只改变到期处理。原规则满 12 小时退出，固定延长组把最长时间改为 24 或 48 小时。条件延长组在原 12 小时到期的那一分钟，只有移动保护已启动并且最近已收小时趋势仍然同向才延续至最多 48 小时。所有方案仍会提前执行单笔止损、移动保护、趋势反转或主动止盈。</p>
{tab('动态对照|净胜 / 笔数|每笔净额 U|平均盈利 U|平均亏损 U|主动止盈|去掉最赚5笔后 U|最差30天余额 U',[[variants[v],f"{z['w']} / {z['openN']}",f"{z['pnl']/z['openN']:.3f}",f(statistics.mean(t['net'] for t in z['trades'] if t['net']>0)),f(statistics.mean(t['net'] for t in z['trades'] if t['net']<0)),z['pt'],f(drop(z,5)),f(min(a['cash'] for a in group('dynamic',v)))] for v in ['original','hold24','hold48','conditional'] for z in [rec('dynamic',v)]])}
<p>单笔净期望为全部平仓净额之和除以笔数，净额已扣手续费与滑点，包含净资金收付。动态 12 小时胜率 48.26%，条件延长 47.65%。平均盈利由 0.92 U 上升至 1.41 U，平均亏损绝对值也从 0.76 U 上升至 0.86 U。动态仓位随权益变化，平均保证金也从 2.23 U 变为 2.61 U。直接扣除最大 5 笔净利只用于看利润集中程度，不重新安排其余订单。</p>
<h3>同一笔交易，晚一点退出会怎样</h3>
<p>单独固定原交易的方向、入场时刻、价格和张数，只复算原先满 12 小时退出的交易。原 62 笔到期交易全部还原，结果如下。每笔独立延长，忽略延长后可能占用资金而排挤其他交易，所以不可把此表收益叠加进组合。</p>
{tab('到期原单|样本|原12小时 U|改24小时 U|改48小时 U|48小时变好 / 变差',[['固定仓位',28,'16.95','29.99','30.50','11 / 17'],['动态仓位',34,'24.76','44.27','48.33','17 / 17']])}
<p>动态组改成 48 小时后，原 34 笔中有 11 笔最终主动止盈，也有 3 笔转为初始止损退出。延长不是每笔都获益。条件延长只是一项事后提出的筛选假设，尚无证据表明比直接放宽到 48 小时更可靠。</p>
<h2>2　全期收益是否只依靠某个月</h2>
<p>下面按平仓时间汇总同一个连续账户的净盈亏。12 月只到 23 日 10 时。此表体现已平仓贡献，跨月未平仓的浮动盈亏另计入全期最大回撤。</p>
{tab('动态对照|7月|8月|9月|10月|11月|12月未满|全期 U',[[variants[v]]+[f(sum(t['net'] for t in z['trades'] if int(dt(t['end'])[5:7])==m)) for m in range(7,13)]+[f(z['pnl'])] for v in ['original','hold24','hold48','conditional'] for z in [rec('dynamic',v)]])}
<p>条件延长全期赚 36.94 U，12 月贡献 30.57 U，占约 83%。7 至 11 月合计仅赚 6.37 U。按方向分，多头贡献 31.96 U，空头贡献 4.98 U。不能根据有限行情直接删除空头。146 个逐日起跑的 30 天窗口中，75 个期末盈利，71 个亏损，余额中位数 100.71 U。窗口重叠 29 天，这些频次不代表未来概率。</p>
<h2>3　所有对照和成本压力</h2>
<p>下表均以同一笔 100 U 连续运行。金额为 U。普通条件假设单边手续费 0.05%、不利滑点 0.06%，信号后 1 分钟开始尝试。1.5 倍和双倍只放大两项成本，开仓风险预算公式中的费率估计保持基准值，实际仓位仍会因权益、成交、取整和过滤而变化。3 分钟延迟用普通成本。去掉最赚 5 笔后的净额、回撤和窗口只展示普通成本。仅回踩的动态方案总共只开 1 笔，不能用来证明 100% 胜率或通过成本检验。</p>
{''.join('<h3>'+groups[g]+'</h3>'+tab('改动|交易|净胜率|净额|1.5倍|双倍|延迟3分|最大回撤|去前5|盈利窗口|最差30天余额',[results(g,v) for v in variants]) for g in groups)}
<p>固定 5 U 组只调整时限到 48 小时，普通成本净赚 13.75 U，但 1.5 倍已亏 30.48 U，最大回撤为 48.58%。动态与固定两组之间还有入场空间过滤的差异，不能把两组之间的差额全部归因于仓位。单独加 4 小时趋势确认或把多空移动保护同时改为分钟确认，均未消除成本风险。</p>
<h2>4　分月独立重置的历史核验</h2>
<p>每月零点另以 100 U 独立开始，终点按成交线近似平仓，和前面的连续账户不相加。前八个版本的规则在看到 7 月交易结果前固定，8 月之后为已有样本。7 月末一小段曾用于 8 月指标预热，7 月属于较早历史留出检验。最后一行条件延长已看过全部数据，仅供探索。</p>
{''.join('<h3>'+groups[g]+'</h3>'+tab('改动|7月|8月|9月|10月|11月|7月双倍|8月起连续',[detail(g,v) for v in variants]) for g in groups)}
<h2>5　交易目标与复核边界</h2>
<ul><li>条件延长动态组 170 笔，81 笔净胜，26 笔主动止盈，最低净止盈 4.00017 U。7 至 11 月按连续账户开仓时间计为 26、21、26、20、38 单，12 月未满月不判定。三条目标没有同时达成。平均初始保证金 2.61 U，5 U 为对照上限。若坚持每笔按 5 U 目标下单，应以固定仓位组为准。</li>
<li>同币单向互斥。15 分钟突破或回踩信号、最近已收小时趋势、历史资金费及成交量过滤沿用上轮。止损距离为两倍 ATR14 除以价格，限制在 0.8% 到 2%。达到一倍风险距离后启动移动保护，多头按分钟检查、空头按收完的 15 分钟检查。主动止盈须同时满足 2R 及实际模拟净赚至少 4 U。触线不代表真实成交，分钟内路径和跳价仍有不确定性。</li>
<li>动态组在单笔计划风险 1%、组合计划风险 2%、名义敞口上限 2 倍账户权益和每笔最多 150 U 之间取最紧限制。名义额按公开张数步长向下取整。若方向上的前一北京日或最近完整 4 小时高低点挡在估算目标前则放弃。各公式见复算包。风险预算不构成最大亏损保证。</li>
<li>以公开成交 K 线近似执行价，标记价触发和估值。资金费按实际结算率和结算前标记收盘估算。滑点已计入成交价。公开数据未包含用户私有费率、真实排队、强平处理及订单回报。详见 <a href="https://www.okx.com/historical-data">OKX 历史行情</a>、<a href="https://www.okx.com/help/how-to-calculate-the-contract-transaction-fee">合约手续费说明</a>和<a href="https://www.okx.com/en-eu/help/how-to-set-up-profit-and-stop-loss-of-contract-transactions">止盈止损规则</a>。</li>
<li>共 72 套版本与场景组合，10,512 次滚动窗口、504 次含明细回放。复核 33,331 条重复场景下的交易记录。没有模拟成交落入零成交分钟。重叠场景不能当成独立交易。所有组均为历史研究，无真实资金或上线操作。</li></ul>
<div class="warning"><b>后续研究顺序</b>　冻结 12、24、48 小时和条件延长四个版本，用新的未看行情并行做纸面检验。分别跟踪净额、最差 30 天、回撤、最大五笔利润贡献、真实买卖报价和交易延迟。若连续亏损月与成本敏感性未改善，保留不交易的选择。本轮没有新增云端任务。</div></main></body></html>"""
(target/'100U盈利稳定性.html').write_text(page,encoding='utf8')
