from pathlib import Path
import sys,os,csv,statistics as st,html
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError()
def read(n):
 with open(n+'.csv',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
r={(i['group'],i['n']):i for i in read('账户对照')}
def val(n,k,g='month'):return float(r[g,n][k])
def table(head,rows):
 return '<div><table><thead><tr>'+''.join('<th>'+html.escape(c)+'</th>' for c in head.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(c))+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def x(a):return f'{float(a):.2f}'
names=dict(zip('HNDGLEVWBJUXY',['原过滤策略','停 BTC 多','停直接突破多','直接多量比至少 3','收盘后抬止损','5 分钟越界','5 分钟越界且量速 3','等 15 分钟再确认','靠近关口试单','先触及再回落','六分钟未触及','多单最多持 1 小时','普通突破最多持 1 小时']))
def results(codes):
 return table('方案 月均余额 净胜率 总笔数 单月最多 盈利月 最差月末 最大回撤 双倍成本 反事实返65% 持仓时间占比',[[n+' '+names[n],x(val(n,'mean')),x(val(n,'winPct'))+'%',int(val(n,'trades')),int(val(n,'maxCount')),int(val(n,'profits')),x(val(n,'worst')),x(val(n,'dd'))+'%',x(val(n+'2','mean')),x(val(n,'reb65')),x(val(n,'exposure'))+'%'] for n in codes])
data=read('基准BTC多单');q=[i for i in data if i['g']=='month']
p=[i for i in read('全部提前信号核对') if i['g']=='month' and i['Bfill']=='True']
assert len(q)==117 and len(p)==7
def tally(z,k):return sum(float(i[k]) for i in z)
assert round(tally(q,'net'),2)==-161.69 and round(tally(p,'Bnet'),2)==18.41
assert round(tally([i for i in p if i['touchThroughEntry']=='False'],'Bnet'),2)==-14.86
assert len(r)==208 and max(val(n,'maxCount')for n in names)<40 and max(val(n,'hit75')for n in names)==0
assert all(round(val(n,'mean'),2)==v for n,v in [('H',94.29),('N',100.99),('B',100.73)])
data=read('全部交易')
assert all(float(i['net'])>=max(.8*float(i['margin']),4)-1e-6 for i in data if i['why']=='主动止盈')
for n in names:
 u=[i for i in data if i['n']==n and i['g']=='month']
 assert abs(100+tally(u,'net')/23-val(n,'mean'))<1e-6
for f,z in [('117笔BTC多单',q),('7笔提前开仓',p)]:
 import io
 b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(z[0]));w.writeheader();w.writerows(z)
 path=Path(f+'.csv');by=b.getvalue().encode('utf-8-sig')
 if '--check' not in sys.argv:path.write_bytes(by)
 assert path.read_bytes()==by
