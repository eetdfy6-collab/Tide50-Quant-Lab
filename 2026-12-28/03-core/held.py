from pathlib import Path
import json,sys,subprocess as sp
p=Path(__file__).resolve().parent
lab=Path(sys.argv[1]).resolve()
s=(p/'boundary.py').read_text(encoding='utf-8-sig')
s=s.replace("u=dtm('2022-08-08');v=dtm('2022-08-31')","u=dtm('2022-08-31');v=dtm('2022-10-01')")
s=s.replace("a['fund']=sorted(","a['fund']=sorted(")
i=s.index("  assert [r[0]for r in a['fund']]")
s=s[:i]+"""  with zipfile.ZipFile(p/(s+'-USDT-SWAP-fundingrates-2022-09.zip'))as z:c=z.read(z.namelist()[0]).decode().splitlines()[1:]
  a['fund']+=sorted([[int(b),float(q)]for sym,q,b in map(lambda l:l.split(','),c)if u<=int(b)<=v and sym==s+'-USDT-SWAP'])
  with zipfile.ZipFile(p/(s+'-USDT-SWAP-fundingrates-2022-10.zip'))as z:c=z.read(z.namelist()[0]).decode().splitlines()[1:]
  a['fund']+=sorted([[int(b),float(q)]for sym,q,b in map(lambda l:l.split(','),c)if u<=int(b)<=v and sym==s+'-USDT-SWAP'])
"""+s[i:]
s=s.replace("(p/('extra'+s+'.json'))","(p/('new'+s+'.json'))")
s=s.replace("const end=dt('2022-08-31');","const mid=dt('2022-08-31'),end=dt('2022-10-01');")
s=s.replace(" for(let t=until;t<end;t+=M){",""" const tail=read(new URL('./new'+s.slice(0,3)+'.json',import.meta.url));
 assert(r.fund.at(-1)[0]===mid&&tail.fund[0][0]===mid);near(r.fund.at(-1)[1],tail.fund[0][1]);
 r.fund=r.fund.concat(tail.fund.slice(1));r.d=r.d.concat(tail.d);r.m=r.m.concat(tail.m);
 for(let t=until;t<end;t+=M){""")
s=s.replace("trial('external',until,end);","trial('external',until,mid);trial('new',mid,end);")
s='\n'.join(t for t in s.splitlines()if 'accounts=runs.filter'not in t)
s=s.replace("z=(p/'run.mjs')","z=(base/'run.mjs')").replace("(p/'external.mjs')","(base/'external.mjs')").replace("str(p/'external.mjs')","str(base/'external.mjs')")
s="from pathlib import Path\nbase=Path(__file__).resolve().parent\n"+s
(p/'held_gen.py').write_text(s,encoding='utf8')
sp.run([sys.executable,'-B','-X','utf8',str(p/'held_gen.py'),*sys.argv[1:]],check=True)
