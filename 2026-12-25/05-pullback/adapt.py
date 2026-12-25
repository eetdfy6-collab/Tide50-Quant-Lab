from pathlib import Path
import difflib,os,hashlib,sys
os.chdir(Path(__file__).parent)
def check(f,t):
 p=Path(f);b=t.encode('utf8')
 if '--save' in sys.argv and not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b
 print('PASS',f,len(b),hashlib.sha256(b).hexdigest()[:16])
original=Path('frozen/engine.mjs').read_text(encoding='utf8')
src=original
def change(a,b):
 global src
 assert src.count(a)==1,a
 src=src.replace(a,b)
change("from './inputs.mjs'","from './frozen/inputs.mjs'")
change("from './core/candidate.mjs'","from './frozen/core/candidate.mjs'")
change("from './signals.mjs'","from './rules.mjs'")
change('delay=1){','delay=1,config={}){')
change(' const base=true;',""" const {ladder=false,risk=0}=config;
 const base=true;""")
change('entry:p.entry,exit:r.exit','target:p.lock||0,entry:p.entry,exit:r.exit')
change("  if(why==='TP')", "  if(why==='TP'||why==='LOCK')") 
change("    if(d*(m-p.stop)<=0)close", """    // Never backfill a missed threshold. Any overshoot below the goal is labelled separately.
    if(ladder && n>=6) p.lock=Math.max(p.lock||0,n>=20?15:n>=10?7:4);
    if(d*(m-p.stop)<=0)close""")
change("    else if(d*(m-p.take)>=0&&n>=p.goal)close", """    else if(p.lock&&n<=p.lock)close(p,raw,t,n>=p.goal?'LOCK':'UNDER');
    else if(!p.lock&&d*(m-p.take)>=0&&n>=p.goal)close""")
change('   const budget=.05*eq*lev;',"""   let budget=.05*eq*lev;
   if(risk>0){
    const occupied=[...pos.values()].filter(z=>z.d===d).reduce((n,z)=>n+z.N*(z.dist+.0022),0);
    const freeRisk=Math.max(0,Math.min(eq*risk,eq*risk*1.5-occupied));
    budget=Math.min(budget,freeRisk/(dist+.0022));
   }""")
change("targets=trades.filter(p=>p.why==='TP')","targets=trades.filter(p=>p.why==='TP'||p.why==='LOCK')")
check('model.mjs',src)
check('model.diff',''.join(difflib.unified_diff(original.splitlines(True),src.splitlines(True),'frozen/engine.mjs','model.mjs')))
