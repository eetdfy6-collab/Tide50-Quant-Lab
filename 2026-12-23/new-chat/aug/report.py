from reach import *
from zipfile import ZipFile, ZIP_DEFLATED
target=p.parent/'outputs'/'P0第二轮'
target.mkdir(parents=True,exist_ok=True)
def csvout(name,heading,rows):
 with (target/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(heading.split('|'))
  for row in rows: 
   assert len(row)==len(heading.split('|'))
   w.writerow([round(x,8) if isinstance(x,float) else x for x in row])
info='方案|成本|区间|起点北京时间|终点不含|开仓数|净胜笔数|净胜率%|期末U|净盈亏U|最低权益U|最低时间|最大回撤%|主动止盈数|最少主动止盈U|最多并发|最大总名义U|手续费U|资金净收U|在场分钟占比%|模拟同步跳价10%最差剩余U|保证金不足检查数|新空间拒绝数'
def result(z):
 return [plans[z['strategy']],costs[z['cfg']],terms.get(z.get('term'),'滚动30天'),dt(z['lo']),dt(z['hi']),z['openN'],z['w'],100*z['w']/z['openN'] if z['openN'] else None,z['cash'],z['pnl'],z['bottom'],dt(z['lowAt']),100*z['dd'],z['pt'],z['least'],z['used'],z['maxN'],z['feeTotal'],z['funding'],6000000*z['on']/(z['hi']-z['lo']),z['shock'],z['blocked'],z['denied']]
csvout('独立窗口',info,(result(z) for z in r))
csvout('连续及分月',info+'|滑点U已含在成交价中|平均每笔净额U|平均初始保证金U',(result(z)+[sum(t['slip'] for t in z['trades']),z['pnl']/z['openN'],statistics.mean(t['margin'] for t in z['trades'])] for z in records))
csvout('交易及止盈空间','方案|成本|区间|合约|方向|信号|开仓|退出|已含滑点开价|已含滑点平价|张数|名义U|初始保证金U|退出类型|手续费U|已含滑点U|净资金费U|净盈亏U|开仓估算目标距离%|12小时事后最有利净额U|最有利时刻',([plans[z['strategy']],costs[z['cfg']],terms[z['term']],v['s'],'多' if v['side']==1 else '空',dt(v['bar']),dt(v['start']),dt(v['end']),v['entry'],v['exit'],v['contracts'],v['notional'],v['margin'],v['why'],v['fees'],v['slip'],v['fund'],v['net'],100*v['needed'],v.get('maxnet'),dt(v.get('best'))] for z in records for v in z['trades']))
def f(x):return f'{x:.2f}'
def pct(x):return f'{x*100:.2f}%'
def tab(head,rows):
 return '<div class="wrap"><table><thead><tr>'+''.join('<th>'+h+'</th>' for h in head.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div>'

def principal(s):
 z=rec(s);a=rec(s,'double');g=group(s)
 return [plans[s],f(z['cash']),f(a['cash']),pct(z['dd']),f(min(x['cash'] for x in g)),f(min(x['bottom'] for x in g)),f(min(x['cash'] for x in group(s,'double'))),sum(x['cash']<100 for x in g)]
def current(s):
 z=rec(s);m='/'.join(str(z['entryMonths']['2026-'+mo]) for mo in ['08','09','10','11'])
 return [plans[s],m,f"{z['w']} / {z['openN']}",pct(z['w']/z['openN']),z['pt'],f"{z['least']:.4f}" if z['pt'] else '无样本',f(statistics.mean(t['margin'] for t in z['trades'])),f(z['feeTotal']+sum(t['slip'] for t in z['trades']))]
def hold(s):
 z=rec(s,'normal','Aug');a=rec(s,'double','Aug')
 return [plans[s],z['openN'],z['w'],pct(z['w']/z['openN']),f(z['pnl']),f(a['pnl']),pct(z['dd']),z['pt']]
def reach(s):
 n,k,t,g,m=bounds['full',s]
 return [plans[s],n,f"{g:.2f}%",k,pct(k/n),t]
def extra(s):
 return [plans[s]]+[f(rec(s,c)['pnl']) if group(s,c) else '同双倍' for c in costs]+[f(rec(s,'bad')['bottom'])]
def riskchart():
 labels=['base','roomBudget','roomHalf']; cs=['#ab431e','#006b67','#4661b1']
 parts=['<svg viewBox="0 0 800 272" role="img" aria-label="各首月起点双倍成本期末权益" width="100%" xmlns="http://www.w3.org/2000/svg">']
 y=lambda val:230-(val-50)*2.0
 for val in [60,80,90,100,120,140]:
  parts.append(f'<text x="40" y="{y(val)+5}" text-anchor="end">{val}</text><path d="M46 {y(val)} H782" stroke="{"#73828c" if val==100 else "#dae2e6"}" stroke-dasharray="6 2"/>')
 for s,c in zip(labels,cs):
  g=group(s,'double');points=' '.join(f'{50+723*i/114:.2f},{y(a["cash"]):.2f}' for i,a in enumerate(g))
  parts.append(f'<polyline fill="none" points="{points}" stroke="{c}" stroke-width="2.4"/>')
  for j,z in enumerate(g):
   if s=='base' and j in (0,15,31,46,61,76,92,105,114):parts.append(f'<text x="{50+723*j/114}" y="251" text-anchor="middle">{day(z["lo"])}</text>')
   parts.append(f'<circle cx="{50+723*j/114:.1f}" cy="{y(z["cash"]):.2f}" r="3" fill="{c}" opacity=".1"><title>{day(z["lo"])} · {plans[s]} · {f(z["cash"])} U</title></circle>')
 return ''.join(parts)+'</svg>'
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>100 U 波段研究 · 第二轮历史验证</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f0f4f4;color:#183541;line-height:1.72;font:16px/1.77 'Microsoft YaHei',system-ui,sans-serif}}main{{max-width:1110px;margin:auto;background:white;padding:4% 5% 6%}}h1,h2,h3,b{{line-height:1.36;color:#0c3640}}h1{{font-size:clamp(27px,4.6vw,43px);margin:14px 0}}h2{{margin:36px 0 13px;border-top:1px solid #d8e4e4;padding-top:21px;font-size:23px}}h3{{font-size:18px;margin:22px 0 4px}}p{{margin:9px 0}}a{{color:#006962}}.eyebrow{{color:#126656;letter-spacing:1px;font-weight:700}}.warning{{border-left:5px solid #b44521;background:#fff3ec;padding:14px 18px;margin:20px 0;color:#742b12}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}.cards div{{padding:14px 16px;background:#eef7f6;border-radius:8px}}.cards b{{display:block;font-size:30px;color:#006b67}}small,.note{{display:block;font-size:14px;color:#526974}}.wrap{{overflow:auto;margin:15px 0;border:1px solid #dde7e8;border-radius:7px}}table{{border-collapse:collapse;width:100%;font-size:14px;white-space:nowrap;font-variant-numeric:tabular-nums}}td,th{{padding:9px 11px;text-align:right}}th{{background:#164651;color:white}}td:first-child,th:first-child{{text-align:left}}tbody tr:nth-child(even){{background:#f3f7f7}}tbody tr:hover{{background:#e1f1ee}}svg text{{font:14px system-ui;fill:#425965}}svg{{min-width:580px;display:block}}.leg{{font-size:14px;margin:10px}}li{{margin:6px 0}}@media(max-width:660px){{main{{padding:22px 15px}}.cards{{grid-template-columns:1fr}}.cards div{{padding:10px 14px}}.cards b{{display:inline;font-size:22px;margin-right:10px}}body{{font-size:15px}}table{{font-size:13px}}td,th{{padding:7px}}}}@media print{{main{{padding:0}}h2,h3{{break-after:avoid}}tr,.wrap{{break-inside:avoid}}.wrap{{overflow:visible}}td,th{{font-size:10px;padding:4px}}body{{font-size:12px}}}}
</style></head><body><main>
<div class="eyebrow">OKX　/　单账户 100 USDT　/　第二轮　/　2026 年 12 月 23 日</div>
<h1>控制首月损失后，4 U 止盈还有多远？</h1>
<p>一个账户，多空共用 100 U，交易 BTC、ETH、BNB、SOL、XRP 的 USDT 永续合约。每种情形各自独立核算。网格不参加，不补钱，不做亏损暂停。本研究使用历史行情，未触及云端账户或交易所私有接口。</p>
<div class="warning"><b>判断　不切换模拟盘，不接实盘。</b> 七套规则全部未通过。控制仓位能让账户在不利行情中保留更多本金，但也会让固定 4 U 的止盈价离开仓价更远。双倍成本下，全部方案连续运行都亏钱。没有一种方案证明能稳定保本。</div>
<div class="cards"><div><b>56.89 U</b>原仓位双倍成本最差首月期末</div><div><b>51.63%</b>七方案全期普通成本最高净胜率</div><div><b>0 / 7</b>同时满足三项要求的方案</div></div>
<h2>一　新增 8 月较早留出检验</h2>
<p>在读取 8 月模拟结果前锁定七组规则。上一轮 9 月至 12 月已参与研究。新增 8 月数据只有月末很短的一段曾作为 9 月指标预热，未用其交易结果挑选本轮参数。这是时间上更早的检验，不代表上线后的实时表现。</p>
{tab('方案|开仓|净胜|净胜率|普通净额 U|双倍净额 U|普通最大回撤|主动止盈',[hold(s) for s in plans])}
<p>8 月原方案 26 单仅赢 9 单仍赚 6.16 U，成本翻倍则亏 8.06 U。此月动态仓位在双倍成本下仍净赚 1.57 U，但放到更长区间又转亏。8 月所有方案开仓数均不足 40，单月盈利不能解决这个问题。</p>
<h2>二　115 个不同起点的 30 天测试</h2>
<p>北京时间 2026 年 8 月 1 日至 11 月 23 日每天零点各用 100 U 空仓开跑，满 30 天结算。最差期末与最低观测权益可能来自不同起点。连续列从 8 月 1 日运行到 12 月 23 日 10:00 前，中途不重置。滚动窗口相邻重叠 29 天，不能把亏损次数当成未来概率。</p>
{tab('方案|连续期末 U|连续双倍期末 U|连续最大回撤|首月最差期末 U|首月最低 U|首月双倍最差期末 U|亏损窗口数',[principal(s) for s in plans])}
<div class="wrap"><div class="leg"><b style="color:#ab431e">━ 原仓位</b>　<b style="color:#006b67">━ 动态＋新空间</b>　<b style="color:#4661b1">━ 减半＋新空间</b>　双倍成本</div>{riskchart()}</div>
<small>横轴是独立起跑日，纵轴是满 30 天后的余额 U。表格和图可左右滑动。未标双倍的列均为普通成本。</small>
<p>普通成本的原仓位最差期末仍为 71.04 U，首月最低 69.55 U。新增窗口中，8 月 26 日至 9 月 25 日零点前遇到了更不利的双倍成本路径。原方案只剩 56.89 U，比上轮最差的 62.31 U 低 5.42 U。再叠加分钟内不利止损成交，仅剩 52.92 U。</p>
<p>“减半＋新空间”在普通成本下的最差首月期末为 94.18 U，最大连续回撤 14.95%，落在本轮额外观察的 10 U 亏损和 15% 回撤界限内。但它以更小的订单换来这项改善，双倍成本最大连续回撤仍有 16.64%，且没有主动止盈样本。</p>
<h2>三　严格复核用户的三条标准</h2>
{tab('方案|8 / 9 / 10 / 11月开仓|净胜 / 总数|合并胜率|主动止盈|最少净止盈 U|平均保证金 U|费滑合计 U',[current(s) for s in plans])}
<p>按同一个账户全期的开仓时间分月。12 月不完整，不参与每月 40 笔的判断。盈利要求为扣除双边手续费、滑点和资金费后严格大于零。移动保护、方向反转、超时和期末结算也计入净胜率，但不充当主动止盈。主动止盈必须同时满足两倍初始风险距离和模拟净额不低于 4 U。未发生主动止盈的组没有合格证据。</p>
<p>“动态＋旧空间”的净胜率最高，79/153，距离 75% 仍差 23.37 个百分点。普通成本收益最高的“动态＋新空间”净赚 19.06 U，胜率 49.32%，平均保证金约 2.37 U，完整月份仅 11 月超过 40 单，双倍成本亏损 10.42 U。两者都没有通过。</p>
<h2>四　用事后最有利价格检验止盈距离</h2>
<p>保持每笔入场方向、张数和价格不变，假设可以忽略中途止损与其他持仓冲突，在开仓后的 12 小时里选最有利的非零成交分钟高点或低点退出。计入固定费滑和实际结算资金费。该检查甚至暂时放宽了 2R 条件，仅判断有没有净赚 4 U 的价格机会。它是事后诊断，无法用作入场信号，不能把这种价格当作一定可以成交。</p>
{tab('方案|可完整观察12小时|入场预估目标距离中位数|曾可净赚4 U|占比|其中实际主动止盈',[reach(s) for s in plans])}
<p>样本右边界不足 12 小时的交易剔除，因此此处笔数少于上表。原方案对应 200 笔中 61 笔有机会。缩到“减半＋新空间”以后，134 笔只剩 1 笔。全期 137 笔的盈利都来自其他退出，39 笔移动保护、34 笔超时、63 笔初始止损和 1 笔期末结算，主动止盈为零。代表相同本金下的目标冲突，不能据此认定应降低用户要求。</p>
<h2>五　费用与执行假设</h2>
{tab('方案|普通净额 U|双倍净额 U|突发双倍净额 U|双倍叠加不利止损净额 U|该情景最低权益 U',[extra(s) for s in plans])}
<ul><li>普通成本按单边手续费 0.05%、不利滑点 0.06%，双倍情景二者都翻倍。动态方案会按更高损失估计缩仓。突发双倍只保持原先的预算费率，实际开平按双倍计算，其他判断仍使用模拟可见价格和成本。固定仓位下两种双倍相同。费率为假设，未使用任何真实账户的费率。</li>
<li>不利止损情景将分钟内触发的止损按基差调整后的触发价和本分钟最不利成交极值中较差者估算，再加滑点。该情景下，原仓位从 8 月一路运行至 11 月 25 日只剩约 4.37 U，随后余额不足以执行原定仓位。490 次开仓检查因保证金不足被拒，检查次数不能当作信号数或一笔实际强平。这发生在连续运行中，首月没有出现同样的结果。</li>
<li>执行条件与上轮保持一致。15 分钟已收信号，入场延迟一分钟，五分钟窗口，按公开张数步长向下取整，最多同时五个币种，同币互斥。分钟标记价触发，成交线开盘近似可成交基准。分钟内触及止损使用该分钟开盘的成交与标记价格之比调整。间隔期末市价估算平仓。实际资金费率乘结算前收盘标记价与带方向币数取负号，滑点已进入模拟成交价，未重复扣除。</li>
<li>最低权益按分钟开、收及成交事件估算。使用取得的合约规格和公开档位，未复现历史每一时点的维持保证金档位、撤单、部分强平、停机、盘口与排队。<a href="https://www.okx.com/help/iii-single-currency-margin-cross-margin-trading">OKX 全仓说明</a>与<a href="https://www.okx.com/en-eu/help/how-to-set-up-profit-and-stop-loss-of-contract-transactions">止损说明</a>表明，风险取决于账户保证金状态和实际执行情况。测试未亏光不构成安全承诺。</li></ul>
<h2>六　新过滤方法与复算</h2>
<p>基线从上轮的 FXG 研究规则继承，固定目标 150 U。旧空间用前一北京日和前一完整四小时方向极值，检查是否阻挡粗估目标。新空间按实际下取整后数量 Q、成交价 P、方向 d（多为 1、空为 −1）、单边手续费 f 与滑点 s 估算净 4 U 所需基准退出价 B = (dP + fP + 4/Q) / [(d − f)(1 − ds)]。若前述方向极值位于入场价与 B 和 2R 中较远目标之间，舍弃该币本次信号。未来资金费不预知，退出仍按已结算值核算。</p>
<p>动态方案每单初始损失估计占权益不超过 1%，同时持仓计划损失最多 2%，开仓时总名义不超过权益的 2 倍。减半方案分别为 0.5%、1%、1 倍。两组把 5 U 改作上限，保留 30 倍设置。风险预算在新入场时检查，未设置亏损停开或强制补资。详见复算包中的预先固定方案及代码。</p>
<p>新增 223,200 根成交分钟线及相应标记价。研究期五币合计 1,039,800 个币种分钟。重叠预热核验通过，625 个零成交分钟未命中本轮任何模拟成交。七套规则共 26 组配置、2,990 次 30 天滚动与 234 次详细回放。按合约张数、资金费与费用独立复算 14,546 条重复场景中的交易。与旧版重叠的六组各 84 个窗口逐项对照，期末、最低权益、回撤、笔数、净胜数及主动止盈数一致。<a href="https://www.okx.com/historical-data">OKX 行情归档</a>及<a href="https://www.okx.com/docs-v5/en/#public-data-rest-api-get-mark-price-candlesticks-history">公开行情接口</a>为数据来源。</p>
<div class="warning"><b>后续判断</b>　维持原云端模拟。若再做研究，应保留原 5 U、30 倍对照，单独检验信号是否能在风险允许的时间内覆盖成本与止盈距离。达到净胜率、频率、止盈要求后，仍需未参与调参的连续前向模拟及成交验证。本次没有启动新的 60 天跟踪，也没有修改既有到期日。</div></main></body></html>"""
(target/'100U第二轮复核.html').write_text(page,encoding='utf8')
