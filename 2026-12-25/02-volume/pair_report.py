from pathlib import Path
import statistics as st, collections as c, csv,io,sys,hashlib,os,math
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise ValueError('Run with assertions')
def rows(s):return list(csv.DictReader(Path(s+'.csv').read_text(encoding='utf-8-sig').splitlines()))
def emit(s,t):
 a=io.StringIO()
 assert all(len(r)==len(t[0]) for r in t)
 csv.writer(a,lineterminator='\r\n').writerows(t)
 b=('\ufeff'+a.getvalue()).encode('utf8')
 f=Path(s+'.csv')
 if '--save' in sys.argv and not f.exists():f.write_bytes(b)
 assert f.read_bytes()==b
 print('PASS',f,len(t)-1,len(b),hashlib.sha256(b).hexdigest()[:14])
def eq(a,b): assert abs(float(a)-float(b))<1e-6,(a,b)
def n(v):return '' if v is None or v=='' else round(float(v),6)
pos={'fixed':'每笔约5U','risk':'每笔风险约1%'}
r=rows('rolling-new');g=rows('twin-orders')
pair=[['启动时间','结束时间','双仓模式','成本倍数','原门槛期末U','强量版期末U','同日起点差额U','原门槛最低权益U','强量版最低权益U','原门槛停算时间','强量版停算时间','原平仓数','强量版平仓数']]
ledger=[['双仓模式','交易对','方向','信号时间','配对情况','直接来自波幅放宽','原门槛成交时间','强量版成交时间','原门槛净额U','强量版净额U','净额变化U']]
for mode in pos:
 for cost in ['1','2']:
  f={z['start']:z for z in r if z['version']=='fixed' and z['size']==mode and z['cost']==cost}
  s={z['start']:z for z in r if z['version']=='surge' and z['size']==mode and z['cost']==cost}
  assert f.keys()==s.keys() and len(s)==175
  diffs=[]
  for t in sorted(f):
   a,b=f[t],s[t]
   assert a['end']==b['end']
   change=''
   if a['eq'] and b['eq']:
    change=float(b['eq'])-float(a['eq']);diffs.append(change)
   pair.append([t,a['end'],pos[mode],cost,n(a['eq']),n(b['eq']),n(change),n(a['low']),n(b['low']),a['riskStop'],b['riskStop'],a['closed'],b['closed']])
  print(mode,cost,len(diffs),sum(x>0 for x in diffs),round(st.median(diffs),3),round(min(diffs),3))
def index(version):
 data=[v for v in g if v['version']==version and v['size']=='risk' and v['period']=='jun-dec' and v['cost']==v['delay']=='1']
 d={(v['signal'],v['s'],v['dir']):v for v in data}
 assert len(d)==len(data)
 return d
a,b=index('fixed'),index('surge')
for k in sorted(set(a)|set(b)):
 x,y=a.get(k,{}),b.get(k,{})
 u=x.get('net');v=y.get('net')
 ledger.append([pos['risk'],k[1],'多' if k[2]=='1' else '空',k[0],'共同成交' if x and y else '仅原门槛' if x else '仅强量版','是' if y.get('new')=='1' else '否',x.get('start',''),y.get('start',''),n(u),n(v),n(float(v or 0)-float(u or 0))])
assert (len(a),len(b),len(a.keys()&b.keys()))==(160,195,149)
for i in ('共同成交','仅原门槛','仅强量版'):
 vals=[z[-1] for z in ledger[1:] if z[4]==i];print(i,len(vals),sum(vals))
assert abs(sum(z[-1] for z in ledger[1:])-28.97922984)<1e-4
emit('同日起跑',pair);emit('同信号成交对照',ledger)
out=[['仓位','单边手续费bp','单边滑点bp','返还比例','返还到可用余额','已平仓','盈利笔数','净胜率（不含返还）','期末可用U','期末待返U','含待返合计U','最低采样权益U','最大回撤%','首次余额或数量受限时间','当时可用U','模型开仓需求U','风险中断时刻','最多月开单','最低主动止盈净额U']]
costs=rows('cost-study');timing=rows('rebate-timing')
assert len(timing)==56 and len(costs)==48
for v in timing:
 if not v['riskStop']:
  eq(float(v['end_available'])+float(v['pending']),v['end_including_pending'])
  eq(100+float(v['closed_net'])+float(v['credited']),v['end_available'])
  assert float(v['minTP'] or 4)>=4
  if v['credit_days']=='0':
   z=next(o for o in costs if o['period']=='jun-dec' and all(v[f]==o[f] for f in ('size','gate','fee_bp','slip_bp')))
   eq(v['end_including_pending'],z[{'0':'end0','0.6':'end60','0.65':'end65'}[v['rate']]])
 else:assert not v['end_available'] and not v['end_including_pending']
 out.append([pos[v['size']],v['fee_bp'],v['slip_bp'],'%.0f%%'%(float(v['rate'])*100),('无' if v['rate']=='0' else {'0':'仅期末估算','1':'次日零点','7':'每7天零点'}[v['credit_days']]),v['trades'],v['wins'],'%.2f%%'%(100*int(v['wins'])/int(v['trades'])),n(v['end_available']),'' if v['riskStop'] else n(v['pending']),n(v['end_including_pending']),n(v['low']),n(v['dd']),v['firstDenied'],n(v['firstDeniedFree']),n(v['firstDeniedCost']),v['riskStop'],v['maxMonth'],n(v['minTP'])])
emit('返还时点对照',out)
print('PASS paired and timing')
