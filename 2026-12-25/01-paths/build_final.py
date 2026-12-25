import json,csv,statistics as st, pathlib as p,math,collections,os
os.chdir(p.Path(__file__).resolve().parent)
def rows(fn):return list(csv.DictReader(open('results/'+fn+'.csv',encoding='utf-8-sig')))
names=['fixhistory','waithistory','fixjune','waitjune']
s=[v for name in names for v in rows(name+'-stats') if v['id']!='C0']
d={v['k']:v for v in s}
def get(i,key,mode='fixed',cost=1,delay=1):return d[f'{key}_{i}_{mode}_{cost}_{delay}']
def show(a):return ('RISK' if a['breach'] else str(round(float(a['net']),2)))+'/'+a['n']
ids=list(dict.fromkeys(v['id'] for v in s))
mths=['06','07','08','09','10','11']

from pathlib import Path
import hashlib,os
os.chdir(Path(__file__).resolve().parent)
def fmt(v,dp=2):return None if v=='' else round(float(v),dp)
assert len(d)==1144
labels=['现行信号近似','原信号固定退出','回踩边界守住','突破失效反手','扫过前高低收回','24 小时突破','双周期趋势回踩','区间收窄后突破','趋势震荡分流','分流加资金费过滤','仅 BTC 空等反弹','两币空单等反弹','双向都等回调']
keys=['net','fees','n','wr','dd','low','minTake','tps','streak','held','slip','funding','raw','bestDayRemoved','collisions']
result={v['k']:[*[fmt(v[k],6) for k in keys],v['breach'].split('|')[0],v['firstDenied']] for v in s}
wins=list(csv.DictReader(open('launch.csv',encoding='utf-8-sig')))
seq={}
for a in wins:
 k=a['strategy'].replace('C0','A0')+'_'+a['mode']+'_'+a['cost']
 seq.setdefault(k,[]).append([a['start'][5:10],fmt(a['eq'],5),fmt(a['eq60'],5),fmt(a['eq65'],5),fmt(a['low']),int(a['n']),a['breach'][:10]])
assert len(seq)==24 and all(len(a)==175 for a in seq.values())
assert all(all(v['breach'] or float(v['wr'])<75 or int(v['n'])<40 for v in s if v['period']==k and v['mode']=='fixed' and v['cost']=='1' and v['delay']=='1') for k in mths)
assert max(float(v['wr']) for v in s if v['period'] in mths and v['mode']=='fixed' and not v['breach'] and v['cost']=='1' and v['delay']=='1' and int(v['n'])>=40)<52.39
data=json.dumps({'labels':dict(zip(ids,labels)),'rows':result,'roll':seq},ensure_ascii=False,separators=(',',':'),allow_nan=False)
def put(name,body):
 f=Path(name)
 with f.open('wb') as out:out.write(body.encode('utf8'))
 b=f.read_bytes()
 assert b.decode('utf8')==body
 print(name,len(b),hashlib.sha256(b).hexdigest())
body=Path('final.template').read_text(encoding='utf8').replace('@@DATA@@',data).replace('仅在 6 月试验中','在 6 月试验中').replace('<!-- WHY -->','')
assert '@@DATA@@' not in body
put('潮汐研究报告.html',body)
import io
lines=io.StringIO()
wr=csv.writer(lines)
wr.writerow('规则编号,策略,区间,起始,截至,模式,成本倍数,延迟分钟,平仓数,净胜笔数,净胜率百分比,净盈亏U,假设60返还净盈亏U,假设65返还净盈亏U,费用U,滑点U,资金费U,回撤百分比,最低权益U,最长连亏,主动止盈次数,主动止盈最低净额U,风险中断,首次余额或数量受限'.split(','))
for v in s:
 periods={'06':'独立六月','all':'七月起连续','train':'七至九月','review':'十至十一月','extra':'追加35小时','12':'十二月部分'}
 wr.writerow([v['id'],dict(zip(ids,labels))[v['id']],periods.get(v['period'],v['period']+'月'),v['lo'],v['hi'],{'fixed':'5U可同时两仓','one':'5U单仓','risk':'1%风险单仓','relative':'缩仓与相对止盈'}[v['mode']],v['cost'],v['delay'],v['n'],v['w'],v['wr'],v['net'],'' if v['breach'] else round(float(v['net'])+.60*float(v['fees']),7),v['reb65'],v['fees'],v['slip'],v['funding'],v['dd'],v['low'],v['streak'],v['tps'],v['minTake'],v['breach'],v['firstDenied']])
assert Path('各策略场景.csv').read_bytes()==('\ufeff'+lines.getvalue()).encode('utf8')
print('PASS report',len(s),len(wins),sum(int(v['n']) for v in s))
