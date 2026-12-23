from analysis import *
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
import json,html
esc=html.escape
def fmt(x):
 if x is None:return '—'
 if isinstance(x,float):return f'{x:,.0f}' if x.is_integer() else f'{x:,.2f}'
 return str(x)
def band(x):return fmt(x['lo'])+('–'+fmt(x['hi']) if x['lo']!=x['hi'] else '')
def cash(x):return f"{x:+.2f}" if x is not None else '—'
def csvout(f,labels,keys,lines):
 with (out/f).open('w',newline='',encoding='utf-8-sig') as g:
  w=csv.writer(g);w.writerow(labels.split('|'));assert len(keys.split())==len(labels.split('|'))
  for z in lines:w.writerow([round(z[k],8) if isinstance(z[k],float) else z[k] for k in keys.split()])
def checkcase(t,e,s='BTC'):
 a=ix(t)+1;b=ix(e)
 return min(r[3] for r in D[s][a:b]),max(r[2] for r in D[s][a:b])
assert len(rows)==85 and len(btc)==76 and count(btc,'width')[200]==66 and all(x['where'] in ('等回落','等反弹') for x in rows)
assert len(early)==43 and len(late)==33 and len(allrows)==89
assert checkcase('11-24 23:40','11-25 12:07')[0]==58913.9
assert checkcase('11-26 12:20','11-26 14:28')[1]==61119.8
assert checkcase('11-17 14:21','11-17 17:53')[0]==64153
assert marks['B28']['stop']=='11-15 17:02' and marks['C22']['tp']=='11-23 22:30'
assert stamp(at(ix('11-23 22:26'),'BTC',63500,ix('11-23 22:34')))=='11-23 22:33'
assert sum(x['n1']>=4 for x in rows)==68 and sum(x['nsl']<-5 for x in rows)==85 and min(series(rows,'n2'))>=4 and len(series(rows,'n2'))==81
assert sum(x['lo']<=x['before']-x['sign']*546.5<=x['hi'] for x in late[:-1])==8
for x in rows:
 if x['k']=='C37':x['where']='已编辑待核'
 if x['k']=='C34':x['note']+='。频道称进场止盈，触区但在其自述前未到中点'
 if x['k']=='C29':x['note']+='。行情已先进入区间，不推定未成交'
 if x['k']=='A20':x['note']+='。改价前一分钟行情已触区，不能断言未成交'
 if x['k']=='C17':x['note']+='。频道先后称保本、未给机会，归属待核'
 if x['k']=='B28':x['note']+='。录屏后文提及两单被扫，无法唯一对应'
 if x['k']=='B27':x['note']+='。周计划支撑62000，压力67000'
 if x['k']=='A05':x['note']+='。后文提出算两单，仍只列一次'
csvout('老师01_点位与行情核对.csv','编号|记录类型|视频分秒|2026北京时间|标的|方向|入场低|入场高|止损|近目标|远目标|入场中点|区间宽度|中点至止损|至近目标|至远目标|近目标毛盈亏比|远目标毛盈亏比|发帖前一分钟收盘|相对位置|已识别撤改截止|12h首次触区|12h首次触中点|触中点后近目标|触中点后止损|原始价位顺序|100倍取整名义U|近目标估算净额U|远目标估算净额U|止损估算净额U|备注|老师','k typ sec time symbol side lo hi sl near far mid width risk d1 d2 r1 r2 before where end first hit tp stop state amount n1 n2 nsl note teacher',allrows)
notes='\n\n'.join(Path(d,'notes.md').read_text(encoding='utf-8-sig') for d in ['first','second','third'])
notes=notes.replace('年份、时区、具体交易所、杠杆、真实成交与盈亏均不能单凭此段确认。','用户已确认年份、时区和交易所。老师实际使用的杠杆、成交与盈亏仍然不明。').replace('；','。')
(out/'老师01_管理消息索引.md').write_text(f'# {TEACHER}（老师01）　管理消息与自述索引\n\n2026 年，北京时间，用户确认 OKX 合约。视频的相对时间用于定位，同一条消息可能出现在相邻时间段。未见交易所成交回报。\n\n'+notes,encoding='utf8')
def table(head,rows):
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+a+'</th>' for a in head.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in x)+'</tr>' for x in rows)+'</tbody></table></div>'
def trow(x):
 return f"""<tr data-sym="{x['symbol']}" data-kind="{x['typ'][:2]}" data-side="{x['side']}"><td>{x['k']}<small>{x['sec']}</small></td><td>{x['time']}<small>{x['typ']}</small></td><td><b class="{'green' if x['sign']==1 else 'red'}">{x['symbol']} {x['side']}</b></td><td>{band(x)}<small>止损 {fmt(x['sl'])}</small></td><td>{fmt(x['near'])} / {fmt(x['far'])}<small>估算 {cash(x['n1'])} / {cash(x['n2'])} U</small></td><td>{x['state']}<small>中点 {x['hit'] or '—'}</small></td><td class="note">{esc(x['note'])}</td></tr>"""
