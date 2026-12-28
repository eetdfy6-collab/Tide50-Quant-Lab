from pathlib import Path
import subprocess,sys,re
p=Path(__file__).resolve().parent
def one(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b)
for cost in [1,2,3]:
 src=(p/'ashortBase.mjs').read_text(encoding='utf8')
 src=one(src,"d.tag==='triple'?3:d.tag==='quad'?4:2","({guard:2,half:2.5,triple:3,plus:3.5,quad:4})[d.tag]")
 src=one(src,"F=.0005,SL=.0006",f"F=.0005*{cost},SL=.0006*{cost}")
 if cost>1:src=one(src,"const delta=-entry.q*rate*price;",f"const delta=-Math.abs(entry.q*rate*price)*{cost};")
 (p/f'fees{cost}.mjs').write_text(src,encoding='utf8')
for tag in sys.argv[2:]or ['nov','y23','y24','month']:
 z=(p/('nov.mjs'if tag=='nov'else 'amonth.mjs')).read_text(encoding='utf8')
 z=one(z,"import * as standard from './ashortBase.mjs';","import * as standard from './fees1.mjs';")
 z=one(z,"import * as stress from './ashortDouble.mjs';","import * as stress from './fees2.mjs';import * as worst from './fees3.mjs';")
 z=one(z,"e=n.endsWith('2')?stress:standard","e=n.endsWith('3')?worst:n.endsWith('2')?stress:standard")
 z=z.replace('replace(/2$/','replace(/[23]$/')
 z=one(z,'u-o.q*r*x[o.s].m.get(t-M)[4]','u-(e===standard?o.q*r:Math.abs(o.q*r)*(e===stress?2:3))*x[o.s].m.get(t-M)[4]')
 keys=['LGguard','LGtriple']if tag=='nov'else['LGguard','LGhalf','LGtriple','LGplus','LGquad']
 z=re.sub('const runs=.*',"const runs="+str(keys)+".flatMap(n=>[n,n+'2',n+'3']);",z)
 z=one(z,"new URL('./nov.json'," if tag=='nov'else "new URL('./a'+label+'.json',",f"new URL('./risk{tag}.json',")
 base=p/('test'+tag+'.mjs');base.write_text(z,encoding='utf8')
 subprocess.run(['node','--max-old-space-size=5500',str(base),'all','--'+('winter'if tag=='nov'else tag),'--'+dict(y23='jan',y24='janfeb',nov='winter').get(tag,'fresh')],cwd=sys.argv[1],check=True)
