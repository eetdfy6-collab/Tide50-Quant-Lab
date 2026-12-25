from pathlib import Path
import sys,hashlib,io,subprocess,csv,os,collections as c,statistics as st
os.chdir(Path(__file__).resolve().parent)
assert __debug__
def get(n):return list(csv.DictReader(Path(n+'.csv').read_text(encoding='utf-8-sig').splitlines()))
names=dict(base='旧版双币确认',pull='震荡等回踩',tight='风险1%',sized='风险2%',lock='阶梯退出',combo='合并版风险2%',unchangedSize='回踩加阶梯原仓位')
def match(a,b):assert abs(float(a)-float(b))<.00002,(a,b)
def out(n,rows):
 w=io.StringIO()
 csv.writer(w,lineterminator='\r\n').writerows(rows)
 b=('\ufeff'+w.getvalue()).encode()
 f=Path(n+'.csv')
 if '--save' in sys.argv and not f.exists():f.write_bytes(b)
 assert f.read_bytes()==b
 print('PASS',n,len(rows)-1,len(b))
if Path('SHA256SUMS').exists():
 for r in Path('SHA256SUMS').read_text(encoding='utf8').splitlines():
  h,p=r.split('  ',1);assert Path(p).resolve().is_relative_to(Path.cwd()) and hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 print('PASS checksums')
a=[['时段','杠杆','版本','手续费基点','滑点基点','延迟分钟','已平仓','净胜','胜率%','期末U','假设返60%期末U','假设返65%期末U','回撤%','最低权益U','最长连亏','达标主动止盈次数','最低达标止盈U','回落退出未达门槛次数','保证金中位U','风险中断']]
b=[['杠杆','版本','入场月','笔数','净胜','净损益U']]
n=0;checks=0
for tag in ['hist','april','march']:
 stats=get('checked-'+tag+'-stats')
 data=c.defaultdict(list)
 for r in get('checked-'+tag+'-orders'):data[r['k']].append(r)
 for v in stats:
  g=data[v['k']];n+=len(g)
  assert len(g)==int(v['n']) and sum(float(r['net'])>0 for r in g)==int(v['w'])
  assert sum(z['why']=='UNDER' for z in g)==int(v['below'])
  for z in g:
   assert z['signal']<z['entryTime']<=z['exitTime']
   match(float(z['margin'])*int(v['lev']),z['notional'])
   assert float(z['margin'])<=float(z['before'])*.05+1e-6
   match(float(z['raw'])-float(z['fee'])-float(z['slip'])+float(z['funding']),z['net'])
   if z['why']=='UNDER':assert float(z['net'])<float(z['goal'])
  if not v['breach']:
   match(sum(float(r['net']) for r in g)+100,v['eq'])
   match(float(v['eq'])+.65*float(v['fees']),v['eq65'])
  a.append([{'holdout':tag,'full':'06至12月23日','six':'06至11月'}[v['period']],v['lev'],names[v['model']],*[v[k] for k in ['fee','slip','lag','n','w','wr','eq','eq60','eq65','dd','low','streak','tps','minTp','below','medianMargin','breach']]])
  if v['fee']=='5' and v['lag']=='1' and v['period']=='full':
   for mo in range(6,13):
    t=[r for r in g if int(r['entryTime'][5:7])==mo]
    b.append([v['lev'],names[v['model']],mo,len(t),sum(float(z['net'])>0 for z in t),round(sum(float(z['net']) for z in t),5)])
   if v['lev']=='30':
    speed=sum(int(x[3]) for x in b[-7:-1])/6
    print(v['model'],[x[3] for x in b[-7:]],'100 and 200 new trades (months)',round(100/speed,2),round(200/speed,2))
assert len(a)==281 and n==34035
out('七版回放',a);out('月度笔数',b)
print('PASS',len(a)-1,n)
if '--full' in sys.argv:
 subprocess.run([sys.executable,'-B','-X','utf8','adapt.py'],check=True)
 for extra in [[],['--april'],['--march']]:
  subprocess.run(['node','replay.mjs',*extra],check=True)
 print('PASS full')
