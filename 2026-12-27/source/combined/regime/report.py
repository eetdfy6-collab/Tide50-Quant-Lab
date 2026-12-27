from stats import *
from html import escape
from html.parser import HTMLParser
from collections import Counter
mainTrades=t
def fmt(x):
 if x is None or x=='':return '—'
 if isinstance(x,(float,np.floating)):return f'{x:.2f}'
 return str(x)
def pct(x):return fmt(x)+'%'
def t(cols,rows):
 head=cols.split();out=['<div class="scroll"><table><thead><tr>'+''.join('<th>'+escape(c)+'</th>' for c in head)+'</tr></thead><tbody>']
 for row in rows:
  assert len(row)==len(head),(head,row)
  out.append('<tr>'+''.join('<td'+(' class="loss"' if fmt(x).startswith('-') else '')+'>'+escape(fmt(x))+'</td>' for x in row)+'</tr>')
 return ''.join(out)+'</tbody></table></div>'
def anchor(p):return '<a href="'+p+'">'+p.split('.')[0]+'</a>'
def links(*p):return '<p class="links">'+' '.join(anchor(s+'.csv') for s in p)+'</p>'
def fold(name,s):return '<details><summary>'+name+'</summary>'+s+'</details>'
yr=dict(zip(years,['2023¹','2024','2025','2026²']))
mk=group(load('行情背景'),lambda i:i['窗口'])
hold={(i['窗口'],i['分类'],int(i['时长'])):i for i in load('持有汇总')}
tests=group(load('反证账户'),lambda i:(i['n'],i['g']))
def eq(n,g='carry',k='eq'):
 if n[0]!='c':return one(n,g,k)
 z=tests[n[1:],g];assert len(z)==1
 return float(z[0][k])
def select(g,n='U',cond=lambda i:True):return [i for i in fetch(g,n) if cond(i)]
def shorts(q):return sum(i['d']=='-1' for i in q)
def path(g,k='快空',d=720,col='信号净均'):return float(hold[g,k,d][col])
def price(g,coin):return pct(float(next(i for i in mk[g] if i['币']==coin)['标记涨跌']))
def pnl(g,k,n='U'):return tot([i for i in fetch(g,n) if i['币种方向']==k or k=='多单' and i['d']=='1' or i['分类']==k])
def parts(tag,what='组合'):return [r for r in dec if r['比较']==tag and r['分法']==what]
def ordrows(g):
 u=fetch(g,'U');a=stats(u)
 return [yr[g],price(g,'BTC'),price(g,'ETH'),str(shorts(u))+'/'+str(len(u)),pct(a['净胜率']),eq('U',g),pct(eq('U',g,'dd')),eq('U',g,'low')]
def cost(g):
 a=stats(fetch(g,'U'))
 close(a['毛额']-a['手续费']-a['滑点']+a['资金费'],a['净额'])
 return [yr[g],a['毛额'],a['手续费'],a['滑点'],a['资金费'],a['净额'],a['折算净额'],eq('U',g,'reb')]
def contrast(n,short=False):
 q=keys[n]
 if short:return [names[n],*[q[g] for g in years],q['期末'],pct(q['最大回撤']),eq(n+'2')]
 return [names[n],q['期末'],q['交易'],q['盈利'],pct(q['净胜率']),q['月均开单'],f"{q['最低月单']}–{q['最高月单']}",pct(q['最大回撤']),eq(n+'2')]
def change(g):
 v=parts(g)
 return [g,tot(v,'构成变化'),tot(v,'组内变化'),tot(v,'贡献')]
def monthly_reset(n):
 a=[r for r in (sens if n.startswith('s') else main) if r['g']=='month' and r['n']==ref(n)[1]]
 assert len(a)==len({r['start'] for r in a})==45
 b=min(a,key=lambda r:float(r['eq']))
 return [names[n.rstrip('2')]+(' ×2' if n.endswith('2') else ''),sum(float(i['eq'])>100 for i in a),sum(float(i['eq'])<100 for i in a),sum(i['count']=='0' for i in a),b['start'][:7],float(b['eq']),max(int(i['count'])for i in a)]
def flow(g):
 a=select(g,cond=lambda i:i['type']=='fast')
 z=[i for i in a if i['方向关系']=='顺势' and i['波动']=='扩张']
 return [yr[g],f'{wins(a)}/{len(a)}',tot(a),pnl(g,'ETH快速空','P'),f'{wins(z)}/{len(z)}',avg(z),*[path(g,d=d) for d in [60,180,720]],path(g,col='匹配净均')]
