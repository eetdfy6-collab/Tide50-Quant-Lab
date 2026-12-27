from build import *
for name in ['ageBase.mjs','ageDouble.mjs']:
 a=Path('waves/'+name).read_text('utf8')
 k="  else if(t-p.since>=12*H)exit(d,s,t,'持仓超时');"
 b=a.replace(k,k+"""
  else if(s==='BTCUSDT'&&dir===1&&p.kind==='tap'&&['R','S'].includes(d.arm)){
    const elapsed=t-p.since;
    if(elapsed===H)p.negative60=fillExit(p,quotes[s].trade).net<0;
    if(elapsed===H+M&&p.negative60&&fillExit(p,quotes[s].trade).net<0)exit(d,s,t,'一小时亏损复核');
  }""")
 assert a!=b
 copy('waves/'+name,name,a,b)
a=Path('flow/sim.mjs').read_text('utf8')
b=a.replace('../waves/age','./age').replace("micro?'DEOFABTK':'DHEJGCVW'","'EVRS'").replace(" let buy=null;"," arms+='R'+(arms.includes('V')?'S':'');\n let buy=null;")
b=b.replace("if(label!=='early'){","{").replace("read('waves/out/'+label", "read('flow/out/'+label").replace("'DHE'.includes(n[0])","'EV'.includes(n[0])").replace("path=micro?'flow/micro.json':'flow/out/'","path='flow/exits/'")
(d/'exits').mkdir(exist_ok=True)
copy('flow/sim.mjs','exit.mjs',a,b)
print('PASS exit build')
