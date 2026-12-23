import {map,market,signals,feat,read,write,assert,H,M,FIVE,DAY,after,rules,pairs,E} from './common.mjs';
import {sizing,check} from './src/engine.mjs';
const d=read('snapshot.json').state;
check(d,d.last);const x=map(s=>market(s,true)),audit=[],book={},checks={};
for(const s of pairs){
 const q=x[s];let dif=[];
 for(const [t,[_,a,b]] of q.flow)if(q.v.has(t))dif.push(Math.abs((a+b)/q.v.get(t)[5]-1));
 checks[s]=[dif.length,Math.max(...dif),q.oi.size,q.f.length]
}
for(const [k,a] of Object.entries(d.accounts)){
 const stack={};let high=0,id=0;
 for(const [idx,row] of a.ledger.entries()){
  const [t,s,action,q,fill,fee,fund,net,why]=row,dir=Math.sign(q),b=x[s],sym=s.slice(0,-4);
  if(net==null){
   assert(!stack[s]);const key=k==='base'?'base':t>=d.fastPolicy.since?'edge':'old',span=k==='base'?3*FIVE:FIVE;
   const bar=Math.floor(t/span)*span,sg=signals(b,bar)[key],feat0=feat(b,sg,dir),rr=rules[s],mark=fill/(1+.0006*dir);
   const sl=sizing(k,50,mark,sg,rr)[1],tick=rr.tick,rs=(p,u)=>(u?Math.ceil(p/tick-1e-8):Math.floor(p/tick+1e-8))*tick;
   const stop=rs(fill*(1-dir*sl),dir>0),take=rs(fill*(1+dir*2*sl),dir<0);
   const flow=Array.from({length:span/FIVE},(_,j)=>b.flow.get(bar-(j+1)*FIVE));
   const delta=flow.every(Boolean)?flow.reduce((n,r)=>n+r[2]-r[1],0)/flow.reduce((n,r)=>n+r[1]+r[2],0):null;
   const oi1=b.oi.get(bar-FIVE),oi0=b.oi.get(bar-FIVE-span),oi=oi1&&oi0?100*(oi1[1]/oi0[1]-1):null;
   const premium=10000*(b.v.get(bar-FIVE)[4]/b.index.get(bar-FIVE)[4]-1);
   const held=Object.values(stack).filter(o=>o.dir===dir).length;
   const rowid=(k==='base'?'B':'S')+String(++id).padStart(2,'0');
   const amount=Math.abs(fill*q),stepError=Math.abs(q/rr.step-Math.round(q/rr.step))>1e-7;
   const quality=sg.side!==dir?'不符':feat0.dist>1||held>=2||feat0.trend*dir<0?'低优先':feat0.vr>=1.5&&(key==='old'||feat0.touch)?'强候选':'一般';
   const shift=dir*(mark/sg.close-1)*1e4;
   const first=b.m.get(Math.floor(t/M)*M);
   stack[s]={id:rowid,k,key,sym,dir,t,bar,entry:fill,mark,q,amount,fee,sl,stop,take,delta,oi,premium,held,stepError,quality,shift,signal:sg.side,fit:mark>=first[3]-1e-7&&mark<=first[2]+1e-7,...feat0};
   high=Math.max(high,Object.keys(stack).length);
  }else{
   const o=stack[s];assert(o&&q===o.q);delete stack[s];
   const out=fill/(1-.0006*dir),gross=(out-o.mark)*q,slip=gross-(fill-o.entry)*q,fees=fee+o.fee;
   assert(Math.abs(gross-slip-fees+fund-net)<1e-7);
   const from=Math.floor(o.t/M)*M+M,to=Math.floor(t/M)*M;
   const path=after(b,from,dir,o.mark,Math.round((to-from)/M)),next=after(b,to+M,dir,out,60),n30=after(b,to+M,dir,out,30);
   const crossed=next?(dir===1?next.hi>=o.entry:next.lo<=o.entry):null;
   const crossedTP=next?(dir===1?next.hi>=o.take:next.lo<=o.take):null;
   const first15=after(b,from,dir,o.mark,15),pay=b.f.filter(([tt])=>tt>o.t&&tt<=t);
   const fundRecon=pay.reduce((n,[tt,rate])=>n-q*rate*b.hour.get(tt-H)[4],0);
   const outbar=b.m.get(to),fitout=out>=outbar[3]-1e-7&&out<=outbar[2]+1e-7;
   const span=k==='base'?3*FIVE:FIVE;
   let failure=null;
   for(let j=o.bar+span;j<=t;j+=span)if((b.five.get(j-FIVE)[4]-o.edge)*dir<=0){failure=j;break}
   const rec={...o,xt:t,exit:fill,out,why,net,gross,slip,fees,fund,pay:pay.length,fundRecon,fitout,mins:(t-o.t)/M,path,next,n30,crossed,crossedTP,first15,failure};
   audit.push(rec);
  }
 }
 const z=audit.filter(o=>o.k===k);const sum=f=>z.reduce((n,r)=>n+r[f],0);
 assert(!Object.keys(stack).length&&z.length===a.closed&&Math.abs(sum('net')+50-a.eq)<1e-7);
 book[k]={n:z.length,high,eq:a.eq,wins:a.wins,dd:a.dd,gross:sum('gross'),slip:sum('slip'),fees:sum('fees'),fund:sum('fund'),net:sum('net'),positive:z.reduce((n,v)=>n+Math.max(0,v.gross),0)}
}
audit.sort((a,b)=>a.id.localeCompare(b.id));
write('audit.json',{audit,book,checks,rules});
console.log(book,checks);for(const o of audit)console.log(o.id,o.sym,o.why,o.signal===o.dir,o.fit,o.fitout,o.quality,...[o.gross,o.net,o.dist,o.vr,o.delta,o.oi,o.path.fav,o.path.adv,o.next?.end,o.fund-o.fundRecon].map(v=>v?.toFixed(3)),o.crossed,o.crossedTP);
