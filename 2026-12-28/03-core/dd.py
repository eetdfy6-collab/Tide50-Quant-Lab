from pathlib import Path
import sys,subprocess as sp
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
s=(p/'omit.py').read_text(encoding='utf-8-sig')
s=s.replace("ablate.json","underwater.json").replace("abl.mjs","uw.mjs").replace("from './lshort","from './ushort").replace("('l'+f)","('u'+f)")
a=s.index(" y=y.replace(");b=s.index(" (p/('u'+f)",a)
s=s[:a]+''' y=y.replace("d.dd=Math.max(d.dd,1-eq/d.peak);","""if(!d.obs.peak||eq>=d.peak)d.obs.peak={t,eq,positions:Object.values(d.positions).map(o=>o.n)};
 if(1-eq/d.peak>d.dd)d.obs.trough={peak:d.obs.peak,t,eq,positions:Object.values(d.positions).map(o=>o.n),closed:d.closed};
 d.dd=Math.max(d.dd,1-eq/d.peak);""")
''' +s[b:]
(p/'dd_gen.py').write_text(s,encoding='utf8')
sp.run([sys.executable,'-B','-X','utf8',str(p/'dd_gen.py'),str(lab)],check=True)