h=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BTC 多单与突破前识别</title>
<style>body{{background:#f1f4f4;color:#142f39;font:16px/1.75 system-ui,"Microsoft YaHei",sans-serif;margin:0}}main{{max-width:1040px;margin:auto;padding:4vw;background:white}}header{{background:#103042;color:white;padding:24px;border-radius:14px}}small{{color:#b3dedb}}h1{{font-size:clamp(23px,4vw,34px);line-height:1.35}}h2{{font-size:21px;color:#12665e;margin-top:36px}}b{{color:#a23b2c}}div{{overflow:auto}}table{{width:100%;border-collapse:collapse;white-space:nowrap;font-size:14px;font-variant-numeric:tabular-nums}}td,th{{text-align:right;border-bottom:1px solid #d9e5e8;padding:9px}}th{{background:#edf4f4}}td:first-child,th:first-child{{text-align:left}}code{{word-break:break-all}}aside{{border-left:4px solid #bb583f;padding:12px;background:#fff6ed}}a{{color:#09665f}}li{{margin:8px 0}}</style>
<main><header><small>历史模拟研究 · 2026 年 12 月 27 日 · 北京时间 · 金额单位 USDT</small>
<h1>BTC 多单为什么亏，关口前能看到什么？</h1>普通突破的毛收益已经为负，快速突破的毛收益被交易成本吃掉。成交前完全没碰到关口的 4 笔亏了 14.86 U。值得跟踪的信号是触及后回落，但只有 3 笔，尚不能支持切换。</header>
<h2>01　把 117 笔拆开</h2>
<p>2025 年 1 月至 2026 年 11 月，H 每月 100 U 重开。BTC 多单 42 胜、75 负，净胜率 35.90%。58 笔止损合计 −302.78 U，19 笔主动止盈 +146.81 U，23 笔移动保护 +8.23 U，17 笔超时 −13.94 U。成本是按回测设定计算，未观测真实滑点。</p>
{table('分组 笔数 净胜 止损 价差毛收益 手续费 滑点 资金收付 净收益',[[i['kind'],i['count'],i['wins'],i['stops']]+[x(i[k])for k in ('gross','fee','slip','fund','net')] for i in read('BTC多单归因') if i['group']=='month' and i['kind'] in ['普通突破','快速突破','回踩等','全部']])}
<p>普通突破要求上一根越过通道，这一根继续收高。63 笔里 37 笔止损。量比 1.5 至不足 3 的 13 笔亏 41.22 U，达到 3 的 50 笔仍亏 75.56 U。快速突破有 35.07 U 毛利，但交易费与滑点合计 48.97 U。全部 117 笔就算返 65% 手续费，静态仍亏 124.27 U。2025 年毛亏 44.07 U，2026 年前 11 个月毛赚 10.55 U，两段净额均为负。</p>
<h2>02　入场后有多少空间？</h2>
<p>用各笔的原始成交开盘价统一折算 500 U 名义敞口，持有固定分钟，忽略原有提前退出。只观察价格路径，不能当作账户成绩。</p>
{table('持有分钟 毛收益 扣费后 盈利笔数',[[k,x(tally(q,'gross'+k)),x(tally(q,'net'+k)),sum(float(i['net'+k])>0 for i in q)] for k in ['15','30','60']])}
<p>首小时成交价最大涨幅的中位数为 0.39%。按实际数量和主动止盈净额下限倒推，不计资金费，所需涨幅中位数约 1.05%，只有 16 笔的首小时最高成交价摸到各自门槛。策略还要求标记价到达约 2R 的止盈价，首小时最高标记价触及该价的只有 4 笔。分钟内触价不代表按规则成交。</p>
<p>108 笔直接多中，信号后 60 分钟内有过一分钟收盘回到通道内的 39 笔，按原退出亏 71.78 U。其余 69 笔也亏 59.25 U。该分组是事后标签。58 笔止损里 46 笔发生在持有一小时之后，后面用完整账户测试缩短持有时间。</p>
<h2>03　先把成交前 6 分钟看完整</h2>
<p>每个 15 分钟时段只观察头 5 分钟，收盘后再等 1 分钟执行。23 个月扫描出 130 个候选，110 个已收在关口上方，20 个靠近关口且尚未收上去。后 20 个有 13 个在执行时价格未通过，7 个成交。以下 7 笔均来自 B 账户。</p>
{table('首5分钟结束 首5分钟碰过 成交前6分钟碰过 净收益',[[i['time'],'是' if i['touch']=='True' else '否','是' if i['touchThroughEntry']=='True' else '否',x(i['Bnet'])]for i in p])}
<aside>7 笔赚 18.41 U，最大一笔 +15.88 U。6 月 24 日这单在第 6 分钟才触及，若只看到第 5 分钟，就会把它错算成提前预判成功。完整 6 分钟内触及后回落的 3 笔合计 +33.27 U，未触及的 4 笔 −14.86 U。这里的触及均指分钟最高标记价达到关口，不知道限价排队或真实买卖盘情况。</aside>
<p>对已收过关口的 110 个候选，75 笔在 E 账户成交，25 胜，净亏 98.64 U。要求 3 倍量速后 V 成交 54 笔，21 胜，净亏 51.15 U。等 15 分钟收盘后 W 成交 60 笔，21 胜，净亏 83.65 U。57 个早晚价格复核都通过的信号，各自固定持有一小时，早进亏 1.46 U，晚进亏 34.01 U。这组筛选利用了后续确认结果，只能用来拆解等待成本。</p>
<h2>04　多空合并账户，从头重放</h2>
<p>原 H、四个单项对照和四种替代入场。仅动 BTC 做多。D 用来测去掉直接多的效果，B、E、V、W 都以 D 为底再加入新信号，保留回踩分支。账户允许信号互相占用仓位。净胜率按扣费后正收益笔数计算，回撤含分钟浮动权益。双倍成本和返佣栏是独立情景的月均余额。</p>
{results('HNDGLEVWB')}
<p>B 比 D 每月平均多 1.15 U，按月配对重采样 5,000 次的 95% 百分位区间约 −0.61 至 +3.32 U，不能排除偶然。N 有 9 个盈利月，月末中位数 96.85 U，删除最好月后均值 98.25 U。所有方案单月不到 40 单，单月净胜率均未到 75%。</p>
<h2>05　换一个时间段，结论会翻转</h2>
{table('方案 新增60天 2023年末 2024年 2025年 2026前22期',[[n+' '+names[n]]+[x(val(n,'mean',g)) for g in ['holdOct','hold23','2024','dev','check']]for n in names])}
<p>表内每期 15 天，余额从 100 U 重开。原先 2023 年末 4 期、2024 年 24 期、2025 年 24 期和 2026 年 22 期均已看过。新增 2023 年 9 月 2 日至 11 月 1 日零点前 4 期只对最初九组保留检验意义。新增 10 笔 BTC 多单赚 21.25 U，其中 10 月 24 日 04:30 信号量比 2.15，单笔赚 31.75 U，其他九笔合计亏 10.50 U。这笔若把量比收紧到 3 就会错过。B 新增只成交 1 笔，亏 6.01 U。</p>
<h2>06　事后追加四项反证</h2>
{results('JUXY')}
<p>J 和 U 将 B 按执行前 6 分钟是否触及分成两个完整账户。X、Y 在 H 的原始退出逻辑之外，只加一小时持有上限。四项都已看过数据，不能再称为样本外验证。J 在 23 个月内仅有 3 笔新入场，2024 年只有 1 笔且亏 4.62 U，新增 60 天没有成交。样本不足以判断能否重复。两种缩短持有的方案也未恢复稳定盈利。</p>
<h2>07　复算口径与局限</h2>
<ul><li>BTC、ETH 的 OKX USDT 永续合约历史模拟。每次以当时权益 5% 为保证金预算，100 倍全仓，按最小数量取整，同币单向，最多两仓。每侧手续费 0.05%，每侧滑点 0.06%，双倍组两项都翻倍。资金费用历史结算率和上一分钟标记收盘计算。返还 65% 只在期末加回，不改变期间可用资金，未核实返还资格。</li>
<li>H 过滤前方不到 2R 的 24 小时高低点。普通突破要求上一根收过 20 根通道，本根继续推进，做多最低量比 1.5。快速突破要求量比至少 3。止损距离 R 为 2 倍 15 分钟 ATR14 除以参考价，限制在 0.8% 至 2%。主动止盈同时要求标记价达到约 2R 且净额至少为 4 U 和保证金 80% 中的较大者。移动保护、止损、到期或超时不受主动止盈下限约束。</li>
<li>早期规则固定前 20 根完整 15 分钟的最高价为关口 K，取前 14 根 ATR 为 A，时段开始前最后完整小时收在近 24 小时区间上方 35%，高于上行 EMA20。首 5 分钟收盘 C 位于本根上四分之一，振幅不超过 3A，A/C 在 0.33% 至 1.5%，量速等于 3 倍首 5 分钟成交量除以前 20 根 15 分钟成交量中位数，要求至少 1.5，V 要求至少 3。保留前高过滤。E、V 取 K &lt; C ≤ K+A，B 取 K−0.25A ≤ C ≤ K。再等一分钟按标记价检查所在侧、顺向偏移不超过 0.5A、绝对偏移不超过 0.5%，用该分钟成交开盘价加滑点。B 复核仍须落在该窄区。W 在同一 15 分钟时段末重新确认收盘高于 K，下一分钟下单。</li>
<li>所有数据及判定以本地历史快照为准。新增公开行情从 OKX 的 history-candles、history-mark-price-candles 与月度资金费文件读取。每币连同预热 86,880 分钟，5 分钟量和价格经逐分钟合并核验。ETH 有 57 个结算时间戳比整分钟晚 1 至 2 秒，归入所在分钟，未与新增实验开平仓同分钟。不能核实历史订单排队、主动买卖盘、真实滑点、精确强平与瞬时成交顺序。固定时长分析未模拟限仓或取整。不同分期与自然月数据重叠，账户数和逐笔总数不能作为独立样本量。</li>
<li>Python 按历史分钟线独立扫描提前候选、检查入场条件、费用、资金费、持仓、最低权益和回撤。原始 H 仍复用上轮信号与退出模块。早期候选 CSV 的 touch 只看首 5 分钟，touchThroughEntry 覆盖等待期间第 6 分钟，二者均为标记价，不推断真实盘口。Bnet 为该分支实际模拟净额，net60 为另算的固定名义一小时结果。holdOct 指新增四期，hold23 指 2023 年末四期，month 指自然月，后缀 2 指双倍成本。</li></ul>
<p>复算包解压后从根目录运行 <code>python -B -X utf8 edgeLong/check.py</code>。完整重跑加 <code>--all</code>，依赖 Python、NumPy 和 Node.js。原脚本保留在 momentum，修改副本与差异在 edgeLong，返回原版可运行 <code>python -B -X utf8 momentum/check.py</code>。本轮未改动任何账户、部署或历史源文件。</p>
<p>相关明细　<a href="117笔BTC多单.csv">117 笔多单</a>　<a href="7笔提前开仓.csv">7 笔提前开仓</a>　<a href="账户对照.csv">账户对照</a>　<a href="全部提前信号核对.csv">全部提前信号</a>　<a href="全部交易.csv">全部账本</a></p></main></html>"""
f=Path('BTC多单研究报告.html')
if '--check' not in sys.argv:f.write_bytes(h.encode())
assert f.read_bytes()==h.encode()
print('PASS report',len(data),'trades',len(q),'BTC longs',len(p),'near-edge fills',len(h.encode()),'bytes')
