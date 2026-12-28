from pathlib import Path
import sys,subprocess as sp
p=Path(__file__).resolve().parent
lab=Path(sys.argv[1]).resolve()
def edit(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
s=(p/'stage1.py').read_text(encoding='utf-8-sig')
s=s[:s.index('names=[')]+"names=['LGguard','LGpair','LGweak','LGcapstop','LGfail','LGlast','LGtail','LGmix','LGdelay','LGshield','LGflats','LGsnapback']\n"+s[s.index('def edit('):]
s=s.replace("['hold','guard','check','shield'].includes(d.tag)","true").replace("['day','guard','check','shield'].includes(tag)","true")
k=s.index(" (p/f).write_text")
s=s[:k]+''' y=edit(y,"const riskExit=stop*(1-dir*SL);","""// Solve for the stop trigger whose estimated all-in loss, prior to funding or gaps, is 7.5% of pre-entry equity.
 const anchor=stop;
 if(['capstop','tail','mix'].includes(d.tag)){
  const target=(q*entry+fee-.075*eq)/(q-Math.abs(q)*F)/(1-dir*SL);
  stop=dir>0?Math.max(stop,rounded(target,r.tick,true)):Math.min(stop,rounded(target,r.tick,false));
  const out=stop*(1-dir*SL);
  ok(q*(out-entry)-fee-Math.abs(q)*out*F>=-.075*eq-1e-7);
 }
 const riskExit=stop*(1-dir*SL);""")
 y=edit(y,"d.positions[s]={n,s,q,d:dir,entry,stop,initialStop:stop","d.positions[s]={n,s,q,d:dir,entry,stop,pre:eq,initialStop:stop")
 y=edit(y,"eqBefore:eq,margin,notional:N,reason:kind","eqBefore:eq,anchor,margin,notional:N,reason:kind")
 y=edit(y,"reason,proxy:!q.trade","reason,finalStop:p.stop,proxy:!q.trade")
 key="const minute=Math.floor(t/M)*M;"
 y=edit(y,key,key+"""
 const open=Object.values(d.positions),same=open.length===2&&open[0].d===open[1].d;
 if(same){
  const ref=open[1].pre;ok(open[1].since>=open[0].since);
  const levels=open.map(p=>fillExit(p,quotes[p.s].price).net);
  const combined=levels[0]+levels[1];
  const key=open.map(p=>p.n).join('-');
  const e=d.groups[key]??={key,first:open[1].since,last:t,ref,min:0,trigger:null,lowBound:0};
  e.last=t;e.min=Math.min(e.min,combined/ref);
  const adverse=open.reduce((sum,p)=>sum+fillExit(p,candles[p.s][p.d>0?3:2]).net,0);
  e.lowBound=Math.min(e.lowBound,adverse/ref);
  if(t>open[1].since&&['pair','tail','mix','weak'].includes(d.tag)&&combined<=-.10*ref){
    e.trigger=t;
    const affected=d.tag==='weak'?[open[levels[0]<=levels[1]?0:1]]:open;
    for(const a of affected)exit(d,a.s,t,'同向组合退出');
  }
 }
 """)
 key="const pierced=p.forced||last&&last[0]>=Math.max(p.since,p.changed||0)&&dir*(last[dir>0?3:2]-p.stop)<=0;"
 y=edit(y,key,"""const basis=d.tag==='last'?d.deals(s,t-M):last,proxy=d.tag==='last'?quotes[s].trade:px;
  const pierced=p.forced||basis&&basis[0]>=Math.max(p.since,p.changed||0)&&dir*(basis[dir>0?3:2]-p.stop)<=0;
  if(!p.protected&&['guard','last'].includes(d.tag)){
    const b=d.deals(s,t-M);
    if(!p.firstTrade&&(dir*(b[dir>0?3:2]-p.stop)<=0||dir*(quotes[s].trade-p.stop)<=0))p.firstTrade=dir*(b[dir>0?3:2]-p.stop)<=0?t-M:t;
    if(!p.firstMark&&(dir*(last[dir>0?3:2]-p.stop)<=0||dir*(px-p.stop)<=0))p.firstMark=dir*(last[dir>0?3:2]-p.stop)<=0?t-M:t;
  }
 """)
 y=edit(y,"finalStop:p.stop,proxy","finalStop:p.stop,firstTrade:p.firstTrade,firstMark:p.firstMark,proxy")
 key="if(pierced||dir*(px-p.stop)<=0)exit(d,s,t,p.protected?'移动保护':'止损');"
 y=edit(y,key,"""const newbar=(t-M)%(5*M)===0&&t-M-10*M>=p.since;
  const lost=newbar&&[1,6].every(j=>dir*(d.closedPrice(s,t-j*M)-p.edge)<=0);
  const trendtrade=p.kind==='breakout'||p.kind==='fast'||p.kind==='retest';
  if(pierced||dir*(proxy-p.stop)<=0)exit(d,s,t,p.protected?'移动保护':'止损');
  else if(['fail','mix','snapback'].includes(d.tag)&&trendtrade&&!p.protected&&lost&&dir*(px-p.edge)<=0&&fillExit(p,px).net<0&&
   (d.tag!=='snapback'||dir*(px/p.entry-1)<=-.5*p.dist))exit(d,s,t,'两次五分钟失守');
  else if(d.tag==='flats'&&same&&!p.protected&&dir*(px/p.entry-1)<=-.5*p.dist)exit(d,s,t,'同向半程止损');""")
 y=edit(y,"const trigger=(dir>0", "const trigger=(dir>0")
 if "d.tag==='delay'" not in y:
  y=edit(y,"const newbar=(t-M)", """if(d.tag==='delay'&&!p.protected&&(pierced||dir*(proxy-p.stop)<=0||p.due)){
    if(!p.due){p.due=t+M;continue}
    ok(t===p.due);exit(d,s,t,'止损延后一分钟');continue;
  }
  const newbar=(t-M)""")
''' +s[k:]
k=s.index('z=z[:z.index')
s=s[:k]+'''z=edit(z,'d.cancelled=[];','d.cancelled=[];d.groups={};')
z=edit(z,'obs:d.obs,cancelled:', 'obs:d.obs,groups:d.groups,cancelled:')
z=edit(z,'local.push({...meta,...extra,k,s:o.s,','local.push({...meta,...extra,seq:o.n,anchor:o.anchor,edge:o.edge,finalStop:z.finalStop,firstMark:z.firstMark,firstTrade:z.firstTrade,k,s:o.s,')
''' +s[k:]
(p/'generated.py').write_text(s,encoding='utf8')
sp.run([sys.executable,'-B','-X','utf8',str(p/'generated.py'),str(lab),*sys.argv[2:]],check=True)
