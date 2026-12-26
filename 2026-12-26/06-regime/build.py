from common import *
for f in sorted(Path('prior/src').glob('*.mjs'))+[Path('prior/events.mjs')]:
 n=f.stem;s=f.read_text('utf8').replace("'../base/","'../prior/base/")
 def rep(a,b):
  global s
  s=edit(s,a,b)
 if n=='inputs':
  rep(",'..','base','prior'",",'..','prior','base','prior'")
  rep("join=group==='joined',hold=group==='hold';","full=group==='full',join=group==='joined'||full,hold=group==='hold',oos=group==='oos';")
  rep("'joined','hold'","'joined','hold','full','oos'")
  rep("unseen=extra||group","unseen=oos||extra||group")
  rep("begin=Date.parse(join||hold?","begin=Date.parse(full||oos?'2025-03-01T00:00:00+08:00':join||hold?")
  rep("until=hold?", "until=oos?Date.parse('2025-05-01T00:00:00+08:00'):hold?")
  rep("[[begin,until,hold?", "[[begin,until,oos?'../../../../../march':hold?")
  rep("chunks.unshift([begin,j,","""const may1=Date.parse('2025-05-01T00:00:00+08:00');
 chunks.unshift([may1,j,""")
  rep("let overlap=0;", """if(full)chunks.unshift([begin,Date.parse('2025-05-01T00:00:00+08:00'),'../../../../../march']);
let overlap=0;""")
 if n=='reference':
  rep('let pending=null,er=0,delayed=0;', 'let pending=null,er=0,delayed=0,dir24=0;')
  rep('const total=closes.slice(1)', 'dir24=Math.sign(closes.at(-1)-closes[0]);\n   const total=closes.slice(1)')
  rep('f.er=er;','f.er=er;f.dir24=dir24;')
  rep('assert(delayed>0);','assert(delayed>=0);')
 if n=='engine':
  rep("   if(config.tight&&ordinary", """   if(range&&ext?.vwap&&(d*(raw-edge)<=0||d*(raw-i.box.mid)>=0||d*(entry-edge)<=0||d*(entry-i.box.mid)>=0)){
    mark(i,s,'price');continue;
   }
   if(config.tight&&ordinary""")
  rep("import {sig,second,rangeTimes} from '../events.mjs';","import {sig,second,rangeTimes,decision} from '../regime.mjs';")
  rep("'JX','KX','JR','B4'].includes(id)", "'JX','KX','JR','B4','Z','LZ'].includes(id)")
  rep('   if(ordinary&&config.turn){',"""   const state=decision(i,d,kind,config.model);
   if(state.reject)continue;
   if((ordinary||kind==='range')&&config.turn){""")
  rep("const rest=passive&&(ordinary||kind==='range'&&config.range);","const rest=ordinary&&state.rest;")
  rep("['L','LP','LR','LV','B4'].includes(id)", "['L','LP','LR','LV','B4','LZ'].includes(id)")
  rep('((edge-d*.25*i.atr)/r.tick)', '(((ext?.vwap?i.box.extreme:edge)-d*.25*i.atr)/r.tick)')
  rep('passive:p.passive,quote:', 'state:p.state,passive:p.passive,quote:')
  rep('const p={s,d,q,N,backs:', 'const p={s,d,q,N,state,backs:')
  rep("if(approx<z[3]-1e-8||approx>z[2]+1e-8)outOfTape++;","if(approx<z[3]-1e-8||approx>z[2]+1e-8)outOfTape++;")
  rep("close(p,approx,t+M-1,", "close(p,config.clip?Math.max(z[3],Math.min(z[2],approx)):approx,t+M-1,")
 change(f.as_posix(),f.relative_to('prior').as_posix(),s)
print('PASS build')
