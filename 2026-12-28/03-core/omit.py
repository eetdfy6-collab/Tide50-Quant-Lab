# Diagnostic ablation only. Disable the auxiliary exit on one past event. Keep the underlying entry and the usual exit.
from pathlib import Path
import subprocess as sp,sys
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
z=(p/'brun.mjs').read_text(encoding='utf8')
z=z.replace("from './bshort","from './lshort").replace("const runs=Object.keys(scenario)","const runs=['guard','gap','thin']").replace("new URL('./b'+label+'.json',","new URL('./ablate.json',")
z=z.replace("if(['carry','y23','y24','y25','y26','recent','early22','winter'].includes(batch[0]))","if(batch[0]==='carry')")
for f in ['shortBase.mjs','shortDouble.mjs']:
 y=(p/('b'+f)).read_text(encoding='utf8');assert y.count('if(b.protected||b.since>t-M)')==1
 y=y.replace('if(b.protected||b.since>t-M)',"if((s==='ETHUSDT'&&t-M===Date.parse('2025-08-29T20:30:00+08:00'))||b.protected||b.since>t-M)")
 (p/('l'+f)).write_text(y,encoding='utf8')
(p/'abl.mjs').write_text(z,encoding='utf8')
sp.run(['node','--max-old-space-size=5500',str(p/'abl.mjs'),'all','--carry','--fresh'],cwd=lab,check=True)
