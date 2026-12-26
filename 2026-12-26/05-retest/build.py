from common import *
assert sha(Path('附加实验.md').read_bytes())=='64ec7df989ec5e7c618b0773479979f2be4ac7273cf43ad6449df71f8840eae9'
for src in sorted(Path('base/src').glob('*.mjs'))+[Path('base/events.mjs')]:
 n=src.stem;target=src.relative_to('base')
 s=src.read_text('utf8').replace("'../prior/","'../base/prior/")
 def rep(a,b):
  global s
  s=replace(s,a,b)
 if n=='inputs':
  rep(",'..','prior'",",'..','base','prior'")
  rep("export const extra=", """export const group=process.argv[2],join=group==='joined',hold=group==='hold';
assert(['continuous','fresh','isolated','joined','hold'].includes(group));
export const extra=""")
  rep("process.argv.includes('--extra')","group==='fresh'")
  rep("process.argv.includes('--unseen')","group==='isolated'||hold")
  rep("begin=Date.parse(extra?", "begin=Date.parse(join||hold?'2025-05-01T00:00:00+08:00':extra?")
  rep("until=extra?", "until=hold?Date.parse('2025-07-01T00:00:00+08:00'):extra?")
  rep("extra?'../../../fresh'", "hold?'../../../../hold':extra?'../../../fresh'")
  rep("let overlap=0;", """if(join){
 const j=Date.parse('2025-07-01T00:00:00+08:00'),p=Date.parse('2025-09-01T00:00:00+08:00');
 chunks.unshift([begin,j,'../../../../hold'],[j,p,'../../../fresh'],[p,nov1,'../../hold']);
}
let overlap=0;""")
 if n=='engine':
  rep("want=pairs.filter(s=>ind[s].code[id]&&ind[s].start[id]>=lo);","want=pairs.filter(s=>ind[s].code[id]&&ind[s].start[id]>=lo&&!(config.withoutShort&&s==='BTCUSDT'&&ind[s].code[id]<0));")
  rep('const filled=new Set()',"""const passive=!!config.passive,placed=new Map();
 let outOfTape=0,makerOrders=0,skipped=0;
 const traderFee=(config.maker??2)/10000;
 const filled=new Set()""")
  rep('const px=wick?',"""const px=!wick&&p.passive&&p.time===t&&which===1?p.entry:wick?""")
  rep('second:p.second,quiet:', 'passive:p.passive,quote:p.quote,entryFee:p.fee,second:p.second,quiet:')
  rep('  for(const s of pairs){\n   if(!offers.has(s)',"""  const submitted=[];
  function commit(p){
   const {s,d}=p;
   if(pos.size&&[...pos.values()].some(v=>v.d===d))collisions++;
   if(id==='H')filled.add(s+'/'+p.origin);
   pos.set(s,p);cash-=p.fee;used[s]=p.signal;
  }
  for(const s of pairs){
   if(!offers.has(s)""")
  rep("   if(config.withoutShort&&s==='BTCUSDT'&&d<0)continue;", """   const ordinary=!['range','wait'].includes(i.type[id]),kind=i.type[id],edge=i.edges[id];
   if(config.withoutShort&&s==='BTCUSDT'&&d<0||config.noEth&&s==='ETHUSDT'&&d<0||config.noFast&&kind==='fast')continue;
   if(ordinary&&config.turn){
    const b=x[s].m.get(t-M);
    if(d*(b[4]-b[1])<=0)continue;
   }
   const rest=passive&&(ordinary||kind==='range'&&config.range);
   const round=d>0?Math.floor:Math.ceil;
   const quote=rest?round((ordinary?i.close*(1-d*.0022):edge+d*.25*i.atr)/r.tick)*r.tick:0;
   if(rest&&d*(raw-quote)<r.tick-1e-7){skipped++;continue}
   if(rest&&(Math.abs(quote/i.close-1)>.005||(['breakout','fast','range'].includes(kind)&&d*(quote-edge)<=0)))continue;
   if(rest&&kind==='range'&&d*(quote-i.box.mid)>=0)continue;""")
  rep("if((['L','LP','LR','LV','B4']", "if(!rest&&(['L','LP','LR','LV','B4']")
  rep("   const kind=i.type[id],edge=i.edges[id];\n","")
  rep("   const entry=raw*(1+d*sl),[eq,,gross]=balance(t,1);", """   const entry=rest?quote:raw*(1+d*sl),[eq,,gross]=balance(t,1),openFee=rest?traderFee:fee;
   if(config.tight&&ordinary&&d*(entry*(1+d*openFee)/i.close-1)>-.0022)continue;""")
  rep('eq-gross/lev<N/lev+N*fee','eq-gross/lev<N/lev+N*openFee')
  rep('expected=q*(exit-entry)-(N+Math.abs(q)*exit)*fee;', 'expected=rest?q*(exit-entry)-N*openFee-Math.abs(q)*exit*fee:q*(exit-entry)-(N+Math.abs(q)*exit)*fee;')
  rep("    mark(i,s,'opened');","    if(!rest)mark(i,s,'opened');")
  rep("time:t,entry,raw,stop,", "time:t,entry,raw:rest?entry:raw,quote:raw,passive:rest,stop,")
  rep('m0:px,fee:N*fee', 'm0:px,fee:N*openFee')
  rep("""   if(pos.size&&[...pos.values()].some(v=>v.d===p.d))collisions++;
   if(id==='H')filled.add(s+'/'+p.origin);pos.set(s,p);cash-=p.fee;used[s]=i.bar;
  }""","""   if(rest)submitted.push([p,i,r]);else commit(p);
  }
  // Every simultaneous proposal was sized before looking at either candle's extrema.
  for(const [p,i,r] of submitted){
   const {s,d,entry}=p, print=x[s].tick.get(t),key=s+'/'+p.signal;
   let attempt=placed.get(key);
   if(!attempt){
    attempt={s,d,kind:p.kind,signal:p.signal,first:t,limit:entry,tries:0,fill:null,maxPen:-Infinity};
    placed.set(key,attempt);
   }
   assert(attempt.fill===null&&attempt.limit===entry&&t>=p.signal+delay*M);
   makerOrders++;attempt.tries++;attempt.last=t;
   const through=d*(entry-print[d>0?3:2]);
   attempt.maxPen=Math.max(attempt.maxPen,through/entry*10000);
   const hurdle=config.rule==='touch'?0:config.rule==='strict'?Math.max(r.tick,.0005*entry):r.tick;
   if(print[5]<=0||through+1e-8<hurdle)continue;
   attempt.fill=t;p.other=pos.size;
   if(p.range)mark(i,s,'opened');
   commit(p);
  }""")
  rep('     close(p,approx,',"""     if(approx<z[3]-1e-8||approx>z[2]+1e-8)outOfTape++;
     close(p,approx,""")
  rep(" return {stat,trades,dayEq,counts};", """ return {stat,trades,dayEq,counts,placed,outOfTape,makerOrders,skipped};""")
 change(src.as_posix(),target.as_posix(),s)
print('PASS derived source')
