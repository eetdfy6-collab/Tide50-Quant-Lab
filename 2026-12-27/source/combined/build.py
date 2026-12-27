from pathlib import Path
import hashlib,difflib,os,sys
os.chdir(Path(__file__).resolve().parent)
src=Path('../new-chat-9/limit')
if not __debug__:raise RuntimeError()
def put(name,b):
 p=Path(name);p.parent.mkdir(exist_ok=True,parents=True)
 if not p.exists() or ('--generate' in sys.argv and 'strength' in name):p.write_bytes(b)
 assert p.read_bytes()==b,p
if src.exists() and not Path('base.sha256').exists():
 lines=[]
 for line in (src/'SHA256SUMS').read_text('utf8').splitlines():
  h,n=line.split('  ',1)
  if not n.endswith('/protocol.md') and (n.startswith(('results/','audit/','ref/','runs/delay_')) or n.endswith(('.patch','.md','.py','.html')) or 'delayengine' in n or n=='delay.mjs'):continue
  b=(src/n).read_bytes();assert hashlib.sha256(b).hexdigest()==h;put(n,b);lines.append(line)
 put('base.sha256',('\n'.join(lines)+'\n').encode())
for line in Path('base.sha256').read_text('utf8').splitlines():
 h,n=line.split('  ',1);assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h
def change(path,changes):
 a=b=Path(path).read_text('utf8')
 for k,v in changes:
  assert b.count(k)==1,k
  b=b.replace(k,v)
 new=path.replace('limit','strength')
 put(new,b.encode());put(new+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),path,new)).encode())
for folder in ('reference','A2'):
 change(folder+'/limitengine.mjs',[
 ("if(v==='Y')return enter","if('YCVXNG'.includes(v))return enter"),
 ("const floor=d.variant==='L'?edge:a.extreme;","const floor=d.variant==='N'?(edge+a.extreme)/2:a.extreme;"),
 ("if(('LYZ'+pendingSet).includes(d.variant)&&a.type.B==='retest'&&a.origin==='fast'){","""const bypass=d.variant==='C'?a.power&&a.dry:d.variant==='V'?a.dry:d.variant==='X'?a.power:false;
   if(!bypass&&'YCVXNG'.includes(d.variant)&&a.type.B==='retest'&&a.origin==='fast'){""")])
change('lab/src/limitinput.mjs',[
 ("const march24=process.argv","const janfeb=process.argv.includes('--janfeb'),march24=janfeb||process.argv"),
 ("begin=march24?","begin=janfeb?Date.parse('2024-01-01T00:00:00+08:00'):march24?"),
 ("until=march24?","until=janfeb?Date.parse('2024-03-01T00:00:00+08:00'):march24?"),
 ("path.resolve(march24?", "path.resolve(janfeb?'janfeb':march24?")])
change('limit.mjs',[
 ("&&(v!=='C'||extra.origin==='fast')",""),
 ("./lab/src/limitinput.mjs","./lab/src/strengthinput.mjs"),
 ("const label=['march24'", "const label=['janfeb','march24'"),
 ('./reference/limitengine.mjs','./reference/strengthengine.mjs'),('./A2/limitengine.mjs','./A2/strengthengine.mjs'),
 ("['A','F','Y','Z','P','S','B','D','T','W','H']","['A','F','Y','C','X','V','N','G']"),
 ('const data={orders:', 'const data={features:[],orders:'),
 ('i.extreme=last[d>0?2:3];',"""i.extreme=last[d>0?2:3];
   const origRow=plans[s].rows.findIndex(r=>r[0]+Q===from),rows=plans[s].rows;
   assert(origRow>=14&&origRow<31);
   const first=rows[origRow],atr0=rows.slice(origRow-13,origRow+1).reduce((u,r,j)=>u+Math.max(r[2],rows[origRow-14+j][4])-Math.min(r[3],rows[origRow-14+j][4]),0)/14;
   const size=at=>[1,2,3].reduce((u,j)=>u+x[s].v.get(at-j*5*M)[5],0);
   const impulse=d*(first[4]-edge)/atr0,stay=(last[4]-edge)/(first[4]-edge),volume=size(t)/size(from);
   assert(impulse>=.25-1e-8&&stay>0&&Number.isFinite(volume)&&last[0]+Q===t);
   i.power=impulse>=.5&&stay>=.5;i.dry=volume<=.5;
   data.features.push({...ctx,s,d,from:cn(from),signal:cn(t),edge,first:first[4],atr0,close:last[4],extreme:i.extreme,impulse,stay,volume,power:i.power,dry:i.dry});"""),
 ('item={...ctx,k,s,d,signal:cn(t),C:', 'item={...ctx,k,s,d,signal:cn(t),C:'),
 ('i.room=item.room;i.clear=item.clear;', 'i.room=item.room;i.clear=item.clear;i.advance=item.advance;'),
 ('function select(v,orig,quotes){',"""function select(v,orig,quotes){
 if(v==='G')return map(s=>{const i=orig[s];return direct(s,i)&&i.advance<.5?{...i,code:{}}:i;});"""),
 ("if(!['april24','march24'].includes(label)){","if(label!=='janfeb'){"),
 ("const old=read('ref/'+label+'.json');","const old=read('runs/'+label+'.json');"),
 ('  assert.deepEqual(data.delayed.filter(test),old.delayed.filter(test));',''),
 ('const output={accounts:',"assert(!data.orders.length);const output={features:data.features,gates:data.gates,delayed:data.delayed,accounts:"),
 ("path='runs/'+label","path='out/'+label")])
Path('out').mkdir(exist_ok=True)
print('PASS frozen base and 4 research diffs')
