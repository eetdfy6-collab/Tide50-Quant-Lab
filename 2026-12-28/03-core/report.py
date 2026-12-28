from tickaudit import *
def read(f):
 with (p/(f+'.csv')).open(encoding='utf-8-sig')as h:return list(csv.DictReader(h))
def num(t):return '—'if t in ('',None)else f'{float(t):,.2f}'
def pct(t):return num(t)+'%'if t not in ('',None)else '—'
def table(cols,rows):
 h='<div class="scroll" tabindex="0"><table><thead><tr>'+''.join('<th>'+i+'</th>'for i in cols.split())+'</tr></thead><tbody>'
 for r in rows:
  h+=('<tr class="hi">'if r[0].startswith('原候选')else '<tr>')+''.join('<td>'+str(i)+'</td>'for i in r)+'</tr>'
 return h+'</tbody></table></div>'
names=dict(guard='原候选 LGguard',thin='备用 0.25% · 1 秒',gap='备用 0.50% · 1 秒',fastthin='备用 0.25% · 0.1 秒',slowthin='备用 0.25% · 5 秒',fastgap='备用 0.50% · 0.1 秒',slowgap='备用 0.50% · 5 秒',last='改用成交价分钟线触发',delay='止损再等一分钟',pair='合亏 10% 全退',weak='合亏 10% 退较弱仓',shield='不加同向第二仓',flats='同向时亏至半程退出',capstop='初始计划亏损上限 7.5%',fail='两次 5 分钟失守退出',snapback='两次失守并亏至半程',tail='7.5% ＋ 合亏全退',mix='再加两次失守退出',btcfast='BTC 15 分钟同跌',btchour='BTC 60 分钟同跌',waitbar='等第 6 分钟再开',holdbar='再要求 5 分钟收在下方')
periods=dict(carry='主区间 · 699 天',early22='2022.06.09–08.07',external='2022.08.08–08.30',new='新增 2022.08.31–09.30',y23='2023.01.05–12.30',y24='2024 全年',y25='2025 全年',y26='2026.01–11',recent='2026.12.01–12.25')
data=read('summary');allrows={(a['version'],a['period'],int(a['cost'])):a for a in data};assert len(allrows)==len(names)*2*len(periods)
def row(n,g='carry',c=1):return allrows[(n,g,c)]
def modes(keys,g='carry'):
 rows=[]
 for n in keys:
  v=row(n,g);u=row(n,g,2)
  rows.append([names[n],v['wins']+' / '+v['count'],pct(v['WR']),num(v['end']),pct(v['dd']),pct(v['worst']),pct(v['worst5']),num(u['end']),pct(u['dd'])])
 return table('模拟规则 净胜/总数 净胜率 期末U 回撤 最差单笔 最差五笔均值 双倍期末U 双倍回撤',rows)
def ticktable():
 a=read('ticks');return table('合约 触及成交价时间 原净损失率 1秒假设损失率 净变化U',[[v['s'],v['tradeTouch'],pct(v['baseLossPct']),pct(v['lossPct']),num(v['benefit'])]for v in a if v['lagMs']=='1000'])
def cases():
 a=read('auxiliary');b=read('trades');out=[]
 for r in a:
  if r['version']!='thin'or r['period']!='carry'or r['cost']!='1':continue
  t=next(t for t in b if t['version']=='guard'and t['signal']==r['signal']and t['s']==r['coin'])
  out.append([r['coin'][:3],r['touch'],r['at'][11:],pct(t['pct']),pct(r['pct']),num(float(r['pct'])-float(t['pct']))])
 return table('币种 备用触发时刻 模拟成交时刻 原净盈亏率 备用净盈亏率 改善百分点',out)
def groups():
 a=read('overlap');out=[]
 for i in a:
  if i['period']!='carry'or i['cost']!='1'or i['version']!='pair'or not i['trigger']:continue
  j=next(t for t in a if t['period']=='carry'and t['version']=='guard'and t['cost']=='1'and t['first']==i['first'])
  out.append([i['trigger'][:16],pct(j['minPct']),pct(j['combinedPct']),pct(i['combinedPct']),num(float(i['combinedPct'])-float(j['combinedPct']))])
 return table('触发时间 原双仓最深浮亏¹ 原两笔最终净额¹ 全退净额¹ 改善百分点',out)
def chart():
 out=[];x=load('ablate')['accounts']
 for n in ['guard','thin','gap']:
  q=next(a for a in x if a['n']=='LG'+n)
  out.append([names[n],num(row(n)['end']),num(q['eq']),num(q['eq']-float(row('guard')['end'])),num(next(a['eq']for a in x if a['n']=='LG'+n+'2'))])
 return table('规则 完整期末U 单次还原后U 还原后与原版差额U 还原后双倍U',out)
def years():
 return table('独立起算 原候选U 备用0.25%U 备用0.50%U 原双倍U 0.25%双倍U 0.50%双倍U',[[h]+[num(row(n,g,k)['end'])for k in [1,2]for n in ['guard','thin','gap']]for g,h in periods.items() if g!='carry'])
def filters():
 return '<select aria-label="比较区间" id="period">'+''.join(f'<option value="{g}">{t}</option>'for g,t in periods.items())+'</select>'+''.join(f'<div class="block" data-group="{g}"'+(' hidden'if g!='carry'else '')+'>'+modes(names,g)+'</div>'for g in periods)
def entry():
 l=read('trades');m=[a for a in l if a['version']=='guard'];out=[]
 for n in ['guard','btcfast','btchour','waitbar','holdbar']:
  v=[a for a in l if a['version']==n];tags={(a['s'],a['signal'])for a in v};skip=[a for a in m if (a['s'],a['signal'])not in tags]
  out.append([names[n],sum(float(a['net'])>0 for a in skip),sum(float(a['net'])<0 for a in skip),num(row(n)['end']),pct(row(n)['dd']),num(row(n,'y23',2)['end']),num(row(n,'y24',2)['end']),num(row(n,'new')['end'])])
 return table('普通ETH破位空单 少做盈利笔 少做亏损笔 期末U 回撤 2023双倍U 2024双倍U 新段U',out)
def write():
 h=(p/'layout.html').read_text(encoding='utf-8-sig')
 for tag,part in dict(css=(p/'style.css').read_text(encoding='utf8'),main=modes(['guard','thin','gap','mix','pair']),chart=chart(),cases=cases(),groups=groups(),ticks=ticktable(),all=filters(),entry=entry(),years=years(),N=sum(int(a['count'])for a in data),m=len(data)).items():h=h.replace('@@'+tag+'@@',str(part))
 assert '@@'not in h
 (p/'潮汐核心优化-第二轮.html').write_text(h,encoding='utf8')
if __name__=='__main__':write()