def chart():
 z=D['BTC'][ix('11-23 22:22'):ix('11-23 22:36')];yb=lambda a:40+(64700-a)*.137
 s=['<svg viewBox="0 0 760 293" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="11月23日 BTC 一分钟行情与挂空区间">']
 for y,label,bg in [(64600,'挂空上沿 64,600','#9d442a'),(64400,'挂空下沿 64,400','#9d442a'),(63800,'近目标 63,800','#007567'),(63500,'远目标 63,500','#007567')]:
  s.append(f'<path d="M24 {yb(y)} H585" stroke="{bg}" stroke-dasharray="5 4"/><text x="594" y="{yb(y)+5}" fill="{bg}">{label}</text>')
 s.append(f'<rect x="165" width="420" y="{yb(64600)}" height="{yb(64400)-yb(64600)}" fill="#cc6036" opacity=".12"/>')
 for j,(t,o,h,l,c,v) in enumerate(z):
  x=42+j*40;fg='#16766e' if c>=o else '#b94726'
  s.append(f'<g><title>22:{22+j}　开 {o}　高 {h}　低 {l}　收 {c}</title><path d="M{x} {yb(h)} V{yb(l)}" stroke="{fg}" stroke-width="2"/><rect x="{x-10}" width="20" y="{min(yb(o),yb(c))}" height="{max(1,abs(yb(o)-yb(c)))}" fill="{fg}"/></g>')
  if j in [0,3,5,8,11,13]:s.append(f'<text x="{x}" y="279" text-anchor="middle" fill="#375565">22:{22+j}</text>')
 s.append('<path d="M162 31V254" stroke="#203e4b" stroke-dasharray="4 3"/><text x="162" y="22" text-anchor="middle">发布 22:25</text><text x="250" y="22" fill="#246557">22:26 首次进入挂单区</text></svg>')
 return ''.join(s)
