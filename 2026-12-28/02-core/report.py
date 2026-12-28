from timing import *
import html
def read(name):
 with (p/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
stat=read('accounts');key={(r['rule'],r['g'],int(r['cost'])):r for r in stat}
def row(n,g='carry',c=1):return key[('LG'+n,g,c)]
def num(x):return '—'if x in ('',None)else f'{float(x):,.2f}'
def pct(x):return num(x)+'%' if x not in (None,'')else '—'
def table(head,rows):
 h='<div class="scroll" tabindex="0"><table><thead><tr>'+''.join('<th>'+k+'</th>' for k in head.split())+'</tr></thead><tbody>'
 for z in rows:
  h+=('<tr class="hi">'if z[0].startswith('主候选 ·') or z[0]=='LGguard'else '<tr>')+''.join('<td>'+str(k)+'</td>'for k in z)+'</tr>'
 return h+'</tbody></table></div>'
names={'':'原趋势版','back':'收回一次即取消','twice':'连续两次收回取消','direct':'回踩后直接进场','first':'只等首次确认','hold':'确认前五分钟守位','solo':'限制同向第二仓','cap':'单笔计划风险上限 5%','align':'96 小时双币严格同向','day':'双币 24 小时不逆向','break':'开放普通突破做多','drive':'放量快涨且双币联动','flex':'同向时放宽振幅','free':'去掉振幅门槛','both':'收回取消＋快涨做多','nodir':'去掉 96 小时方向','noeth':'去掉 ETH 延续率','upturn':'上涨回调再走强','snap':'跌破前低再收回','holdhi':'突破后守住前高','guard':'主候选 · 方向＋守位','check':'主候选＋收回取消','shield':'主候选＋限同向仓','ten':'主候选＋单笔 10%','total':'主候选＋合计 10%','locked':'单笔 10%＋旧仓已保护'}
def comparison(keys):
 out=[]
 for n in keys:
  a=row(n);out.append([names[n],a['wins']+' / '+a['count'],pct(a['winrate']),num(a['end']),pct(a['dd']),num(row(n,c=2)['end']),num(a['avgMonth']),a['maxMonth']])
 return table('699天连续账户 净赢/总笔 净胜率 期末U 回撤 双倍成本期末U 月均 单月最多',out)
def years():
 out=[]
 for g,t in [('early22','2022.06.09–08.07'),('external','另取 2022.08.08–08.30'),('y23','2023.01.05–12.30'),('y24','2024 全年'),('y25','2025 全年'),('y26','2026.01–11'),('recent','2026.12.01–12.25')]:
  a=row('guard',g)
  out.append([t,a['wins']+' / '+a['count'],num(row('',g)['end']),num(a['end']),pct(a['dd']),num(a['low']),num(row('',g,2)['end']),num(row('guard',g,2)['end'])])
 return table('独立起算区间 主候选赢/总笔 原版U 主候选U 主候选回撤 最低U 原版双倍U 主候选双倍U',out)
def risk():
 rows=[];j=read('jump')
 for n in ['','guard','solo','shield','ten','total','locked']:
  a=row(n);b=[x for x in j if x['g']=='carry'and x['rule']=='LG'+n and x['cost']=='1']
  rows.append([names[n],num(a['firstLow']),pct(a['worstPct']),a['lossRun'],a['dualMin'],pct(b[0]['maxPct']),pct(b[2]['maxPct']),num(b[3]['worstGap'])])
 return table('仓位对照 首月最低U 最差单笔 最长连亏 双仓分钟 逆跳1% 逆跳5% 逆跳10%压力缺口U',rows)
def longs():
 out=[]
 for n in ['upturn','snap','holdhi','break','drive']:
  a=next(r for r in read('comparison')if r['g']=='carry'and r['rule']=='LG'+n and r['action']=='added'and r['cost']=='1')
  b=[r for r in read('direction')if r['rule']=='LG'+n and r['g']=='carry'and r['side']=='1'and r['cost']=='1']
  out.append([names[n],a['wins']+' / '+a['trades'],num(float(a['profit'])+float(a['loss'])),*[i['wins']+' / '+i['count']for i in b],num(row(n)['end']),num(row(n,'y24',2)['end'])])
 return table('做多增量 新增赢/新增笔 新增净额U BTC多赢/总笔 ETH多赢/总笔 全户期末U 2024双倍U',out)
def seconds():
 x=[]
 for k in [1,2,5,10,15,30,60]:
  a=[j for j in read('stop')if int(j['lag'])==k];b=[float(j['change500'])for j in a[2:]]
  x.append([str(k)+' 秒',num(a[0]['newNet']),num(a[1]['newNet']),str(sum(t>0 for t in b))+' / 6',num(sum(b)),num(min(b))])
 return table('相对首次触线秒 BTC旧户净额 ETH旧户净额 研究版少亏 研究版合计变化¹ 单笔最差变化¹',x)
def entry():
 x=[]
 for k in [0,1,5,10,15,30,45,60]:
  a=[j for j in read('lag')if int(j['seconds'])==k];b=sorted(float(j['delta500'])for j in a)
  x.append([str(k)+' 秒',sum(int(j['flip'])for j in a),num(sum(b)),num(st.median(b)),num(b[1]),num(b[0])])
 return table('入场偏移 盈亏翻转笔数 合计变化¹ 中位数¹ 第5百分位¹ 最差¹',x)
def capacity():
 x=[];m=read('months')
 for b in read('supply'):
  cnt=[next(q['trades']for q in m if q['rule']=='LG'+n and q['month']==b['month']and q['cost']=='1')for n in ['','guard']]
  x.append([b['month'],*cnt,b['in_LG'],b['all_signals'],'不足'if int(b['in_LG'])<40 else '需验证'])
 return table('自然月 原版成交 主候选成交 原分支信号上限 全分支信号上限 原分支能否支持40笔',x)
def bars():
 a=[int(t['trades'])for t in read('months')if t['rule']=='LGguard'and t['cost']=='1']
 return '<div class="bars">'+''.join(f'<div title="{2025+k//12}-{k%12+1:02}　{n} 笔"><small>{n}</small><b style="height:{n/40*100}px"></b></div>' for k,n in enumerate(a))+'</div>'
def full():
 out=[]
 for n in names:
  a=row(n);out.append(['LG'+n,names[n],a['count'],pct(a['winrate']),num(a['end']),pct(a['dd']),num(row(n,c=2)['end']),num(row(n,'y23',2)['end']),num(row(n,'y24',2)['end'])])
 return table('版本 机制 笔数 胜率 期末U 回撤 双倍期末U 2023双倍U 2024双倍U',out)
def write():
 count=sum(int(i['in_LG'])<40 for i in read('supply'));allcount=sum(int(i['all_signals'])<40 for i in read('supply'))
 assert max(int(i['maxMonth'])for i in stat if i['g']=='carry' and i['cost']=='1')<=14
 report=(p/'layout.html').read_text(encoding='utf-8-sig')
 for k,v in dict(main=comparison(['','guard','check','shield']),years=years(),incapable=str(count),whole=str(allcount),risktable=risk(),longs=longs(),entry=entry(),seconds=seconds(),capacity=capacity(),bars=bars(),full=full(),back=comparison(['','back','twice','direct','first','hold']),riskcases=comparison(['guard','ten','total','locked','shield']),free=comparison(['','nodir','free','noeth','flex']),auditN=str(len(stat))).items():report=report.replace('@@'+k+'@@',v)
 assert '@@'not in report
 (p/'潮汐核心机制优化-第一轮.html').write_text(report,encoding='utf8')
if __name__=='__main__':write()
