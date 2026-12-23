import {map,market,signals,feat,read,write,assert,H,M,FIVE,DAY,after,rules,pairs,end,fs} from './common.mjs';
import * as one from './src/research1.mjs';
import * as two from './src/research2.mjs';
import * as src from './src/engine.mjs';
import {createPaper} from './src/okx.mjs';
const csv=[],events=[],equity=[],rawTrades=[];
const x=map(s=>market(s,false));
const keys=['old','edge','base'],variants=['ref','wait','vol','rate','cap','near','invalid','wide','target','delta','oi','control'];
const iso=t=>new Date(t+8*H).toISOString().slice(0,16);
for(const s of pairs){
 const a=x[s];console.log(s,a.m.size,a.v.size,a.f.length,a.oih.size,a.flowh.size);
 for(let j=end-45*DAY-3*H;j<end;j+=H){assert(a.oih.has(j)&&a.flowh.has(j),'no hour '+s+iso(j))}
}
function features(b,i){
 const f=feat(b,i),h=Math.floor(i.bar/H)*H-2*H;
 if(!b.flowh.has(h)||!b.oih.has(h)||!b.oih.has(h-H)){f.oi=null;f.delta=null;f.from=i.bar;return f}
 const [_,sell,buy]=b.flowh.get(h);f.delta=(buy-sell)/(buy+sell);
 f.oi=b.oih.get(h)[1]/b.oih.get(h-H)[1]-1;
 f.from=i.bar;f.regime=i.trend===0?'中部':i.trend===i.side?'顺向':'逆向';
 return f;
}
function cond(code,f){
 if(code==='vol')return f.vr>=1.5;
 if(code==='rate')return f.fund*f.dir<=0;
 if(code==='near')return f.dist<=1;
 if(code==='delta')return f.delta*f.dir>0;
 if(code==='oi')return f.oi>0;
 return true;
}
function testNext(b,i,f){
 const last=b.five.get(i.bar-FIVE),dir=f.dir,rows=Array.from({length:i.span/FIVE},(_,j)=>b.five.get(i.bar-(j+1)*FIVE));
 const ext=dir===1?Math.min(...rows.map(r=>r[3])):Math.max(...rows.map(r=>r[2]));
 const hold=(last[4]-f.edge)*dir>0;
 const retest=(ext-f.edge)*dir<=0;
 let ok=i.model==='reclaim'?hold&&(last[4]-(dir===1?f.high:f.low))*dir>0&&last[4]<f.hi&&last[4]>f.lo:hold&&retest;
 ok=ok&&i.trend*dir>=0;
 return {ok,cls:!hold?'失守':ok?'确认':retest?'触及未确认':'未触及'};
}
function hold60(b,t,side){
 const price=b.m.get(t)[1],out=b.m.get(t+H)[1],q=side*150/(price*(1+side*one.SL)),fill=out*(1-side*one.SL);
 const fund=b.f.filter(([tm])=>tm>t&&tm<=t+H).reduce((n,[tm,r])=>n-q*r*b.hour.get(tm-H)[4],0);
 return (fill-price*(1+side*one.SL))*q-(150+Math.abs(q)*fill)*one.F+fund
}
function run(seg){
 const lo=end-(5-seg)*15*DAY,hi=lo+15*DAY;
 let tests=[];
 for(const key of keys)for(const variant of variants)for(const cost of (variant==='control'?[1]:[1,2])){
  if(seg===1&&['delta','oi'].includes(variant))continue;
  let d=createPaper(),k=key==='base'?'base':'breakout',a=d.accounts[k];
  delete d.accounts[k==='base'?'breakout':'base'];a.variant=variant;
  Object.assign(d,{last:lo-1,start:lo,end:hi});const engine=variant==='control'?src:cost===1?one:two;
  tests.push({d,k,key,a,engine,variant,cost,bars:0,legs:0,cluster:0,peak:0,capex:0,days:[],lastEq:50,maxLoss:0});
 }
 const byTime=new Map();
 for(const s of pairs)for(const [t,r] of x[s].f)if(t>=lo&&t<hi){assert(t%H===0);if(!byTime.has(t))byTime.set(t,[]);byTime.get(t).push([s,t,r,x[s].hour.get(t-H)[4]])}
 const pending=new Map();
 for(let t=lo;t<hi;t+=M){
  const prices=map(s=>x[s].m.get(t)[1]),fuel=byTime.get(t);
  if(t%FIVE===0){
   const inds=map(s=>signals(x[s],t)),cache={};
   for(const key of keys)for(const s of pairs){
    const i=inds[s][key];if(i.bar!==t){i.side=0;i.reason="过期";continue;}
    const id=key+s,b=x[s],f=pending.get(id);pending.delete(id);
    if(f){
     const z=testNext(b,i,f);
     if(t+H<hi)events.push({seg,key,s,t:f.from,cls:z.cls,dir:f.dir,now:hold60(b,f.from,f.dir),later:z.ok?hold60(b,t,f.dir):null,drift:f.dir*(i.close/f.close-1)*10000});
     if(z.ok)i.wait={...i,side:f.dir,features:f,level:f.edge,setup:'次根确认'};
    }
    if(i.side){
     i.features=features(b,i);i.level=i.features.edge;
     pending.set(id,i.features);
    }
   }
   for(const v of tests){
    const id=v.key+v.variant;
    if(!cache[id])cache[id]=map(s=>{
     const i=inds[s][v.key];
     let u=i;
     if(v.variant==='wait')u=i.wait||{...i,side:0,reason:'未通过'};
     else if(i.side&&!cond(v.variant,i.features))u={...i,side:0,reason:'未通过'};
     return {[v.k]:u};
    });
    v.inds=cache[id];
   }
  }
  for(const v of tests){
   const {a,d,engine,inds}=v;
   if(fuel)for(const args of fuel)engine.settle(d,...args);
   if(t%FIVE===0||fuel||Object.keys(a.positions).length||v.retry){
    engine.cycle(a,t,inds,prices,rules,lo);
    v.retry=Object.values(a.status).some(z=>z==='价格偏离'||z==='同向已满');
    const p=Object.values(a.positions),n=p.length,long=p.filter(z=>z.qty>0).length,peak=Math.max(long,n-long);
    v.bars+=+(n>0);v.legs+=n;v.cluster+=+(peak>=3);v.peak=Math.max(v.peak,peak);
    if(a.eq<5.166)v.maxLoss++;
    assert(n<=5&&(!a.brake&&!a.locked));
   }
   if((t+M)%DAY===16*H&&t+M<hi){v.days.push(a.eq-v.lastEq);v.lastEq=a.eq}
   if(t%FIVE===0&&['ref','wait'].includes(v.variant)&&v.cost===1)equity.push([seg,v.key,v.variant,t,+a.eq.toFixed(7)]);
  }
 }
 const baselines={};
 for(const v of tests){
  const {engine,d,a,key,variant,cost}=v;
  d.last=hi-M;d.quotes=map(s=>({price:x[s].m.get(hi-M)[4]}));
  engine.finish(d,hi,'期末');
  v.days.push(a.eq-v.lastEq);assert.equal(v.days.length,15);
  const canon=a.ledger.map(r=>r.slice(0,12));
  if(variant==='ref'&&cost===1)baselines[key]=[canon,a.dd];
  if(variant==='control'){assert.deepEqual([canon,a.dd],baselines[key]);continue}
  assert(Math.abs(a.eq-50-a.ledger.reduce((n,r)=>n+(r[7]||0),0))<1e-6);
  let stack={},gross=0,slip=0;
  for(const [t,s,act,q,px,fee,fund,pnl,reason,amount,mar,lev,f] of a.ledger){
   const sign=Math.sign(q),m=px/(1+sign*(pnl===null?1:-1)*engine.SL);
   slip+=Math.abs(q)*m*engine.SL;
   if(pnl===null){
    assert(f&&Math.abs(q*px*sign-150)<1e-6);stack[s]={t,m,f,px,fee};continue;
   }
   const r=stack[s];delete stack[s];gross+=q*(m-r.m);
   const post=t+61*M<=hi?after(x[s],t+M,sign,m,60):null;
   rawTrades.push({seg,key,variant,cost,s,t:r.t,origin:r.f.from,xt:t,side:sign,entry:r.px,exit:px,q,net:pnl,reason,fees:r.fee+fee,fund,gross:q*(m-r.m),regime:r.f.regime,vol:r.f.vr,dist:r.f.dist,atr:r.f.atrp,ext:r.f.ext,rate:r.f.fund,oi:r.f.oi,delta:r.f.delta,post:post?.end??null,again:post?(sign===1?post.hi>=r.px:post.lo<=r.px):null});
  }
  assert(Math.abs(gross-slip-a.fees+a.funding-(a.eq-50))<1e-6);
  csv.push({seg,key,variant,cost,n:a.closed,w:a.wins,pnl:a.eq-50,dd:100*a.dd,exposure:v.bars/216,meanlegs:v.legs/21600,cluster:v.cluster/216,peak:v.peak,fees:a.fees,funding:a.funding,gross,slip,days:v.days,low:v.maxLoss});
 }
 console.log('segment',seg,iso(lo),iso(hi),'ok',csv.length)
}
for(const i of [1,2,3,4])run(i);
write('results.json',csv);write('events.json',events);write('equity.json',equity);write('replays.json',rawTrades);

