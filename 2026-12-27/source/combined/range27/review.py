from stats import *
from html import escape
from html.parser import HTMLParser
from datetime import datetime
r=load('最终对照');fr=load('返还敏感性');p=load('方向识别');e=load('震荡归因')
nms={'LG':'趋势基准','LGB':'全部反转＋趋势','LGR':'仅震荡','LGM':'分类反转＋趋势','LGD':'再晚 1 分钟','LGN':'未通过组＋趋势','LGW':'只等 5 分钟','LGF':'确认后＋趋势'}
def fa(n):return one(r,版本=n)
def v(k):return f'{float(k):.2f}'
def pct(k):return v(k)+'%'
def tb(head,rows):
 return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+x+'</th>'for x in head.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>'for x in line)+'</tr>'for line in rows)+'</tbody></table></div>'
def link(items):return '<p class="links">'+''.join('<a href="'+s+'">'+s.split('.')[0]+'</a>' for s in items.split())+'</p>'
def data(n):
 a=fa(n);b=fa(n+'2')
 return [nms[n],v(a['连续期末']),v(b['连续期末']),pct(a['最大回撤']),a['开单'],pct(a['胜率']),v(a['月均']),a['达40月']+'/23']
def report_time(n):
 a=fa(n);return [nms[n]]+[v(a[g]) for g in years]+[v(a['均额']),pct(a['持仓占比'])]
def stats(z):return [[i['名称'],i['笔数'],i['盈利'],pct(i['盈利率']),v(i['毛额']),v(i['净额'])]for i in z]
def obs(g,a):
 z=one(p,段=g,分类=a,门槛='可达标')
 return [g.replace('y','20'),a,z['数量'],pct(z['三小时方向']),v(z['三小时净均']),pct(z['六小时回中线']),v(z['六小时净均'])]
def cost(n):
 x=one(fr,段='carry',版本=n)
 return [nms[n]]+[v(x[k])for k in ['毛额','手续费','滑点','资金费','震荡净额','返还后震荡','即使全返震荡']]
m=fa('LGM');base=fa('LG')
assert (int(m['开单']),int(m['震荡数']),int(m['震荡赢']))==(360,261,79)
b=pick(load('交易'),n='LGM',g='carry');a=pick(load('交易'),n='LG',g='carry')
def label(i):return i['signal'],i['s'],i['type'],i['setup'],i['d']
x={label(i):i for i in a};y={label(i):i for i in b if i['type']!='range'}
assert set(x)==set(y) and len(x)==99
changes=[]
for k,i in x.items():
 j=y[k]
 changes.append(dict(信号=k[0],币=k[1],类型=k[2],原入场=i['entry'],新入场=j['entry'],原退出=i['exit'],新退出=j['exit'],原原因=i['why'],新原因=j['why'],原目标=i['goal'],新目标=j['goal'],原保证金=i['margin'],新保证金=j['margin'],原净额=i['net'],新净额=j['net'],变化=float(j['net'])-float(i['net'])))