page=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{TEACHER}（老师01） · 区间挂单与波段账户</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#e9f0f2;color:#163747;font:16px/1.78 "Microsoft YaHei",system-ui,sans-serif}}main{{max-width:1180px;margin:auto;background:white;padding:3.8% 5% 6%}}h1,h2,h3{{line-height:1.4}}h1{{font-size:clamp(26px,4vw,39px);margin:8px 0 14px}}h2{{border-top:1px solid #d8e7e5;margin:30px 0 10px;padding-top:22px;font-size:22px}}p{{margin:10px 0}}a,.green,.top{{color:#006c60}}.red{{color:#ab3d23}}.top{{font-weight:bold}}.warn{{background:#fff0e7;color:#792f19;border-left:4px solid #b75229;padding:15px;margin:18px 0}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}.cards section{{background:#eff7f6;padding:14px 16px;border-radius:8px}}.cards b{{display:block;color:#00685e;font-size:26px}}small{{display:block;color:#557079;font-size:13px}}.scroll{{overflow:auto;border-radius:8px;border:1px solid #d8e5e7;margin:15px 0}}table{{border-collapse:collapse;width:100%;white-space:nowrap;text-align:right;font:14px/1.55 "Microsoft YaHei",system-ui,sans-serif;font-variant-numeric:tabular-nums}}th,td{{padding:10px}}th{{color:white;background:#184555;position:sticky;top:0}}td:first-child,th:first-child{{text-align:left}}tbody tr:nth-child(even){{background:#f1f7f6}}tbody tr:hover{{background:#fff7e7}}.note{{min-width:200px;white-space:normal;text-align:left}}svg{{display:block;width:100%;min-width:650px;font-size:14px}}select,input{{padding:10px;border:1px solid #bad0d1;border-radius:5px;max-width:100%;background:white;color:#143946;font:inherit}}.tools{{display:flex;gap:7px;align-items:center;flex-wrap:wrap}}#list{{max-height:630px}}#list td{{text-align:left}}@media(max-width:700px){{main{{padding:20px 14px}}.cards{{grid-template-columns:1fr}}.cards b{{display:inline;margin-right:12px;font-size:22px}}.cards section{{padding:8px 12px}}body{{font-size:15px}}}}
</style></head><body><main><div class="top">{TEACHER}（老师01）　/　2026 年 10 月 28 日至 11 月 27 日　/　北京时间</div>
<h1>先定大区间，再等回落做多、反弹做空</h1>
<p>这份记录来自 1 分 44 秒的频道录屏。你确认时间为 2026 年北京时间、OKX 合约。按 USDT 线性永续合约的成交 K 线核对。下面将老师的文字、历史行情和研究推断分开。视频音轨为静音。12 月 22 日的推广消息与交易无关，已排除。</p>
<div class="cards"><section><b>85 条</b>初发交易计划，含撤单</section><section><b>76 / 9</b>BTC / ETH</section><section><b>49 / 36</b>做多 / 做空</section></div>
<div class="warn"><b>录屏中的 75% 是行情情景的主观判断。</b> 11 月 15 日周计划给了两种可能，老师把 75% 写在偏向第一种情景的句子中。视频没有提供能计算真实胜率的完整成交、撤单、分批退出和费用流水。</div>
<h2>01　老师明确说过什么</h2>
<p><b>01:02–01:06，先圈大范围，再做短线。</b> 11 月 15 日 14:42，老师给出 62,000–67,000 修复震荡的首选情景，以及跌破 62,000 后再看 60,000 和 57,000 的备选情景，若站稳 67,000 则重新考虑方向。14:55 提到细分小区间和 15 分钟操作，给出 63,300–63,500 多、64,800–65,000 空。两个近目标恰好都是 64,100。这比单独看一张空单更能说明他的区间思路。</p>
<p><b>01:19–01:23，破位后调整主次方向。</b> 11 月 20 日 23:32，老师表示 62,000 失守后以空为主、短多为辅，同时给出 59,500–59,700 多和 61,100–61,300 空。两份计划同一时间出现，不足以认定同时持有两个方向的仓位。</p>
<p><b>行情核对。</b> 从 11 月 15 日 14:43 向后看，BTC 在 11 月 20 日 04:29 的一分钟成交线触及 62,000，23:41 触及 60,000，次日 11:32 触及 57,000。后两档此前已经写出。老师明确强调转空时，62,000 已经失守一段时间。单次情景兑现无法量化预测准确率。</p>
<h2>02　哪些规则能从样本里重复观察</h2>
<p>按首次发出的每个币种、每个方向各计一条。同帖两方向算两份计划。录得 89 条点位记录，去掉 3 次改价和 1 次重复挂单后有 85 份初发计划。10 月 30 日提到把一笔算两单，统计只记一次。11 月 27 日最后一条带编辑标志，保留版式统计，排除发帖时点分析。11 月 22 日一条第二目标显示 6731500，视作异常空值。</p>
<ul><li>剩下 84 条中，按发帖前最后一根完整分钟线收盘，所有多单的区间都在价格下方，所有空单都在上方。把参考价再提前两分钟仍有 82 条符合。秒级实际发单价不明，个别计划离现价非常近。</li>
<li>76 份 BTC 计划里 66 份入场宽度正好为 200 点，59 份的区间中点到止损为 700 或 800 点。近目标毛收益与止损距离的比值中位数为 1.00，远目标为 1.29。七个发布时间同时给出同一 BTC 合约的一多一空。</li>
<li>把 11 月 17 日以前 43 份 BTC 计划的中点到当时价格的距离取中位数，得到 546.5 点。给定老师原方向，在后面 32 份未标编辑的 BTC 计划上用同样距离推算，只落入原区间 8 次。直接用此前 15 分钟最低价做多、最高价做空也只落入 2 次。入场区宽度却有 31 次仍是 200 点。区间宽度容易复现，具体选点仍不能充分解释。这是事后分段对照，未做独立盲测。</li></ul>
<h2>03　能被行情复核的四个案例</h2>
{table('记录与时间|发布条件|逐分钟核对|结论',[['B28 · 11/15 14:55','64,800–65,000 空','16:59 触中点，17:02 触 65,700','静态计划先碰止损'],['C03 · 11/17 14:21','63,900–64,100 多','17:53 撤单前最低 64,153','差 53 点，不计成交'],['C22 · 11/23 22:25','64,400–64,600 空','22:26 触中点，22:30 到 63,800，22:33 到 63,500','支持先后触及两目标'],['C30 · 11/24 23:40','58,700–58,900 多','次日 12:07 撤单前最低 58,913.9','差 13.9 点，未触区']])}
<div class="scroll">{chart()}</div>
<small>图中为 11 月 23 日 OKX BTC-USDT-SWAP 一分钟成交 K 线。橙色为挂空区，两条绿色虚线为目标。只说明价格有机会经过，不证明频道内任何人已按这些价格成交。</small>
<p>还有一种容易误判的情况。11 月 26 日 12:20 给出 61,100–61,300 空，14:28 前价格最高 61,119.8，碰到下沿却未到中点 61,200。不同人即使照着同一条消息挂单，也可能有人进场、有人没有进场。</p>
<h2>04　100 倍下，老师目标和你的 4 U 要求能否兼容</h2>
{table('初发计划|可读近目标|可读远目标|近目标估算净额中位数|远目标估算净额中位数|止损估算净额中位数',[[s,len(a),len(series(a,'n2')),cash(med(a,'n1')),cash(med(a,'n2')),cash(med(a,'nsl'))] for s,a in [('BTC',btc),('ETH',eth),('合计',rows)]])}
<p>以每笔初始保证金上限 5 U、杠杆 100 倍、名义上限 500 U 演算。从区间中点开始，以单边手续费 0.05%、不利滑点 0.06% 估计成交，再按合约张数步长向下取整。各目标分别假定整笔平仓。未扣未知的持仓资金费。按这些假设，85 个近目标有 68 个净额达到 4 U，81 个可辨认的远目标均达到。止损模拟损失中位数约 6.70 U，全部 85 条都超过 5 U。这里只检验点位距离，不含是否触及的条件，也不能说老师本人使用了 100 倍。</p>
<div class="warn"><b>对你项目的含义。</b> 有 17 个近目标达不到你的净 4 U 下限。应单独检验接近这些目标时提前保护利润或放弃入场的影响，不能直接改写老师的原始目标来宣称达标。全仓模式下损失可以超过该笔初始保证金。此处未模拟交易所强平。</div>
<h2>05　点位和行情核对表</h2>
<p>每条独立从发布下一分钟开始，观察至发帖后 12 小时，已识别的明确改价或撤单提前截止。A03 在下一分钟才补齐止损和目标，再延后一分钟。若进入挂单区，另看是否触及中点，再比较原近目标和原止损的先后。未模拟临时保本、提前离场或分批成交。重复挂单与已编辑条目不判定。12 小时为统一观察假设，不能据此推断老师规定的最长持仓时间。</p>
{table('窗口|未到中点|先触近目标|先触止损|触中点后未到两线|分钟内不明',[[str(h)+' 小时']+[Counter(verify(x,h)[0] for x in rows if x['k']!='C37')[k] for k in ('未触及','先到近目标','先到止损','仅触及入场','分钟内顺序未知')] for h in [6,12,24]])}
<p>在 12 小时口径下，84 份可按时点比对的计划有 53 份碰到入场区，51 份到达中点。14 份先到近目标，28 份先到止损，另有 8 份未到两线、1 份同一分钟内顺序不明。后续对目标和仓位的临时调整可能改变结果。不能用这张表推算真实胜率。</p>
<div class="tools"><select id="symbol" aria-label="币种"><option value="">全部币种</option><option>BTC</option><option>ETH</option></select><select id="direction" aria-label="方向"><option value="">全部方向</option><option>多</option><option>空</option></select><select id="kind" aria-label="记录类别"><option value="">全部记录</option><option>初发</option><option>改价</option><option>重申</option></select><input id="find" aria-label="搜索" placeholder="搜索日期、编号、撤单或价格"><b id="num"></b></div>
<div id="list" class="scroll"><table><thead><tr><th>编号 / 视频</th><th>发帖时间</th><th>合约</th><th>入场 / 止损</th><th>近远目标 / 估算净额</th><th>12 小时静态观察</th><th>原文备注与核对</th></tr></thead><tbody>{''.join(trow(x) for x in allrows)}</tbody></table></div>
<small>月日与时分按录屏判读，画质为 480 × 800，部分小字有误读可能。省略币名的消息按前后文和价格量级归类。视频终点 11 月 27 日之后跳到 12 月 22 日，不能推定期间没有发帖。没有足够材料确认订单流、持仓量、指标参数、真实开仓杠杆或成交回报。</small>
<h2>06　下一轮学习应怎样检验</h2>
<p>优先检验三个问题。第一，能否在发单前确定大范围、方向分界和失效条件。第二，只给当时可见的行情和方向，能否把预测价落进老师随后给出的区间。第三，同一条计划按下沿、中点、上沿分别模拟，撤单和保本按原消息时间执行，能否扣费后仍有正收益。成功复现点位与获得交易收益要分别衡量。这些假设没有写入云端。</p>
<p><a href="https://www.okx.com/historical-data">OKX 历史行情归档</a> · <a href="https://www.okx.com/help/how-to-calculate-the-contract-transaction-fee">手续费计算</a> · <a href="https://www.okx.com/help/iii-single-currency-margin-cross-margin-trading">全仓保证金规则</a> · <a href="https://www.okx.com/en-eu/help/how-to-set-up-profit-and-stop-loss-of-contract-transactions">止盈止损机制</a></p>
</main><script>const el=id=>document.getElementById(id);function show(){{let n=0;for(let r of document.querySelectorAll('#list tbody tr')){{r.hidden=!((!el('symbol').value||r.dataset.sym==el('symbol').value)&&(!el('direction').value||r.dataset.side==el('direction').value)&&(!el('kind').value||r.dataset.kind==el('kind').value)&&r.textContent.toLowerCase().replaceAll(',','').includes(el('find').value.toLowerCase().trim().replaceAll(',','')));if(!r.hidden)n++}}el('num').textContent=n+' 条'}}for(let i of document.querySelectorAll('select,input'))i.addEventListener('input',show);show()</script></body></html>"""
(out/'老师01_交易思路与点位复核.html').write_text(page,encoding='utf8')
print('Saved',len(allrows),'rows')
