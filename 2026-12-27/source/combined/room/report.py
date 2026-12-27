from path import *
from html import escape
from html.parser import HTMLParser
from pathlib import Path
def js(x):return '—' if x is None else f'{x:.2f}'
def money(x):
 if x is None:return '—'
 return f'<b class="{"red" if x<0 else "teal"}">{x:+.2f}</b>'
def table(head,rows):
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+a+'</th>' for a in head.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
groups=['自然月','2025','2026','2024','2023','新留出','最近25天']
names=['23 个月','2025 全年','2026 前 11 月','2024 旧样本','2023 旧样本','新增 60 天','12 月前 25 天']
def at(n,g='自然月'):return next(i for i in summary if i['g']==g and i['n']==n)
def labelFor(k):return k+' '+label(k)
def block(chars):
 return table('条件 新增多单 胜单 胜率 单均U 新增净额U 双倍成本U 组合均值U 较DU',[[labelFor(k),z['entries'],z['green'],js(z['rate'])+'%',money(z['mean']),money(z['net']),money(at(k+'2')['net']),js(z['balance']),money(z['vsD'])] for k in chars for z in [at(k)]])
def acct(chars):
 return table('规则 每月末U 组合笔数 净胜率 最多月单 最大回撤 持仓时间 最低月末U 返费65%U 双倍成本U',[[labelFor(k),js(i['balance']),i['trade'],js(i['winPct'])+'%',int(i['maxCount']),js(i['dd'])+'%',js(i['held'])+'%',js(i['worst']),js(i['reb65']),js(at(k+'2')['balance'])] for k in chars for i in [at(k)]])
def period(g,s):
 d=next(r for r in parts if r['g']==g and r['n']=='V' and r['condition']=='越过又跌回')
 return [s,at('V',g)['periods'],d['num'],d['wins'],money(d['net']) if d['num'] else '—']+[money(at(k,g)['net']) if at(k,g)['entries'] else '—' for k in 'Vaq']+[money(at('a',g)['vsRef']),money(at('q',g)['vsD'])]
def decomp(k):
 z=at(k)
 return [k+' 对 '+z['ref'],money(z['saved']),money(z['retained']),money(z['added']),money(z['other']),money(z['vsRef']),str(z['better'])+' / '+str(z['equal'])+' / '+str(z['worse']),js(z['low'])+' 至 '+js(z['high'])]
def seq(n,g):
 z=at(n,g)
 return [n,names[groups.index(g)],z['entries'],z['netHit'],z['tp'],z['earlyCases'],z['earlyImproved'],z['earlyWorse'],money(z['earlyDelta'])]
def chart():
 lo=min(i['low'] for i in rows)-40;hi=max(i['high'] for i in rows)+50
 x=lambda i:64+740*i/(len(rows)-1);y=lambda v:20+220*(hi-v)/(hi-lo)
 s=['<svg viewBox="0 0 900 290" role="img" aria-label="2023 年 1 月 14 日同一段一分钟行情中，两档止损的先后差异">']
 for k in range(19800,20500,200):
  s.append(f'<path d="M62 {y(k)}H820" stroke="#dce6ee"/><text x="4" y="{y(k)+4}">{k}</text>')
 for k in (0,20,40,60,80,100,len(rows)-1):
  s.append(f'<text x="{x(k)-15}" y="266">{rows[k]["t"][-5:]}</text>')
 s.append('<polyline points="'+' '.join(f'{x(j):.2f},{y(i["mark"]):.2f}' for j,i in enumerate(rows))+'" stroke="#275399" stroke-width="2" fill="none"/>')
 for k,color,desc,dy in [(q['stop'],'#b7492a','双倍止损',-4),(p['stop'],'#076658','常规止损',13),(p['take'],'#076658','常规止盈',-3)]:
  s.append(f'<path d="M62 {y(k)}H820" stroke="{color}" stroke-dasharray="6 4"/><text x="825" y="{y(k)+dy}" fill="{color}">{desc}</text>')
 j=idx(q['exit'])-idx(q['entry'])
 s.append(f'<path d="M{x(j)} 20 V240" stroke="#a24724" stroke-dasharray="3 5"/><text x="{x(j)+5}" y="50">07:22 双倍成本退出</text>')
 return ''.join(s)+'</svg>'