def graph():
 s='<div class="graph"><div class="legend"><b>100 U 本金</b>　<span>■ 原策略 U</span>　<i>■ 72 小时组合 P</i>　<em>■ 96 小时组合</em></div>'
 for g in years:
  s+='<div class="year"><strong>'+yr[g]+'</strong><div class="lines">'
  for j,n in enumerate(['U','P','sL']):
   x=eq(n,g)
   s+=f'<div class="bar b{j}" style="width:{x/3.25:.4f}%"><label>{x:.2f}</label></div>'
  s+='</div></div>'
 return s+'</div>'
alarm=load('预警分析')
def alarm_row(g):
 x,y=[next(r for r in alarm if r['年']==g and r['筛选']=='全部' and r['状态']==s) for s in ['预警','放行']]
 return [yr.get(g,g),x['笔数'],x['盈利'],float(x['折算均值']),y['笔数'],y['亏损'],float(y['折算均值']),float(x['三小时均值']),float(y['三小时均值'])]
def newdata():
 sets=[(load('留出账户'),'U'),(load('留出账户'),'P'),(load('留出敏感性账户'),'L')]
 a=[[i for i in f if i['n']==n] for f,n in sets]
 ret=[]
 for row in zip(*a):
  assert len(set((i['start'],i['end']) for i in row))==1
  r=row[0]
  ret.append(['含异常' if r['g']=='y22' else '清洁段',r['start'][5:10]+' 至 '+r['end'][5:10],*[f"{i['win']}/{i['count']} · {float(i['eq']):.2f}" for i in row]])
 return ret
baseline=early+late
assert len(baseline)==363 and shorts(baseline)==328
assert all(float(i['net'])>=float(i['goal'])-1e-7 for i in mainTrades+filtered if i['why']=='主动止盈')
assert all(len(fetch('next',n))==0 for n in ['U','P','sL'])
assert all(i['bad']=='False' and i['off']=='False' for i in mainTrades+filtered)
assert all(a['最高月单']<40 and a['净胜率']<75 for a in keys.values())
assert sum(int(i['受影响']) for i in load('净额门槛复核') if i['方案']=='U' and i['窗口'] in years[:2])==12
assert all(float(i['最终净额'])>0 for i in load('净额门槛复核') if i['方案']=='U' and i['窗口'] in years[:2] and i['受影响']=='1')
assert all(sum(int(i['count']) for i in tests[n,'month'])>=0 and len(tests[n,'month'])==45 for n in ['K','S','K2','S2'])
for (n,g),a in tests.items():
 if g!='month':close(100+tot([i for i in load('反证交易') if i['n']==n and i['g']==g]),float(a[0]['eq']))
for n in ('P','sL','U'):
 for g in years:
  q=fetch(g,n);close(eq(n,g),100+tot(q))
