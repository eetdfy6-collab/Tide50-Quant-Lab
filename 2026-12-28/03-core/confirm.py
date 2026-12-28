from pathlib import Path
import json,sys,subprocess as sp,re
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
for file in ['shortBase.mjs','shortDouble.mjs']:
 y=(p/file).read_text(encoding='utf8')
 old='d.status[s]=enter(d,s,t,a,rules[s]);'
 assert y.count(old)==1
 y=y.replace(old,"""if(s==='ETHUSDT'&&a.type.B==='breakout'&&a.code.B===-1){
      if(d.tag==='btcfast'||d.tag==='btchour'){
       const span=d.tag==='btcfast'?15:60;
       if(d.closedPrice('BTCUSDT',a.bar)>=d.closedPrice('BTCUSDT',a.bar-span*M)){d.used[s]=a.bar;continue;}
      }
      if(d.tag==='waitbar'||d.tag==='holdbar'){
       ok(!d.confirm);d.used[s]=a.bar;d.confirm={s,a,due:a.bar+6*M};continue;
      }
     }
     """+old)
 old='if(offers.has(s)&&!d.positions[s]){'
 assert y.count(old)==1
 y=y.replace(old,"""if(d.confirm?.s===s&&d.confirm.due===t){
    const {a}=d.confirm;delete d.confirm;
    ok(!offers.has(s)&&a.bar+6*M===t&&a.code.B===-1);
    if(!d.positions[s]&&(d.tag==='waitbar'||d.closedPrice(s,t-M)<a.edges.B))
       d.status[s]=enter(d,s,t,a,rules[s]);
   }
   """+old)
 (p/('c'+file)).write_text(y,encoding='utf8')
for file in ['run','external']:
 z=(p/(file+'.mjs')).read_text(encoding='utf8').replace("from './short","from './cshort")
 z=re.sub(r'const runs=.*',"""const runs=['LGguard','LGbtcfast','LGbtchour','LGwaitbar','LGholdbar'].flatMap(n=>[n,n+'2']);""",z)
 z=z.replace('if(!testBox&&!maybe&&!d.watch','if(!testBox&&!maybe&&!d.confirm&&!d.watch')
 z=z.replace("new URL('./'+label+'.json',","new URL('./c'+label+'.json',").replace("new URL('./external.json',","new URL('./cexternal.json',")
 (p/('c'+file+'.mjs')).write_text(z,encoding='utf8')
for tag in sys.argv[2:]or ['carry','y23','y24','winter','external']:
 sp.run(['node','--max-old-space-size=5500',str(p/('cexternal.mjs'if tag=='external'else'crun.mjs')),'all','--'+('winter'if tag=='external'else tag),'--'+dict(y23='jan',y24='janfeb',winter='winter',external='winter').get(tag,'fresh')],cwd=lab,check=True)
