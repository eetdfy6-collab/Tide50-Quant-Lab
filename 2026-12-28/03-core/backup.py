from pathlib import Path
import sys,subprocess as sp,json,re
p=Path(__file__).resolve().parent;lab=Path(sys.argv[1]).resolve()
def edit(z,a,b):
 assert z.count(a)==1,(a,z.count(a));return z.replace(a,b)
for f in ['shortBase.mjs','shortDouble.mjs']:
 y=(p/f).read_text(encoding='utf8')
 y=edit(y,'finalStop:p.stop,','aux:p.aux,finalStop:p.stop,')
 key='d.quotes=quotes;\n for(const r of rates)'
 y=edit(y,key,"""// Execute only after the crossing and specified delay. Intra-minute stop has priority over the next scheduled minute.
 if(d.aux){
  const close=[];
  for(const [s,b] of Object.entries(d.positions)){
   if(b.protected||b.since>t-M)continue;
   const tape=d.deals(s,t-M),level=b.stop*(1-b.d*d.aux[0]);
   if(b.d*(tape[b.d>0?3:2]-level)>0)continue;
   const all=d.raw[s+'_'+(t-M)];ok(all&&all.match,'missing or unverified '+s+' '+(t-M));
   const first=all.rows.find(v=>b.d*(v[2]-level)<=0);
   ok(first&&first[0]>=b.since&&first[0]<t);
   let needed=Math.abs(b.q)/d.unit(s),remain=needed,cost=0,at=null;
   for(const [tm,id,price,num,side] of all.rows){
    if(tm<first[0]+d.aux[1]||side!==-b.d)continue;
    const size=Math.min(num,remain);cost+=size*price;remain-=size;at=tm;
    if(remain<1e-8)break;
   }
   if(remain>=1e-8){d.unfilled.push({s,t,first:first[0],level,remain});continue;}
   ok(at<t&&at>=first[0]+d.aux[1]);
   close.push({s,at,raw:cost/needed,touch:first[0],level,needed});
  }
  for(const tr of close.sort((a,b)=>a.at-b.at)){
   d.quotes={...d.quotes,[tr.s]:{...d.quotes[tr.s],trade:tr.raw}};
   d.positions[tr.s].aux=tr;
   exit(d,tr.s,tr.at,'成交价备用退出');
  }
 }
 d.quotes=quotes;
 for(const r of rates)""")
 (p/('b'+f)).write_text(y,encoding='utf8')
for file in ['run','external']:
 z=(p/(file+'.mjs')).read_text(encoding='utf8').replace("from './short","from './bshort")
 z=re.sub(r'const runs=.*',"""const scenario={guard:null,gap:[.005,1000],fastgap:[.005,100],slowgap:[.005,5000],thin:[.0025,1000],fastthin:[.0025,100],slowthin:[.0025,5000]};
 const rawTape=read(new URL('./backup.json',import.meta.url));
 const runs=Object.keys(scenario).flatMap(s=>['LG'+s,'LG'+s+'2']);""",z)
 z=edit(z,"d.groups={};","d.groups={};d.raw=rawTape;d.aux=scenario[d.tag];d.unfilled=[];")
 z=edit(z,"groups:d.groups,","groups:d.groups,unfilled:d.unfilled,")
 z=edit(z,'exitRaw=z.t===hi?', 'exitRaw=z.aux?z.aux.raw:z.t===hi?')
 z=edit(z,'seq:o.n,anchor:', 'aux:z.aux,seq:o.n,anchor:')
 z=z.replace("new URL('./'+label+'.json',","new URL('./b'+label+'.json',").replace("new URL('./external.json',","new URL('./bexternal.json',")
 (p/('b'+file+'.mjs')).write_text(z,encoding='utf8')
for tag in sys.argv[2:]or ['carry','y23','y24','winter','external']:
 sp.run(['node','--max-old-space-size=5500',str(p/('bexternal.mjs'if tag=='external'else'brun.mjs')),'all','--'+('winter'if tag=='external'else tag),'--'+dict(y23='jan',y24='janfeb',winter='winter',external='winter').get(tag,'fresh')],cwd=lab,check=True)
