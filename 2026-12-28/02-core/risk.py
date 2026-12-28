from pathlib import Path
import subprocess as sp,sys
p=Path(__file__).resolve().parent
s=(p/'engine.py').read_text(encoding='utf8')
s=s[:s.index('names=[')]+"names=['LG','LGguard','LGten','LGtotal','LGlocked']\n"+s[s.index('def edit('):]
s=s.replace("'guard','check','shield'","'guard','check','shield','ten','total','locked'")
s=s.replace("if(d.tag==='cap'", """if(['ten','total','locked'].includes(d.tag)){
  const tail=fee+Math.abs(q)*riskExit*F-q*(riskExit-entry);
  let full=tail;
  for(const b of Object.values(d.positions)){
   const left=b.stop*(1-b.d*SL);
   full+=Math.max(0,b.q*(d.quotes[b.s].price-left)+Math.abs(b.q)*left*F);
  }
  if(d.tag==='locked'&&Object.values(d.positions).some(b=>b.d===dir&&!b.protected)){d.used[s]=i.bar;return '同方向旧仓未保护';}
  if((d.tag==='total'?full:tail)>.10*eq){d.used[s]=i.bar;return '权益风险超过百分之十';}
 }
 if(d.tag==='cap'""")
k=s.index("z=z[:z.index")
s=s[:k]+'''z=edit(z,'const intervals=[];', 'const intervals=[],supply=[];')
z=edit(z,'const extras={};',"""if(ctx.g==='carry')for(const s of pairs){
 const a=orig[s];if(a.code.B)supply.push({s,dir:a.code.B,kind:a.type.B,signal:cn(t),upper:cn(t+59*M),active:!(a.code.B>0&&['breakout','fast'].includes(a.type.B))});
}
 const extras={};""")

''' +s[k:]
s=s.replace('accounts:data.accounts,trades:data.trades','accounts:data.accounts,trades:data.trades,supply')
dir=p/'risk';dir.mkdir(exist_ok=True)
(dir/'engine_more.py').write_text(s,encoding='utf8')
sp.run([sys.executable,'-B','-X','utf8',str(dir/'engine_more.py'),sys.argv[1]],check=True)