assert len(load('预警明细'))==302 and len(load('窗口换单'))==1500
codes=['U','V','N','P','sL']
costs=['U','P','sL','U2','P2','sL2']
html="""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>同一套策略，为什么换年就亏？｜跨年行情研究</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f2f5f5;color:#172b38;font:16px/1.8 "Microsoft YaHei",system-ui,sans-serif;font-variant-numeric:tabular-nums}
main,header,nav,footer{max-width:1040px;margin:auto}header{background:#112e41;color:white;padding:42px 36px 26px;border-bottom:5px solid #27b4a1}
h1,h2,h3{line-height:1.42;margin:10px 0 18px}h1{font-size:clamp(26px,4vw,40px)}header p{color:#d9e6ea}header small{color:#92e0d2;letter-spacing:.08em}
nav,.links{display:flex;flex-wrap:wrap;gap:7px}nav{padding:14px 12px}a{color:#075a70;text-underline-offset:4px}nav a,.links a{padding:4px 10px;text-decoration:none;background:#e0efef;border-radius:5px;font-size:14px}
section{background:white;margin-bottom:14px;border-radius:8px;padding:26px 34px}h2{font-size:23px}p{margin:12px 0}.quiet,footer{font-size:14px;color:#506773}
.note{background:#fff5df;border-left:4px solid #dc9419;padding:12px 18px}.rule{background:#ecf7f4;padding:12px 16px;border-left:4px solid #078575}
.scroll{overflow:auto;margin:12px 0 16px}table{border-collapse:separate;border-spacing:0;width:100%;font-size:14px;line-height:1.55}
td,th{padding:9px;text-align:right;white-space:nowrap;border-bottom:1px solid #dfebed}
th{background:#20485e;color:white;font-weight:500}td:first-child,th:first-child{text-align:left;position:sticky;left:0;z-index:1}td{background:white}tr:nth-child(even) td{background:#f2f6f8}
.loss{color:#aa372a}details{padding:12px;border:1px solid #d7e4e7;border-radius:7px;margin:12px 0}
summary{cursor:pointer;color:#075a70;font-weight:600}.graph{padding:14px 8px 12px 0}.legend{font-size:14px;padding-bottom:12px}
.legend span{color:#50667f}.legend i{color:#077967}.legend em{color:#7246a9}i,em{font-style:normal}
.year{display:grid;grid-template-columns:58px 1fr;align-items:center;gap:8px}.lines{position:relative;margin-right:28px;padding:5px 0}
.lines:after{content:"";position:absolute;inset:0 auto 0 30.7692%;border-left:2px dashed #d69936}.bar{height:16px;margin:4px 0;position:relative;border-radius:2px}
.bar label{position:absolute;left:100%;margin-left:6px;font:13px/16px system-ui;color:#17374a}.b0{background:#50667f}.b1{background:#06816e}.b2{background:#8060ae}footer{padding:12px 18px 28px}
@media(max-width:600px){section,header{padding:18px 14px}td,th{padding:7px}body{font-size:15px}h2{font-size:20px}.legend{font-size:12px}.lines{margin-right:34px}.year{grid-template-columns:45px 1fr}}
@media print{body{background:white;font-size:10pt}header,section{padding:12px}nav,.links{display:none}tr,.year,h2{break-inside:avoid}table{font-size:8pt}th,td{padding:3px}*{print-color-adjust:exact}}
</style></head><body><header><small>潮汐研究　/　2026.12.27　/　北京时间　/　本地历史模拟</small>
<h1>同一套策略，为什么换年就亏？</h1>
<p>363 笔里有 328 笔做空。决定盈亏的是开空之后还有没有足够的下跌空间。2023 年 ETH 快速破位做空 12 笔全亏。2026 年前 11 个月 ETH 本身跌了 45.26%，这一类交易还是亏了 34.13 U。</p>
<p><b>结论　暂不切换。</b> 加入双币方向和振幅筛选能减少部分亏损，仍会放过假破位，结果依赖少数日期和观察窗口。没有达到 75% 净胜率与每月合计 40 笔的要求。</p></header>
<nav><a href="#year">四个年段</a><a href="#cause">拆解亏损</a><a href="#hold">破位延续性</a><a href="#rule">识别规则</a><a href="#test">反证</a><a href="#alarm">预警</a><a href="#extra">额外历史</a><a href="#method">证据与复算</a></nav><main>"""
html+=f"""<section id="year"><h2>01　先看 100 U 剩多少</h2>
<p>实测 · 每段单独从 100 USDT 起算，BTC 与 ETH 共用一个模拟账户。图中金色虚线是 100 U 本金。所有期末数都已扣模拟手续费和滑点，包含资金费，不含返现。表格可横向滑动。</p>
{graph()}
{t('基准U BTC涨跌 ETH涨跌 空单/全部 净胜率 期末U 最大回撤 最低权益',map(ordrows,years))}
<p class="quiet">¹ 2023 年 1 月 5 日至 12 月 30 日共 360 天。² 2026 年仅含 1 至 11 月。2024 和 2025 为完整年度。涨跌用本次 OKX 永续标记价首开至末收计算，属于事后背景。分年账户的收益不能连乘代替连续回放。</p>
{t('年段 BTC反弹空 ETH全部空 其中快速空 其中普通破位空 全部多单',[[yr[g],*[pnl(g,k) for k in ['BTC空','ETH空','ETH快速空','ETH普通空','多单']]] for g in years])}
<p>2025 年账户净赚 103.77 U，ETH 空单就贡献了 153.57 U，其余方向合起来亏损。下一段 ETH 空单净亏 28.37 U，靠 BTC 等反弹空和多单抵消。<b>按全年涨跌切换方向，会漏掉这种同向市场里不同信号的分歧。</b></p>
<p>静态 · U 是上一轮用于研究的版本。BTC 和 ETH 直接快速、普通向上突破都被代码拦住。回踩或回调多单还要求两币过去一小时同时上涨，且按模拟费用估算，前 24 小时高点留有净目标空间，或入场价已越过该高点。BTC 空单等 0.8% 反弹，信号满 60 分钟失效。ETH 可以直接做空。四个年段合计只有 35 笔多单。方向偏差有明确的代码来源。</p>
{links('行情背景','分组归因','逐笔')}</section>"""
html+=f"""<section id="cause"><h2>02　两个亏损年份，病因不同</h2>
{t('年段 毛损益 手续费 滑点 资金费 净损益 等额合计 返65%后期末',map(cost,years))}
<p><b>2023 年先输在信号。</b> 57 笔中 33 笔止损。未扣交易成本已经亏 42.18 U。仅 ETH 快速破位空就亏了 40.04 U，其中 11 次止损、1 次超时。把这笔净亏与全账户毛亏直接相减没有意义。</p>
<p><b>2024 年毛利不够付成本。</b> 毛赚 35.01 U，手续费与滑点消耗 68.54 U，资金费净收 1.88 U，最终净亏 31.65 U。即使把手续费的 65% 在期末全额返还，仍只剩 88.60 U。此处为假设，未验证费率资格、到账时间和额度。</p>
<p>2024 年若把每笔已成交交易按相同 5 U 保证金折算，原先净亏 31.65 U 变成合计亏 1.70 U。可见盈亏次序和仓位大小很重要。这个折算保留原来的成交与离场，不能当作固定手数重跑的结果。原策略以每笔开仓前权益的 5% 计算保证金，盈利和亏损都会影响下一笔的大小。</p>
<p>止盈下限另查。前两段分别有 5 笔、7 笔碰到原止盈价格，按当时成交口径已达到实际保证金的 80%，仍不足固定 4 U。12 笔最终都盈利。未模拟提前退出后的再入场，无法据此认定固定下限最优。</p>
<h3>把年度差距拆成两部分</h3>
<p>以 2023、2024 为早段，2025 和 2026 前 11 个月为晚段。逐笔净额乘以 5 再除实际保证金，平均值从 {avg(early):.3f} 变到 +{avg(late):.3f} U。把方向分成顺势、逆势、分化，再把振幅分成不缩和收缩，得到六组。</p>
{t('六类环境 早笔数 晚笔数 早均U 晚均U 占比变化贡献 组内变化贡献',[[i['组'].replace('扩张','不缩'),i['早笔数'],i['晚笔数'],i['早均'],i['晚均'],i['构成变化'],i['组内变化']] for i in parts('早晚')])}
{t('比较 占比变化U 组内变化U 每笔总变化U',[change(tag)for tag in ['早晚','23到25','24到25','25到26']])}
<p class="rule">早晚均差约 1.70 U。仅约 0.03 U 来自这六类交易的占比变化，约 1.67 U 来自各组内部平均盈亏变化。最常见的顺势且振幅不缩组，前期 81 笔接近保本，后期 103 笔均赚 1.75 U。这个分类仍然太粗。</p>
<p>这个分解只描述 U 已成交的交易。组内差异还包含币种、信号类型、退出、成本、偶然波动等因素。它没有证明市场环境只能解释 0.03 U，也没有证明未来能预测其余部分。</p>
{fold('展开分解公式与另一种分组', '<p>令单组早晚交易占比为 p、q，折算均值为 a、b。占比贡献 = (q−p) × (a+b)/2，组内贡献 = (b−a) × (p+q)/2，两者相加等于 qb−pa。缺组用另一段均值作参照。以下换成信号分类，不能和六组贡献再相加。</p>'+t('信号类型 早笔数 晚笔数 早均 晚均 总贡献',[[i['组'],i['早笔数'],i['晚笔数'],i['早均'],i['晚均'],i['贡献']]for i in parts('早晚','分类')]))}
{links('跨年变化拆分','净额门槛复核','账户')}</section>"""
example=[]
for when in ['2025-02-03 02:45','2026-03-27 02:00']:
 m=[r for r in baseline if r['signal']==when and r['分类']=='ETH快速空']
 assert len(m)==1
 r=m[0];assert all(r[i]=='-1'for i in ['d24','d72','d96']) and r['P准入']=='1'
 a=[i for i in load('持有诊断') if i['信号']==when and i['币']=='ETH' and i['类型']=='fast']
 assert [i['时长'] for i in a]==['60','180','720']
 example.append([when,format(float(r['current'])/float(r['median']),'.3f'),float(r['entryPrice']),float(r['exitPrice']),r['why'],float(r['net']),float(r['fixed']),*[float(i['信号净'])for i in a]])
