from run import *
import copy
pkt=json.loads((P/'example.json').read_bytes())
res=evaluate(pkt);states=res['state'];assert len(states['accounts'])==4
assert all(q['eq']==50 for q in res['snapshot'].values())
db=localdb(':memory:');store(db,pkt['t'],res,{},0)
try:
 store(db,pkt['t'],res,{},0);raise AssertionError()
except sqlite3.IntegrityError:pass
assert load(db)==res['state']
print('PASS atomic checkpoint, duplicate minute, restart')
prev=copy.deepcopy(states);prev['last']=pkt['t']-M*3;prev['clean']=50
for d in prev['accounts'].values():
 d['start']-=M*3;d['end']-=M*3;d['last']=prev['last'];d['queue']={'BTCUSDT':{'bar':prev['last']}}
pkt['state']=prev
r=evaluate(pkt)
assert r['gap'] and not r['fresh'] and not r['events'] and all(not d['queue'] for d in r['state']['accounts'].values())
print('PASS missed minutes cancel pending signals, no backfill')
pkt['halt']=True;prev['last']=pkt['t']-M
r=evaluate(pkt)
assert not r['fresh']and not r['events'] and all(not d['queue']for d in r['state']['accounts'].values())
print('PASS halt drops pending signals')
try:
 validate({'ts':0},{'ts':1},99999);raise AssertionError()
except ValueError:pass
print('PASS stale snapshot refused')
subprocess.run([NODE,'test.mjs'],check=True,cwd=P)
# Offline fixture for the complete minute pipeline. A hand-created bearish ETH signal
# and a known market environment exercise the one-way route and journal.
z=json.loads((P/'example.json').read_bytes());tm=z['t'];bar=tm//(15*M)*(15*M)
t=bar+M
import copy
st=copy.deepcopy(states);st['begin']=t-1440*M;st['last']=t-M;st['clean']=9;st['bar']=bar
for d in st['accounts'].values():
 d['start']=st['begin'];d['end']=d['start']+d['span'];d['last']=t-M
for sym,a in z['feed'].items():
 for i,row in enumerate(a['m']):row[0]=t-(len(a['m'])-i)*M
 for i,row in enumerate(a['h']):
  px=a['quote']['price']*(1+.0005*(99-i));rng=.04 if i>=76 else .001
  a['h'][i]=[row[0],px,px*(1+rng),px*(1-rng),px]
 a['quote']['bidSize']=5
px=z['feed']['ETHUSDT']['quote']['price']
st['inds']['ETHUSDT']={'s':'ETHUSDT','bar':bar,'t':bar,'close':px,'reference':px,'atr':px*.006,'trend':-1,'code':{'B':-1},'type':{'B':'breakout'},'start':{'B':bar},'edges':{'B':px*1.003},'crowded':False}
z.update(state=st,t=t)
y=evaluate(z);assert len(y['events'])==2 and all(o['q']<0 and 'Short' in o['name'] and o['bookBps']is not None for o in y['events'])
db=localdb(':memory:');store(db,t,y,{},t)
try:
 store(db,t+M,y,{},t+M);raise AssertionError()
except sqlite3.IntegrityError:pass
assert db.execute('select count(*)from orders').fetchone()[0]==2 and db.execute('select count(*)from ticks').fetchone()[0]==1
print('PASS offline forced signal, one-way accounts, depth estimate, duplicate order rollback')
