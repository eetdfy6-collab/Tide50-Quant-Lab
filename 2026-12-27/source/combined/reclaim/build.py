from pathlib import Path
import sys,difflib,hashlib
folder=Path('reclaim')
(folder/'out').mkdir(exist_ok=True)
ref={'short.mjs':'3c292f54f59d20855b7f26d3768810e29455623b8c8696f9f5437beffcdff636',
'shortBase.mjs':'0a6c4de345ec28c71b21e9467a0e96cc03040fd96ab5b3132b86c046c3570a09',
'shortDouble.mjs':'58255603d63fe8cf3ede50aefc3d22eaf4345415017efe00cc01ba9e7e3e878f'}
def emit(n,old,new):
 assert hashlib.sha256(Path('peer',n).read_bytes()).hexdigest()==ref[n]
 assert new!=old
 for fn,v in [(n,new),(n+'.patch',''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'peer/'+n,'reclaim/'+n)))]:
  p=folder/fn
  if '--write' in sys.argv and not p.exists():p.write_bytes(v.encode())
  assert p.read_bytes()==v.encode()
for n in ['shortBase.mjs','shortDouble.mjs']:
 old=Path('peer',n).read_text('utf8')
 src=old.replace(' const n=++d.entries;',""" if(dir===-1&&s==='ETHUSDT'&&kind==='fast'&&d.path==='S'){
  const scale=d.burst(s,i.bar);
  d.logVol(i,t,scale);
  if(!scale||scale[0]>scale[1]){d.used[s]=i.bar;return '波动过滤';}
 }
 const n=++d.entries;""",1)
 src=src.replace('initialStop:stop,take,dist','initialStop:stop,edge,take,dist',1)
 src=src.replace('  else if(d.allGuard',"""  else if(s==='ETHUSDT'&&dir===-1&&p.kind==='fast'&&'MU'.includes(d.path)&&
   (t===p.signal+6*M||d.path==='M'&&(t===p.signal+11*M||t===p.signal+16*M))){
   const lastClose=d.closedPrice(s,t-M);
   ok(p.edge>0&&p.since<=p.signal+4*M);
   if(lastClose>=p.edge&&px>=p.edge)exit(d,s,t,'收回前低');
  }
  else if(d.allGuard""",1)
 assert '收回前低' in src and '波动过滤' in src
 emit(n,old,src)
n='short.mjs';old=Path('peer',n).read_text('utf8')
src=old.replace("Array.from('ABFGD')","Array.from('ABGDMUS')").replace("'GD'.includes(v)","'GDMUS'.includes(v)")
src=src.replace("const tests=[],history=[];","""const tests=[],history=[],vols=[];
function burst(s,t){
 const vals=[];
 for(let j=0;j<25;j++){
  const stop=t-Q-j*H;
  const win=Array.from({length:12},(_,i)=>x[s].five.get(stop-H+5*M*i));
  if(!win.every(Boolean))return null;
  assert(win.at(-1)[0]+5*M===stop&&stop<=t-Q);
  vals.push((Math.max(...win.map(c=>c[2]))-Math.min(...win.map(c=>c[3])))/win[0][1]);
 }
 const cur=vals.shift();vals.sort((a,b)=>a-b);
 return [cur,(vals[11]+vals[12])/2];
}""").replace(' d.path=v;',""" d.path=v;d.burst=burst;
 d.logVol=(i,t,scale)=>vols.push({...ctx,n,id,signal:cn(i.bar),initial:cn(t),edge:i.edges.B,scale});""")
src=src.replace("const old=read('peer/'+(label.startsWith('y')?'':'out/')+label+'.json');","const old=read('peer/short/'+label+'.json');").replace("['A','B','A2','B2']","['A','B','A2','B2','D','D2','G','G2']")
src=src.replace("path='peer/short/'","path='reclaim/out/'").replace('const output={history,trials:', 'const output={vols,history,trials:')
assert 'reclaim/out/' in src and 'ABGDMUS' in src and 'GDMUS' in src
emit(n,old,src)
print('PASS baseline 3, copies and patches 6')