export('原趋势对账',changes)
diff=[z for z in changes if z['原退出']!=z['新退出']or z['原入场']!=z['新入场']]
assert len(diff)==15
over=[]
for j,t in enumerate(b):
 for w in b[:j]:
  start=max(t['entry'],w['entry']);end=min(t['exit'],w['exit'])
  if end<=start:continue
  assert t['s']!=w['s']
  over.append(dict(开始=start,结束=end,分钟=int((datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds()/60),同向=int(t['d']==w['d']),第一币=t['s'],第一类=t['type'],第二币=w['s'],第二类=w['type']))
export('双仓重叠',over)
assert int(total(over,'分钟'))==int(one(load('账户'),g='carry',n='LGM')['dual'])
near(total(changes,'变化')+float(m['震荡净额']),float(m['连续期末'])-float(base['连续期末']))
mrow=one(fr,版本='LGM',段='carry')
counts=collections.Counter(i['why'] for i in pick(load('处理'),n='LGM',g='carry'))
assert counts['中线空间不足']==1191
code=pick(load('另段账户'),g='winter')
def outside(n):
 z=pick(code,n=n)
 return [nms[n],v(one(load('账户'),n=n,g='recent')['eq']),v(one(load('另段账户'),g='early22',n=n)['eq']),str(sum(float(i['eq'])>100 for i in z))+'/6']
bounce=one(p,段='四段',分类='震荡',门槛='可达标')
css="""*{box-sizing:border-box}body{background:#edf3f5;color:#142e40;font:16px/1.75 system-ui,'Microsoft YaHei',sans-serif;margin:0}main{max-width:1000px;margin:auto;padding:18px}header,section{background:white;border-radius:14px;padding:23px 28px;margin:16px 0}header{background:#10334a;color:white}header small{color:#a2ddd4}h1,h2{line-height:1.4;margin:8px 0}h1{font-size:clamp(24px,4vw,34px)}h2{font-size:22px}h3{font-size:17px}p{margin:10px 0}.scroll{overflow:auto}table{border-collapse:collapse;font:14px/1.8 system-ui;white-space:nowrap;width:100%;font-variant-numeric:tabular-nums}th,td{padding:7px 9px;text-align:right;border-bottom:1px solid #dee8ed}th{background:#e1f1ee;color:#12595a}td:first-child,th:first-child{text-align:left;position:sticky;left:0;background:white;font-weight:600}a{color:#00695e;text-underline-offset:4px}.links{display:flex;gap:6px;flex-wrap:wrap}.links a{font-size:14px;padding:4px 8px;background:#eaf3f3;border-radius:6px;text-decoration:none}.alert{background:#fff3e0;padding:10px 15px;border-left:4px solid #e99739}.bar{display:grid;grid-template-columns:95px 1fr 78px;align-items:center;gap:10px;font-size:14px}.bar b{text-align:right}.bar i{height:14px;border-radius:3px}.bar div{display:flex;background:#e8eef2}@media(max-width:660px){main{padding:6px}header,section{padding:15px;margin:9px 0}h2{font-size:19px}body{font-size:15px}}"""
bars=''.join(f'<div class="bar"><span>{k}</span><div><i style="width:{100*abs(float(mrow[k]))/190:.2f}%;background:{c}"></i></div><b>{v(float(mrow[k])*u)}</b></div>'for k,u,c in [('毛额',1,'#167872'),('手续费',-1,'#d38742'),('滑点',-1,'#d38742'),('震荡净额',1,'#bc524a')])
doc=f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>震荡反转能否补足趋势单</title><style>{css}</style></head><body><main><header><small>潮汐 · 2026.12.27　 /　历史模拟研究</small>
<h1>增加 261 笔震荡单，账户还剩多少？</h1>
<p>100 U 起步，连续 699 天后剩 57.71 U。原趋势策略在同一段历史上为 789.31 U。等反转确认后再进场，余额为 72.68 U。三组数据来自独立回放。新增规则不采用。</p></header>
<section><h2>01　先看成本，再看频率</h2>
<p>只算主试验新增的 261 笔。价差收益远低于双边交易成本，另有资金费净收入 0.47 U。</p>{bars}
<p>按每笔实际模拟仓位，手续费与滑点共 {v(float(mrow['手续费'])+float(mrow['滑点']))} U。即使所有手续费都返还，震荡部分仍亏 77.18 U。以下只加回已发生手续费，未用返还重新开仓。</p>
{tb('震荡部分 毛额 手续费 滑点 资金费 净额 返65%后 全返后',[cost(n)for n in ['LGM','LGD','LGW','LGF']])}
<p class="alert">65% 返佣仅为假设。主试验全户包括原趋势单，若事后统一加回手续费的 65%，余额为 {v(mrow['全户返还后余额'])} U。震荡部分依然拖累账户。没有实际返佣记录。</p>
{link('返还敏感性.csv 震荡逐单.csv 震荡归因.csv')}</section>
<section><h2>02　原策略、独立震荡与合并交易</h2>
<p>2025 年 1 月 1 日至 2026 年 11 月 30 日共 23 个月。各组从 100 U 开始。主试验是分类反转加趋势。双倍成本指手续费与滑点各乘二，资金费保持原值，全部从头重跑。</p>
{tb('方案 期末U 双倍期末U 回撤 笔数 净胜率 月均 达40月数',[data(n)for n in nms])}
<p>判断震荡后才反做，交易数从 99 增至 360，达 40 笔的月份只有 3 个。即使多等一分钟，最大回撤仍超过 80%。追加确认在相同等待时长下比只等待的期末多 23.10 U，但两者均亏损。</p>
<h3>各年段分别重置 100 U</h3>
{tb('方案 2023* 2024 2025 2026* 连续笔均 连续持仓率',[report_time(n)for n in nms])}
<p>2023 年从 1 月 5 日至 12 月 30 日，2026 年为前 11 个月。持仓率按至少有一笔持仓的分钟占比。主试验和追加确认在四个独立年段全部亏损。每个年段重新暖机，不与连续结果相加。</p>
{link('最终对照.csv 总览.csv 连续月末.csv 确认连续月末.csv 账户.csv 交易.csv 确认账户.csv 确认交易.csv')}</section>
<section><h2>03　识别出震荡，为什么还是赚不到</h2>
<p>前 24 小时用 96 根完整 15 分钟标记线，排除当前信号线。区间方向效率等于从起点到终点的净位移绝对值除以逐小时绝对位移之和。效率不超过 0.25 且跨中线至少两次，定义为震荡。仅刺穿一侧后收回原半区，尝试向中线交易。价格形态只作代理，未使用订单簿。</p>
<p>对所有候选单独观察。每次固定 500 U 名义仓位，先排除价格偏离、止损过宽和中线空间不够 4 U 的机会。方向看入场时到三小时后标记价，回中线按六小时内的分钟开盘价。定时净额是固定持有、不执行中途止损的诊断，允许样本重叠，不可当作账户收益。</p>
{tb('年段 分类 数量 三小时方向对 三小时净均 六小时回中线 六小时净均',[obs(g,k)for g in years+['四段']for k in ['震荡','其他']])}
<p>四段合计 1,751 次震荡候选，三小时方向正确率 56.65%，六小时回到中线的只有 19.59%。相同条件下的其他组回中线比例为 11.48%。分类提高了回到中线的比例，收益仍不足以覆盖成本。实际主试验里还有 1,191 个候选因按当时权益计算的净止盈空间不足被跳过。</p>
{link('研究约定.md 确认约定.md 方向识别.csv 定时观察.csv 候选.csv 处理.csv')}</section>
<section><h2>04　亏在什么方向，怎么退出</h2>
{tb('方向 笔数 盈利 净胜率 毛额 净额',stats(pick(e,段='carry',版本='LGM',分法='币种方向')))}
{tb('退出 笔数 盈利 净胜率 毛额 净额',stats(pick(e,段='carry',版本='LGM',分法='退出')))}
<p>ETH 多单毛额已经为负，返佣不能修复方向错误。261 笔中 172 笔止损，36 笔主动止盈，另 53 笔满 6 小时退出。并非每次盈利都到了主动止盈线。两币同时持仓 {int(total(over,'分钟')):,} 分钟，其中同向 {int(total([i for i in over if i['同向']],'分钟')):,} 分钟。只有两个币，不能据此假设风险已经分散。</p>
<h3>为什么余额差距大于震荡单本身的亏损</h3>
<p>99 笔原趋势信号全部找到对应单。84 笔同进同出，手数改变使净额减少 213.47 U。另 15 笔入场或退出时点改变，合计少 331.89 U。再计震荡亏损 186.25 U，按未舍入数字合计少 731.60 U。账户权益影响下一笔仓位，固定 4 U 的净止盈下限也会改变小账户的退出时机。</p>
{link('原趋势对账.csv 换单明细.csv 换单汇总.csv 双仓重叠.csv')}</section>
<section><h2>05　反例、限制与复核</h2>
{tb('版本 12月前25天 2022年60天 清洁段盈利数',[outside(n)for n in ['LG','LGR','LGM','LGD']])}
<p>2022 年 6 月 9 日至 8 月 8 日零点前的原段含零成交分钟与聚合量冲突，完整 60 天只作诊断。六个清洁区间共 20 天，各自起算。12 月取 2026 年前 25 天。所有年份曾用于研究，独立新行情验证仍缺。设定阈值为研究假设，未扫描最优值。</p>
<p>BTC 与 ETH 永续，100 倍全仓，开仓前权益的 5% 为单笔保证金预算，同币只开一向，最多两仓。主试验在信号收盘后一分钟开盘成交。止损至少 0.4%，参考信号极值外四分之一平均真实波幅，距离超过 1.2% 跳过。到中线并扣成本后净赚至少 4 U 与保证金 80% 两者较大值才主动止盈。先检查已完成分钟和当前开盘是否触及止损，再按当前交易开盘含滑点退出。资金费按历史结算。每边手续费 0.05%、滑点 0.06%。未模拟逐笔排队、断网与交易所完整强平。</p>
<p>已按分钟独立核算资金、仓位、持仓重叠、止损止盈和净额，原 LG 与上期逐笔匹配。2026-12-27 核查的<a href="https://www.okx.com/docs-v5/en/">公开接口说明</a>可用于核对标记价、成交价与资金费口径。研究数据为本地历史快照。保留趋势基准用于后续对照，在新样本验证前不采用此反转模块。</p>
{link('复算说明.md 另段账户.csv 另段交易.csv')}</section></main></body></html>"""
class Audit(HTMLParser):
 def handle_starttag(self,tag,attrs):
  if tag=='a':
   x=dict(attrs)['href']
   if not x.startswith('https://'):assert(D/x).is_file(),x
Audit().feed(doc)
save('震荡与趋势切换.html',doc.encode())
print('PASS report',len(doc.encode()),'B',len(changes),'matched',len(diff),'changed',len(over),'overlaps')