eight=[r for r in lost if r['g']=='自然月' and r['n']=='V']
v=at('V');a=at('a');comb=at('q')
assert len(eight)==8 and round(total(eight),2)==-41.24 and wins(eight)==0
assert a['entries']==23 and a['green']==10 and at('c')['late']==0
assert not any(i['months40'] or i['months75'] for i in summary if i['g']=='自然月')
assert len(ac)==2448 and len(tr)==27217
assert all(i['n']!='V' or not i['dropped'] for i in select(en,'新留出'))
cands=[i for i in en if i['n']=='V' and i['group']=='自然月']
annual=table('期间 窗口 跌回笔数 跌回胜单 跌回净U 原多单U 取消后U 两筛选U 取消较原账户U 两筛选较DU',[period(g,s) for g,s in zip(groups,names)])
dec=table('入场 平仓 净额U 最佳净报价U 最终退出',[[i['entry'],i['exit'],money(i['net']),js(i['peakNet']),i['why']] for i in select(en,'最近25天','V')])
links=''.join(f'<a href="{i.name}">{i.stem}</a> ' for i in sorted(root.glob('*.csv')))
html=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BTC 跌回前高与止盈空间 · 离线研究</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#eef3f6;font:16px/1.75 'Microsoft YaHei',sans-serif;color:#152f43}}main{{max-width:1130px;margin:auto;padding:18px}}header,section{{padding:26px;background:white;border-radius:14px;margin-bottom:16px}}header{{background:#102f44;color:#fff}}header small{{color:#8fe0cc}}h1{{font-size:clamp(25px,3vw,36px);line-height:1.4}}h2{{font-size:22px;margin:0 0 10px}}h3{{margin-bottom:8px}}.nums{{display:flex;gap:30px;flex-wrap:wrap}}.nums b{{display:block;font-size:25px}}a{{color:#16569b;text-decoration:none;margin-right:15px}}nav{{padding:0 10px 14px}}.scroll{{overflow:auto;margin:14px 0}}table{{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}}th,td{{padding:9px;text-align:right;border-bottom:1px solid #dce5ea}}th{{background:#edf3fa}}td:first-child,th:first-child{{text-align:left}}tr:hover{{background:#f6fafd}}.teal{{color:#076658}}.red{{color:#b7492a}}small{{color:#486274}}aside{{padding:12px 16px;border-left:4px solid #257c79;background:#eaf6f4}}svg{{width:100%;min-width:700px}}text{{font-size:12px}}@media(max-width:650px){{main{{padding:7px}}header,section{{padding:15px}}.nums{{gap:15px}}th,td{{padding:8px}}}}
</style></head><body><main>
<header><small>潮汐研究室　/　OKX 永续合约　/　2026-12-27　/　历史模拟</small>
<h1>突破后跌回前高，这笔多单还开吗？</h1>
<p>主区间取消这些单可以少亏，但其他年份会错失盈利。加上止盈空间筛选后，整组账户仍比跳过这类多单少 0.89 U / 月。保留研究结果，暂不上云。</p>
<div class="nums"><div>原量价多单<b>10 胜 / 31 笔</b></div><div>跌回的 8 笔<b>−41.24 U</b></div><div>取消后账户月均变化<b>+1.48 U</b></div><div>新留出跌回样本<b>0 笔</b></div></div></header>
<nav><a href="#eight">八笔复核</a><a href="#room">止盈空间</a><a href="#mix">账户对照</a><a href="#cross">跨期与成本</a><a href="#method">复算与明细</a></nav>
<section><h2>01　用同一组行情检验三种应对方式</h2>
<p>北京时间 2025 年 1 月至 2026 年 11 月，逐月重置 100 U。新增多单只指 BTC 第二次试探前高的多单。D 不开这类多单，也关闭 BTC 直接突破多，保留其他回踩、空单及 ETH 双向。V 使用上一轮的放量与价格推进筛选。除标为净额合计的列外，组合均值按 23 个独立月末余额统计。</p>
{block('Vabcflmq')}
<aside>原来的 31 笔里，另 23 笔本身也亏了 35.85 U。取消 8 笔后，其余订单的仓位和余额改变，重新运行的 23 笔净亏 36.05 U。组合加上其他交易，总损失减少 {js(a['vsRef']*23)} U，平均每月改善 1.48 U。主区间 7 个月变好，16 个月不变。</aside>
<p>双倍成本列只含新增多单的累计净额。每行是完整独立回测，不能将行与行相加。只等五分钟的 b 组仍要求原有价格与资源复核。c 组还要重新收在前高之上且没有涨出追价上限。c 组和直接取消在此处成交相同，不能说已经验证了重新站稳后的反弹收益。</p></section>
<section id="eight"><h2>02　八笔亏损的逐单复核</h2>
<p>原信号时刻为 0，五分钟信号收盘在前高 K 上方，+1 分钟标记价跌回 K 或更低。再等一期时采用 +5 分钟的已收盘价判断，在 +6 分钟执行。中间四列为相对 K 的价差，单位美元。净额列单位 U。</p>
{table('信号时间 收盘−K +1分−K +5分−K +6分−K 平仓 原净额 多等后净额 等站稳未开原因',[[i['signal']]+[js(i[k]-i['K']) for k in ['close','minute1','minute5','minute6']]+[i['why'],money(i['net']),money(i['waitNet']),i['reason']] for i in eight])}
<p>原单 6 笔止损，1 笔移动保护，1 笔持仓超时。只等五分钟再复核，7 笔重开，合计 {money(sum(i['waitNet'] or 0 for i in eight))} U。增加重新站稳要求，5 笔到第 5 分钟仍没站上前高，2 笔收盘超过追价上限，1 笔先收复又跌回。原来这 8 笔中只有 2 笔曾按分钟报价达到最低净额，均未连续两分钟达标并在原退出前完成提前止盈。</p>
<h3>放宽到全部第二次试探</h3>{block('EABCFLMQ')}
<p>大写组以 E 为原规则，小写组以 V 为原规则，保留相同出场。E 包含部分相同机会，属于范围复核，不能当作独立新数据。取消规则在 E 原账本排除了 17 笔，其中 2 笔原本盈利。重跑多出 1 笔，净额仍亏 115.09 U。</p></section>
<section id="room"><h2>03　下单前要涨多少才够止盈</h2>
<p>令 p 为计入进场滑点的成交价，q 为 BTC 数量，f 为单边手续费率，s 为单边滑点率，G 为 max(4 U, 0.8 × 初始保证金)。达到最低净额所需的原始卖价为 <b>L = [p × (1 + f) + G / q] ÷ [(1 − s) × (1 − f)]</b>。开仓时不预知未来资金费，故预估值按零处理，实际账本逐次结算。另需标记价满足原止盈价 T，预估完整门槛取 max(L, T)，假设标记与成交报价相同。</p>
<p>原 31 笔相对未加滑点的进场报价，所需最低涨幅中位数 {js(st.median(i['advancePct'] for i in cands))}%，完整门槛中位数 {js(st.median(i['fullPct'] for i in cands))}%。假设名义本金约 500 U、入场保证金 5 U，单独净赚 4 U 需要 0.8% 加成本。实际数量取整、权益浮动和止盈价会改变所需涨幅。</p>
{table('原V账本在开仓时可见的信息 笔数 盈利 曾达净额 最终主动止盈 净额U',[[r['condition'],r['num'],r['wins'],r['goal'],r['tp'],money(r['net']) if r['num'] else '—'] for r in parts if r['g']=='自然月' and r['n']=='V' and r['condition'] not in ['越过又跌回','其他','波幅够']])}
<aside>用此前 24 个完整小时的最高标记价 H 代表上一层阻力。31 笔中，21 笔存在高于当前关口和报价的 H，却没有一笔能在抵达 H 前覆盖完整止盈门槛。另 10 笔没有可见的上方高点，先放行。由此可见，这组筛选实际留下的都是空间未知的单。原来被判为连净额也不够的 17 笔中，仍有 2 笔最终主动止盈，价格可以突破历史高点。</aside>
<p>F/f 检查 H≥L，L/l 检查 H≥max(L,T)，Q/q 同时加上跌回取消。没有上方高点时三组均放行。M/m 另外用信号根前 96 个完整小时分成 8 段，取各段最高价相对开盘价涨幅的中位数，按当前标记价估计可到达的价格。它只代表过去波动，不是未来涨幅上限。</p>
<h3>达到最低净赚门槛就卖会怎样</h3>
{table('原组 期间 交易 触及门槛 原主动止盈 改变退出 改善 变差 净变化U',[seq('V',g) for g in ['自然月','2024','2023','新留出','最近25天']]+[seq('E','自然月')])}
<small>追加诊断沿用原来成交和持仓，首次连续两个可退出分钟报价都达净额且尚未原定出场时，按第二个报价模拟平仓。仅逐单替换，未重开仓或重新计算后续数量，不能视为组合回报。不会按事后最高价卖出。</small></section>
<section id="mix"><h2>04　多空合并的 100 U 账户</h2>
{acct('DVabcflmqEABCFLMQ')}
<p>所有常规版本均未满足合并月开 40 单和净胜率 75%。V、a、q 完整账户平均单笔净收益分别为 {js(v['per'])}、{js(a['per'])}、{js(comb['per'])} U。返费按期末只返手续费的 65% 假设计入，不参与开仓权益。双倍成本为重新跑完整账户。回撤为各月中最差的分钟级含浮动盈亏回撤，持仓时间按至少一仓的分钟比例。</p>
<h3>少亏从哪里来</h3>
{table('新对原 跳过旧单U 共有订单变化U 新增订单U 其他交易变化U 月均差U 好/平/差月 月均差95%区间U',[decomp(k) for k in 'abclmqACQ'])}
<small>前三项和其他交易是 23 个月分别重置后的合计变化。按同一个月配对，用固定随机种子 2787 重抽 5,000 次，取均值差分位数。月份存在关联，多重尝试与先看过八笔亏损都会放大乐观偏差，区间只作描述。</small></section>
<section id="cross"><h2>05　其他时间段能不能复现</h2>
{annual}
<p>原、取消后、两筛选三列为 V、a、q 新增多单累计净额。最后两列是每期完整账户的平均差额。2025 和 2026 两行是主区间的拆分，不能与合计再相加。2024 年和 2023 年旧样本分别按 24 和 20 个独立 15 天窗口核对，不是连续整年。2024 年 V 组跌回 6 笔仍赚 10.89 U。2023 旧样本 2 笔也都赚钱。直接取消在不同年份的效果相反。</p>
<p>新增留出是北京时间 2023-01-05 至 03-06 零点前，独立重置四个 15 天窗口。该段早于主区间，无法代表未来表现。V 组仅有 2 笔，1 胜 1 负，净得 {money(at('V','新留出')['net'])} U，双倍成本后 {money(at('V2','新留出')['net'])} U。这两笔没有越过又跌回。没有事件就不能验证取消规则。</p>
<h3>同一笔多单为什么从赚 15.88 U 变成亏 7.50 U</h3>
<div class="scroll">{chart()}</div>
<p>图中蓝线为分钟开盘标记价。2023-01-14 06:41 的 BTC 多单，双倍滑点提高入场价，止损线从 {p['stop']:.1f} 移到 {q['stop']:.1f}。截至压力版本离场，最低观测标记价为 {worst:.1f}，恰在两条线之间。双倍成本版 07:22 止损，常规版一直持有到 08:38 主动止盈。价格和数量都重新计算，不能直接把手续费多扣一遍代替重跑。</p>
<h3>12 月 1 日至 25 日的连续模拟</h3>
{dec}
<p>25 天另用一个 100 U 账户连续重放，D 余额 {js(at('D','最近25天')['balance'])} U，V 余额 {js(at('V','最近25天')['balance'])} U，V 双倍成本 {js(at('V2','最近25天')['balance'])} U。V 全账户 20 笔，10 胜，最大回撤 {js(at('V','最近25天')['dd'])}%。上表只列其中三笔二试多单。该段在此前研究已用，非新样本，非当前云端余额。</p></section>
<section id="method"><h2>06　复核口径与文件</h2>
<p>冻结前五小时最高标记价 K 和此前完整 15 分钟 ATR14。首次试探需小时趋势向上，收盘在 24 小时区间上部 35% 且高于上升 EMA20，ATR 占比在 0.33% 至 1.5%。首次从下方触及 K 后跟踪最多三小时。至少出现一根后续五分钟收盘回落至 K−0.25 ATR 或更低，再到 K−0.1 ATR 附近或以上，构成二试。收盘与一分钟后标记价均需在 K±0.25 ATR 内，并保留原价格偏离、仓位和余额复核。V 再要求成交量与前 20 根五分钟量中位数的比值 R≥1，标记收盘较上一根的增量除以 ATR 后再除以 R≥0.25。</p>
<p>跌回条件为信号收盘高于 K 且一分钟后标记价不高于 K。A/a 取消，B/b 延到信号后第 6 分钟并按原价格范围复核，C/c 额外要求第 5 分钟收盘与第 6 分钟执行均高于 K 且不超过 K+0.25 ATR、小时趋势仍向上。只延迟原来可开仓的单子，期间同币另开仓则放弃，不回填旧价。</p>
<p>仅 BTC、ETH 的 USDT 永续全仓模拟，开仓保证金不超过开仓前权益 5%，100 倍，按数量步长取整，同时最多两仓，同币单向。止损距离用 2×ATR/信号收盘价，限制在 0.8% 至 2%。多单达到一倍止损距离后将保护线移至入场上方 0.25%，原主动止盈同时要求价格达到两倍止损距离及最低净额。止损、移动保护、小时趋势反向、12 小时超时与到期不受主动止盈门槛限定。先查前一分钟已完成的止损触发，按可用成交报价模拟。单边费 0.05%、滑点 0.06%，双倍试验分别为 0.10% 和 0.12%。按历史资金费率和前一分钟标记收盘近似结算。</p>
<p>Python 独立复核 {len(ac):,} 组账户区间、{len(tr):,} 条平仓记录、{len(signals)} 个候选与 {len(attempt):,} 次开仓判断。对照原版的 402 组账户与 4,533 笔交易完全一致。多套规则重复使用行情，不能当成独立样本。新增区间 BTC 14 个无成交分钟不用于模拟成交；五分钟聚合只取有成交的分钟。ETH 有 32 个资金费时间戳比整分钟偏移 1 至 2 秒，按所在分钟核算，未与开平仓冲突。分钟数据无法确定秒内先后、排队成交、历史保证金档位和真实强平价。没有调用私人账户或修改云端。</p>
<p>公开行情与字段核对　<a href="https://www.okx.com/historical-data">OKX 历史市场数据</a><a href="https://www.okx.com/docs-v5/en/">行情接口文档</a>　研究日期 2026-12-27</p>
<p>{links}<a href="复算说明.md">复算说明</a></p></section></main></body></html>"""
html=html.replace('模拟成交；五分钟','模拟成交。五分钟')
class Review(HTMLParser):
 def handle_starttag(self,tag,attrs):
  if tag=='a':
   h=dict(attrs)['href']
   if h.startswith('#'):assert 'id="'+h[1:]+'"' in html
   elif not h.startswith('https://'):assert (root/h).is_file()
Review().feed(html)
assert html.count('<table>')==html.count('</table>') and 'nan' not in html.lower()
dest=root/'跌回前高与止盈空间.html';data=html.encode()
if '--check' not in sys.argv:dest.write_bytes(data)
assert dest.read_bytes()==data
print('PASS report',len(ac),len(tr),len(signals),len(eight),len(data))
