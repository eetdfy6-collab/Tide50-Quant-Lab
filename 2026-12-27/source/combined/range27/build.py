from pathlib import Path
import hashlib,difflib,sys
d=Path('range27');(d/'out').mkdir(exist_ok=True)
def save(path,data):
 if '--write'in sys.argv and not path.exists():path.write_bytes(data)
 assert path.read_bytes()==data,path
def derive(name,h,fn):
 p=Path('fade')/name;raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==h
 a=raw.decode();b=fn(a);q=d/name
 save(q,b.encode());save(d/(name+'.patch'),''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),p.as_posix(),q.as_posix())).encode())
def sub(a,o,n):
 assert a.count(o)==1,o
 return a.replace(o,n)
def engine(a):
 a=sub(a," if(dir===1){\n  const status", """ if(kind==='range'){
  const b=i.box;
  if(dir*(px-edge)<=0||dir*(b.mid-px)<=0)return '离开半区';
  const far=dir>0?b.low-.25*i.atr:b.high+.25*i.atr;
  const structural=dir>0?Math.min(far,entry*.996):Math.max(far,entry*1.004);
  stop=rounded(structural,r.tick,dir>0);
  if(dir*(entry-stop)/entry>.012)return '止损太宽';
  const target=fillExit({d:dir,entry,q,fee,fund:0},b.mid).net;
  if(target<goal)return '中线空间不足';
  take=b.mid;
 }else if(dir===1){
  const status""")
 a=sub(a,';const take=rounded',';let take=rounded')
 a=sub(a," if(!d.pass(s,i.bar,t,dir,kind))"," if(kind!=='range'&&!d.pass(s,i.bar,t,dir,kind))")
 a=sub(a,"  const trigger=(dir>0", """  if(p.kind==='range'){
   if(pierced||dir*(px-p.stop)<=0)exit(d,s,t,'止损');
   else if(dir*(px-p.take)>=0&&fillExit(p,quotes[s].trade).net>=p.goal)exit(d,s,t,'主动止盈');
   else if(t-p.since>=6*H)exit(d,s,t,'震荡超时');
   continue;
  }
  const trigger=(dir>0""")
 a=sub(a," list=list.filter(s=>{"," if(d.rangeMode==='R')list=[];\n list=list.filter(s=>{")
 a=sub(a,"  if(offers.has(s)&&!d.positions[s]){","""  const box=d.box?.[s];
  if(box&&t===box.t+(d.rangeMode==='D'?2:1)*M){
   const use=box.range?['M','D','B','R'].includes(d.rangeMode):['N','B'].includes(d.rangeMode);
   if(use){
    const i={bar:box.t,close:box.close,box,atr:box.atr,code:{B:box.dir},type:{B:'range'},edges:{B:box.edge},start:{B:box.t}};
    const why=d.positions[s]?'持仓':offers.has(s)||d.queue[s]||d.deferred[s]?'趋势优先':enter(d,s,t,i,rules[s]);
    d.recordRange(box,t,why);
   }
  }
  if(offers.has(s)&&!d.positions[s]){""")
 return a
def driver(a):
 a=sub(a,"from './valid.mjs'","from '../fade/valid.mjs'")
 a=sub(a,"const runs=['U','L'].flatMap(w=>['','C','G'].flatMap(y=>[w+y,w+y+'2']));","""const runs=['LG','LGB','LGR','LGM','LGD','LGN'].flatMap(n=>[n,n+'2']);
const records=[],candidates=[];
function boxes(t,lo,g,roll){
 const out={};
 for(const s of pairs){
  const r=roll[s],b=x[s].m;
  if(t===lo)continue;
  let high=-Infinity,low=Infinity;
  for(let j=t-Q;j<t;j+=M){
   const k=b.get(j);high=Math.max(high,k[2]);low=Math.min(low,k[3]);
  }
  const open=b.get(t-Q)[1],close=b.get(t-M)[4],v={open,high,low,close};
  if(r.length===96){
   const H=Math.max(...r.map(y=>y.high)),L=Math.min(...r.map(y=>y.low)),mid=(H+L)/2;
   const dir=low<L&&high<=H&&L<close&&close<mid?1:high>H&&low>=L&&mid<close&&close<H?-1:0;
   if(dir){
    let dist=0,turn=0,prev=r[0].open;
    for(let k=3;k<96;k+=4){
     const u=r[k].close;dist+=Math.abs(u-prev);turn+=+((u>=mid)!==(prev>=mid));prev=u;
    }
    const er=dist?Math.abs(prev-r[0].open)/dist:0;
    const arr=r.slice(-14).concat([v]);let atr=0;
    for(let k=1;k<=14;k++)atr+=Math.max(arr[k].high,arr[k-1].close)-Math.min(arr[k].low,arr[k-1].close);
    const z={s,t,dir,edge:dir>0?L:H,mid,H,L,low,high,close,atr:atr/14,er,turn,range:er<=.25&&turn>=2};
    out[s]=z;candidates.push({g,...z,t:cn(t)});
   }
   r.shift();
  }
  r.push(v);
 }
 return out;
}""")
 a=sub(a," d.mode2=n.slice(1).replace('2','')||'O';",""" d.mode2='G';d.rangeMode=n.replace('2','').slice(2);
 d.recordRange=(z,t,why)=>records.push({g:ctx.g,n,s:z.s,signal:cn(z.t),at:cn(t),why});""")
 a=sub(a,' refresh(lo,hi);',' refresh(lo,hi);const roll=map(s=>[]);let box;')
 a=sub(a,"if(t%Q===0){plan=calculate","if(t%Q===0){box=boxes(t,lo,g,roll);plan=calculate")
 a=sub(a,'   if(!maybe&&!d.watch',"""   d.box=box;
   const testBox=d.rangeMode&&t%Q===(d.rangeMode==='D'?2:1)*M&&Object.keys(box).length;
   if(!testBox&&!maybe&&!d.watch""")
 a=sub(a,"for(const batch of intervals)trial(...batch);","for(const batch of intervals)if(['carry','y23','y24','y25','y26','recent','early22','winter'].includes(batch[0]))trial(...batch);")
 a=sub(a,"read('fade/out/'+label","read('fade/skip/'+label")
 a=sub(a,"for(const n of ['U','U2','L','L2'])","for(const n of ['LG','LG2'])")
 a=sub(a,"old[item].filter(i=>i.n===n)","old[item].filter(i=>i.n===n&&data.accounts.some(k=>k.g===i.g))")
 a=sub(a,'const output={observations,decisions,accounts:',"const output={candidates,records,rules,accounts:")
 a=sub(a,"path='fade/skip/'","path='range27/out/'")
 return a
derive('skip.mjs','72f4baccc15acf706662a0f559fe059bbffea2d6475e022a844f20c18e1fcef6',driver)
derive('shortBase.mjs','b3856c7aeddDA10ffabdd92db13ab364122734a108283989e5b11bd83e0ae971'.lower(),engine)
derive('shortDouble.mjs','f569393847d74ab6b6e431386870556c8aa1b3930c681bc872b965f3491d5961',engine)
print('PASS sources and patches 3')