html+=f"""<section id="hold"><h2>03　跌破之后，能不能接着跌？</h2>
<p>取 U 每一笔 ETH 快速破位空，以原成交分钟的交易开盘价为起点，名义价值固定 500 U。暂时拿掉止损、止盈和提前退出，测 1、3、12 小时后的净额。下表的原单与 P 是完整模拟，顺势不缩列只在 U 原单中筛选并等额折算，右边四列是固定持有诊断。</p>
{t('快空 U赢/笔 U净额 P净额 顺势不缩赢/笔 该组折算均值 1h均 3h均 12h均 12h背景均',map(flow,years))}
<p>2023 和 2026 前 11 个月的快空，即使拿满 12 小时，平均仍亏 6.56、2.76 U。2025 年同样测法却能赚 4.80 U。2024 年固定持有 12 小时均赚 1.17 U，实际滚动交易这类合计亏 15.28 U，应继续拆分退出时机与仓位，不能简单延长持有。</p>
<p class="note">2026 年前 11 个月，原策略中两币 72 小时同跌且 ETH 振幅不缩的 9 笔快速空，等额折算仍平均亏 2.74 U。P 的该年账户整体赚钱，但所有快速空合计亏 64.43 U。不能因为总余额上升，就认为假破位已经识别成功。</p>
{t('固定12小时 ETH快空 相对背景 ETH普通空 相对背景 BTC等反弹空 相对背景',[[yr[g],*[path(g,k,720,col) for k in ['快空','普通空','BTC等反弹空']for col in ['信号净均','相对同环境']]]for g in years])}
<p class="quiet">对照取同一年段、同一币种方向、相同两币 72 小时涨跌组合及相同振幅状态的每 15 分钟格点，沿用该信号到开仓的延迟，逐笔与格点均值比较。含费滑与资金费，允许连续数量，时段可重叠，无保证金约束。匹配用了整段历史，只作事后参照。不能相加为账户收益，也不能直接用于开仓。</p>
<h3>两笔看起来相似、结局相反的空单</h3>
<p>事后选取两笔用于说明。两次 BTC 与 ETH 在过去 24、72、96 小时都下跌，ETH 最近 24 小时振幅都约为前三段中位数的 1.42 倍，方向与振幅筛选都会允许。下表前半是原模拟成交，后三列按 500 U 固定名义诊断。</p>
{t('信号时间 振幅比 入场价 退出价 退出 原净额 等额净额 1h 3h 12h',example)}
<p>第一笔一小时后仍浮亏，后来止盈。第二笔一小时后有微利，后来止损。只看入场后第一小时的盈亏也可能反过来操作。两个例子无法单独证明哪种规则更好。</p>
{links('持有汇总','持有诊断')}</section>"""
html+=f"""<section id="rule"><h2>04　只用开仓前看得到的信息</h2>
<p><b>第一步，判断方向。</b> 以原信号时刻之前最近已收完的整点小时为 h。分别计算 BTC、ETH 的标记收盘价 C(h) 与 C(h−72小时) 之差。两币均正只挡空，两币均负只挡多，其余方向分化或持平，不挡。V 只做这一步。</p>
<p><b>第二步，判断波动空间。</b> 将本币截至 h 的 96 小时分为四个连续、不重叠的 24 小时窗口。每段 A =（最高标记价 − 最低标记价）÷ 该段开盘价。最近一段 A ≥ 前三段 A 的中位数，称为振幅不缩。N 只做这一步。</p>
<p><b>组合 P</b> 要求两步同时通过。等待反弹或回踩期间不更新已经冻结的环境标签。96 小时组合只把第一步的方向窗口从 72 改成 96。该组在看过部分结果后增加，存在选择偏差。</p>
{t('方案 2023¹ 2024 2025 2026² 连续期末 最大回撤 双倍期末',[contrast(n,True)for n in codes])}
<p>逐年独立，连续段从 2025 年 1 月 1 日到 2026 年 11 月 30 日共 699 天，每个版本均从 100 U 开始。双倍成本重跑整个账户，交易笔数可能改变。</p>
<p><b>原先首要假设失败。</b> 单独拦截逆向的 V 在早段都没有保本。2026 年前 11 个月跳过 18 笔，9 盈 9 亏，被跳过的净贡献却高达 58.13 U，期末从 U 的 122.34 降至 85.45 U。方向本身不足以选单。</p>
<p>单用振幅的 N 已把连续期末提高到 340.27 U。再加方向的 P 为 343.12 U，最大回撤从 N 的 59.37% 降为 52.77%。对照 U，P 跳过 87 笔，其中避开 49 笔亏损、错过 38 笔盈利，净改善 87.07 U。另新增 5 笔合计亏 24.64 U，113 笔匹配交易净额增加 30.94 U。</p>
{t('699天 期末 交易 盈利 净胜率 月均 月范围 最大回撤 双倍期末',[contrast(n) for n in codes])}
<p class="note">P 留下的 118 笔中仍有 113 笔空单。96 小时组合的 115 笔中空单 111 笔。两者每月最多 12 笔，最低 0 笔。双币与方向合计仍远低于 40 笔，净胜率也都未达到 75%。</p>
{fold('展开全部初始对照与后续敏感性试验',t('方案 2023¹ 2024 2025 2026² 连续期末 最大回撤 双倍期末',[contrast(n,True)for n in list(old)+['s'+a for a in more]])+'<p>前 12 项为事先列出的对照，后 6 项为追加检查。B 是上一轮未加 ETH 快空早退的对照，U 是本轮直接基准。X、Z 仅用于方向诊断。Q 以单币过去 24 小时净变动绝对值除以逐小时变动绝对值之和，要求比值至少 0.30 且单币与拟交易同向。T 排除分化与逆向。</p>')}
{links('跨年总览','准入核验','换单影响','连续月末','敏感性连续月末')}</section>"""
html+=f"""<section id="test"><h2>05　尝试推翻看起来最好的结果</h2>
<h3>观察时刻与窗口</h3>
{t('组合 2023¹ 2024 2025 2026² 连续期末 回撤 双倍期末',[[names[n],*[eq(n,g)for g in years],eq(n),pct(eq(n,k='dd')),eq(n+'2')]for n in ['P','sK','sS','sL','cK','cS']])}
<p>仅把可用环境数据提前一个整点冻结，信号与撮合时间不主动调整。96 小时组合在连续段期末从 528.81 降到 215.19 U，双倍成本从 173.66 降到 78.93 U。提前冻结同时改变方向与振幅输入，不能把差额全部归给方向。</p>
{t('96小时提前判断 笔数 原盈利 新盈利 滚动净变化 等额净变化',[[i['分类'],i['交易'],i['原盈利'],i['新盈利'],float(i['净变化']),float(i['等额变化'])]for i in load('窗口影响') if i['对照']=='K' and i['段']=='carry'])}
<p>30 个原信号消失，10 个新增。85 个保留信号的净额合计减少 90.76 U，按相同 5 U 保证金折算却增加 1.04 U。时点改变会通过仓位放大差异。信号按币、方向、类型、原始形态时间和确认时间配对。</p>
<h3>日期集中与成本压力</h3>
{t('连续段 剔除信号日 原期末 重跑后期末 重跑后回撤',[[{'U':'U','P':'P','L':'96小时组合'}[i['版本'][0]]+(' ×2' if i['版本'].endswith('2') else ''),i['去掉信号日'],float(i['原期末']),float(i['新期末']),pct(float(i['新回撤']))]for i in load('最佳日缺席')])}
<p>每个版本按常规成本找出贡献最大信号日，屏蔽该日信号，分别从头重跑。P 在双倍成本下由盈转亏。96 小时组合虽仍有利润，却没通过上一项时点敏感性检查。</p>
{t('同一日历区间 2023 2024 2025 2026',[[names[n],*[eq(n,g) for g in align]] for n in codes])}
<p>同一日历区间均取 1 月 5 日至 11 月 30 日。2024 年 P 全年只有 5.54 U 利润，单看 12 月开单贡献就有 36.02 U。96 小时组合全年赚 8.11 U，12 月贡献 36.93 U。上表同时排除了 1 月前 4 天，不能视作仅去掉 12 月的结果。</p>
{t('45个月各重置100U 盈利月 亏损月 空月 最差月 最差期末 最多开单',map(monthly_reset,costs))}
<p>逐月重置包括 2023 年 2 到 11 月、2024 和 2025 全年、2026 年前 11 个月。各月重启时清空持仓和信号队列。与连续段 23 个月的按月权益变化分开。各类测试共享历史，不能加总为更多样本。</p>
<h3>随机减少交易能否取得同样效果？</h3>
<p>在原 363 笔上按 P 的信号条件标记，207 笔通过，等额折算平均 +0.86 U，156 笔未通过，平均 −0.83 U。按年份、币种、方向分层，每层随机不放回保留相同笔数，10,000 次中有 3.49% 达到或超过通过组的等额净额。这个数没有校正多次试验和时间相关性。</p>
<p>换成整开仓日和整开仓月各重采样 10,000 次，通过减未通过的每笔平均差为 +1.69 U。95% 经验区间分别为 [−0.12, +3.52] 和 [−0.04, +3.37]，都包含零。存在改善迹象，证据不足以认定有稳定优势。原单静态筛选与改变仓位后完整回放的笔数不同。</p>
{links('反证账户','窗口影响','窗口换单','最佳日缺席','盈利集中','随机少开对照')}</section>"""
html+=f"""<section id="alarm"><h2>06　过去几次假破位能否提醒下一次？</h2>
<p>后续探索 · 在 302 笔 BTC 等反弹空、ETH 普通破位空和快速空中分开统计。每个年段从零开始，只看本次信号之前已经走完 3 小时的同类观察。最近 5 个样本固定 500 U 名义净额均值 ≤ 0 就标记预警。未满 5 个只记录，合计 61 笔预热。后续继续观察所有原机会。此处未改变交易，也没有用本次交易的未来结果判断本次状态。</p>
{t('年段 预警数 其中盈利 预警均U 放行数 其中亏损 放行均U 预警3h均 放行3h均',[alarm_row(g) for g in years+['合计']])}
<p>预警均和放行均取原单按 5 U 等额折算的净损益，最后两列为本次固定持有 3 小时的净损益。2024 年预警组平均亏 0.70 U，放行组赚 2.68 U。2025 年预警组却赚 1.45 U，比放行组 0.36 U 还好。合计预警组中的 54 笔原本盈利，放行组中仍有 50 笔亏损。<b>该想法没通过逐年标准，不做自动停单。</b></p>
<p>下一轮最值得检验的是 ETH 快速破位后，价格在前低下方停留的时间，以及重新站回前低时的交易量。先冻结一个只用已完成分钟的数据规则，再用未参与本轮调试的行情检验。要和 U 的第 5、6 分钟检查直接对照，列出免掉多少亏损、丢掉多少盈利。尚无证据证明新增条件有效。</p>
{links('预警分析','预警明细')}</section>"""
html+=f"""<section id="extra"><h2>07　额外历史也没能证明稳定</h2>
<p>另取 2022 年 8 月 8 日至 10 月 7 日零点前共 60 天的公开行情。这段时间早于其他研究数据。它只给当时已冻结的规则做跨时间检验。后续反证和预警设计已经知道这段结果，不能再拿它作独立验证。</p>
{t('2022 结束日不含 U胜/笔·期末 P胜/笔·期末 96小时胜/笔·期末',newdata())}
<p>每币含预热共 86,880 根分钟标记线和对应交易线。两币各有 39 个零成交分钟，ETH 同一五分钟区间另有量价聚合不符。模拟开平仓未落在零成交分钟，但异常仍可能影响信号。首行仅作诊断。剔除异常日及前 100 小时内含异常的日期后，剩 5 段共 30 天，逐段重置 100 U。P 只成交 5 笔，不能拼接成一条连续收益曲线。0/0 表示无成交。</p>
{t('2026年12月1至25日 笔数 盈利 期末 最大回撤 双倍期末',[[names[n],len(fetch('recent',n)),wins(fetch('recent',n)),eq(n,'recent'),pct(eq(n,'recent','dd')),eq(n+'2','recent')]for n in codes])}
<p>近期这 25 天 U 表现好于两种组合。另有 12 月 26 日 20 时至 27 日 18 时的 22 小时独立冷启动，三者都无交易。没有把这段与前一段拼接。没有新的足量前瞻验证，也没有把回测充当云端收益。</p>
{links('留出账户','留出逐笔','留出敏感性账户','留出敏感性逐笔')}</section>"""
html+=f"""<section id="method"><h2>08　复算与证据边界</h2>
<p><b>报价和执行。</b> OKX BTC-USDT-SWAP、ETH-USDT-SWAP。1 分钟标记价用于合成 15 分钟信号与小时背景，成交 K 线提供交易量和模拟成交价格。信号必须收完，最早在信号后 1 分钟执行。一般成交取成交分钟开盘价加不利滑点，区间结束按最后收盘结算。时间均为北京时间，起点包含、终点排除。</p>
<p><b>仓位与成本。</b> 100 U 全仓模拟，100 倍，每单预算为开仓前权益的 5%，最多两仓，同币不重复。数量按步长向下取整。初始名义约 500 U，费率假设单边 0.05%，滑点单边 0.06%。若价格不变，一进一出约耗 1.10 U。双倍把两项均翻倍，资金费仍用历史值。净损益 = 原始价差毛额 − 滑点 − 手续费 + 带符号资金费。净胜率按已平仓净额大于零的笔数除以全部已平笔数。回撤为逐分钟标记权益相对运行峰值的最大跌幅。返现只做期末静态加回。</p>
<p><b>信号和止盈。</b> 15 分钟收盘结合 24 小时区间位置、20 周期指数均线、量比、14 周期平均真实波幅。普通破位有二次确认，快速破位要求量比至少 3、越过此前 20 根的边界至少 0.25 个平均真实波幅、末端影线不超过当根振幅的 25%，并有另一币的趋势确认。U 的 ETH 直接快速空若第 5 分钟收盘及第 6 分钟执行时标记价均收回破位前低，仍持有时按规则退出。</p>
<p>初始止损距离为两倍平均真实波幅除以参考价并限制在 0.8% 至 2% 之间，价格止盈距离为止损距离两倍。主动止盈另要求预计净额 ≥ max(4 U，实际保证金 × 80%)。保留移动保护、信号失效和 12 小时到期等退出。主动止盈门槛不等于每笔都能赚到该金额。以初始约 500 U 仓位算，反向 1% 的毛损约 5 U，实际损失可能超过单笔保证金。</p>
<p><b>数据核查。</b> 接口定义见 <a href="https://www.okx.com/docs-v5/en/">OKX 官方 API 文档</a>。行情与资金费原始快照、档案索引和代码随包提供。现有回测使用本地历史和新下载的 2022 年公开数据。资金费依所存费率及结算前一分钟收盘标记价算，秒级偏差归入结算分钟。未取得连续盘口、完整订单流、历史全档保证金和个人费率。维持保证金按照名义价值乘以 0.4% 加模拟费率估算。滑点、真实爆仓、成交前排队和实际返现无法验证。无交易所账户连接。</p>
<p>用 Python 独立从历史价格复核环境、仓位、资金费、成交与权益，并在共同窗口与上一轮 B/U 核对 112 项账户结果和 2,288 条交易。敏感性与反证分别比对重叠结果。不同版本和重叠窗口的重复计算不增加独立样本量。详见 {anchor('复算说明.md')}、{anchor('研究设计.md')}、{anchor('归因约定.md')}、{anchor('稳健性约定.md')}、{anchor('反证约定.md')}、{anchor('预警诊断约定.md')}。</p>
{links('敏感性账户','敏感性逐笔','敏感性准入核验','留出准入核验','留出敏感性准入核验','反证交易')}</section>
</main><footer>潮汐研究 · 本地历史模拟 · 2026 年 12 月 27 日　不修改模拟账本、云端配置或真实账户。详细表格和说明文件与本页放在同一目录即可离线查看。</footer></body></html>"""
class Parse(HTMLParser):
 def __init__(self):
  super().__init__();self.acc=[];self.ids=set();self.links=[];self.tables=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:assert a['id'] not in self.ids;self.ids.add(a['id'])
  if 'href' in a:self.links.append(a['href'])
  if tag=='table':self.tables+=1
  if tag not in ('meta','br','hr'):self.acc.append(tag)
 def handle_endtag(self,tag):assert self.acc.pop()==tag,tag
p=Parse();p.feed(html);p.close();assert not p.acc and p.tables>=13
for a in p.links:
 if a.startswith('#'):assert a[1:] in p.ids
 elif not a.startswith('https://'):assert (root/a).is_file(),a
emit('跨年行情研究.html',html.encode())
print('PASS report',len(baseline),shorts(baseline),p.tables,len(p.links),len(html.encode()))
