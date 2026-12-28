from pathlib import Path
import re,sys,subprocess as sp
p=Path(__file__).resolve().parent;x=p.parent/'03-core';lab=Path(sys.argv[1]).resolve()
for file in ['shortBase.mjs','shortDouble.mjs']:
 s=(x/file).read_text(encoding='utf8').replace('initial:100','initial:50').replace('cash:100,eq:100,peak:100,low:100','cash:50,eq:50,peak:50,low:50').replace('let cash=100+net','let cash=50+net')
 (p/file).write_text(s,encoding='utf8')
s=(x/'run.mjs').read_text(encoding='utf8')
s=s.replace('firstLow:100','firstLow:50').replace('d.eq-100','d.eq-50')
s=re.sub(r'const runs=.*',"""const runs=['LGguard','LGstart'].flatMap(n=>[n,n+'2']);""",s)
s=s.replace('let pool=[];', 'let pool=[],cold=[];')
s=s.replace('const hist=pool.filter(', "const hist=(tag==='start'?cold:pool).filter(")
s=s.replace('refresh(lo,hi);const roll','refresh(lo,hi);cold=pool;refresh(Math.max(dt(label==="y23"?"2023-01-05":label==="y24"?"2024-01-01":"2025-01-01"),lo-32*DAY),hi);const roll')
s=s.replace("for(const batch of intervals)if(['carry','y23','y24','y25','y26','recent','early22','winter'].includes(batch[0]))", """if(label==='month')intervals.push(['last30',dt('2026-11-26'),dt('2026-12-26')]);
for(const batch of intervals)if(['month','last30'].includes(batch[0]))""")
(p/'month.mjs').write_text(s,encoding='utf8')
for g in (sys.argv[2:] or ['month','y24','y23']):
 sp.run(['node','--max-old-space-size=5500',str(p/'month.mjs'),'all','--'+g,'--'+dict(y23='jan',y24='janfeb').get(g,'fresh')],cwd=lab,check=True)
