// Anonymous local research only, no order routing.
import assert from 'node:assert/strict';
import fs from 'node:fs';import {pathToFileURL,fileURLToPath} from 'node:url';
const base=fileURLToPath(new URL(".",import.meta.url));
const read=n=>JSON.parse(fs.readFileSync(base+n,'utf8').replace(/^\uFEFF/,''));
const {derive,SPAN}=await import(new URL('../../../rules.mjs',import.meta.url));
const stage=process.argv[3]||'main',sep=stage.startsWith('sep');
const iso=d=>Date.parse('2026-'+d+'T00:00:00+08:00');
process.chdir(process.argv[2]);
const {map,pairs,market,bars,rules,end,H,DAY,M,FIVE}=await import(pathToFileURL(process.argv[2]+'/common.mjs'));
const specs=read('spec/okx_public.json').instruments.data;
const lots=map(s=>{
 const a=specs.find(v=>v.instId===s.slice(0,-4)+'-USDT-SWAP');
 assert(a&&a.ctType==='linear'&&a.state==='live'&&+a.lever>=30&&a.ctValCcy===s.slice(0,-4));
 const unit=a.ctMult*a.ctVal;
 return {contractStep:+a.lotSz,tick:+a.tickSz,step:+a.lotSz*unit,min:a.minSz*unit,max:a.maxMktSz*unit}
});
const from=sep?iso('09-01'):iso('10-01'),to=sep?iso('10-01'):iso('12-23')+10*H;
const cut=iso('12-18');
const ix=(s)=>s.slice(0,-4);
const combine=(arr,t,n,sp)=>{
 const rows=Array.from({length:n},(_,j)=>arr.get(t+sp*j));assert(rows.every((r,j)=>r&&r[0]===t+sp*j));
 return [t,rows[0][1],Math.max(...rows.map(r=>r[2])),Math.min(...rows.map(r=>r[3])),rows.at(-1)[4]];
};
const x=map(s=>{
 const name=ix(s),raw=market(s,false);
 const a={m:new Map(),five:new Map(),hour:new Map(),f:raw.f,v:new Map(),tick:new Map()};
 if(sep){
  for(const r of read('september/'+name+'-h-'+from+'.json'))a.hour.set(r[0],r);
  for(let u=to;u>=from;u-=300*M)for(const k of ['m','tick']){
   const z=read('september/'+name+'-'+k+'-'+u+'.json');assert(z.length===300);
   for(const row of z)a[k].set(row[0],row);
  }
  const u=from-8*H;
  // Complete the initial 8h signal warmup from the extra 300 one-minute rows and a separate earlier page.
  for(const k of ['m','tick'])for(const row of read('september/'+name+'-'+k+'-'+(from-300*M)+'.json'))a[k].set(row[0],row);
  for(let t=u;t<to;t+=FIVE){
   a.five.set(t,combine(a.m,t,5,M));
   const c=combine(a.tick,t,5,M);c.push(Array.from({length:5},(_,j)=>a.tick.get(t+j*M)[5]).reduce((n,v)=>n+v,0));a.v.set(t,c);
  }
  for(let t=from;t<to;t+=H)a.hour.set(t,combine(a.m,t,60,M));
  if(fs.existsSync(base+'spec/early-funding.json')){
   const early=read('spec/early-funding.json')[s]||[];
   a.f=early.filter(([t])=>t<raw.f[0][0]).concat(raw.f)
  }
  return a;
 }
 const b=raw,tail=market(s,true);
 for(const k of ['five','hour','m','v'])for(const [t,r] of tail[k])if(t>=end)b[k].set(t,r);
 for(const k of ['warm','m','v'])for(const r of read('../data/'+name+'-'+k+'.json'))b[k==='warm'?'hour':k].set(r[0],r);
 for(const k of ['m','v'])for(const r of read('../../data/'+name+'-'+k+'.json'))b[k].set(r[0],r);
 for(const [u,v] of [[from-8*H,from+7*DAY],[cut,to]]){
  for(let t=u;t<v;t+=FIVE)b.five.set(t,combine(b.m,t,5,M));
  for(let t=Math.max(u,from);t<v;t+=H)b.hour.set(t,combine(b.m,t,60,M));
 }
 b.f=b.f.filter(([t])=>t<cut).concat(read('../../data/'+name+'-f.json').filter(([t])=>t>=cut));
 return b;
});
const fundingStart=Math.max(...pairs.map(s=>x[s].f[0][0]));
const verified=Math.max(from,Math.ceil((fundingStart+H+8*H)/DAY)*DAY-8*H);
assert(fundingStart<=from-H);for(const s of pairs){
 const f=x[s].f;
 assert(f.every(([t,r],j)=>Number.isFinite(r)&&(!j||(t>f[j-1][0]&&t-f[j-1][0]<=8*H))));
 assert(f.at(-1)[0]>=to-8*H);
}
const stateTimes=new Map();
for(const s of pairs)for(const [t,rate] of x[s].f)if(t>=from&&t<to){
 if(!stateTimes.has(t))stateTimes.set(t,[]);
 stateTimes.get(t).push([s,rate,x[s].hour.get(t-H)[4]]);
}
function ema(hrs){const out=[hrs[0][4]];for(const h of hrs.slice(1))out.push(out.at(-1)+(h[4]-out.at(-1))*2/21);return out}
function adx(hrs){
 let up=0,down=0,range=0,avg=0;
 for(let j=1;j<hrs.length;j++){
  const a=hrs[j],b=hrs[j-1],u=a[2]-b[2],v=b[3]-a[3];
  const k=j<=14?1:13/14;
  up=up*k+(u>0&&u>v?u:0);down=down*k+(v>0&&v>u?v:0);
  range=range*k+Math.max(a[2],b[4])-Math.min(a[3],b[4]);
  if(j>=14){
   const dx=up+down?100*Math.abs(up-down)/(up+down):0;
   avg=j<=27?avg+dx/14:(avg*13+dx)/14;
  }
 }
 return avg;
}
function context(s,h){
 const b=x[s],hrs=Array.from({length:100},(_,i)=>b.hour.get(h-(100-i)*H));
 const window=hrs.slice(-24),last=hrs.at(-1)[4],amp=(Math.max(...window.map(r=>r[2]))-Math.min(...window.map(r=>r[3])))/last;
 const fourEnd=Math.floor(h/(4*H))*4*H;
 const closes=Array.from({length:24},(_,j)=>b.hour.get(fourEnd-((23-j)*4+1)*H)[4]);
 const strength=adx(hrs),dir=0;
 const mid=Math.floor((h+8*H)/DAY)*DAY-8*H;
 const prev=Array.from({length:24},(_,j)=>b.hour.get(mid-(24-j)*H));
 const intraday=hrs.slice(-24),four=Array.from({length:4},(_,j)=>b.hour.get(fourEnd-(4-j)*H));
 const bounds=rows=>[Math.min(...rows.map(z=>z[3])),Math.max(...rows.map(z=>z[2]))];
 const ma=ema(hrs);
 const direction=(v,w)=>v>0&&w>0?1:v<0&&w<0?-1:0;
 const c4=Array.from({length:24},(_,j)=>[0,0,0,0,closes[j]]),m4=ema(c4);
 return {hrs,dir,strength,amp,hr:direction(last-ma.at(-1),ma.at(-1)-ma.at(-4)),longer:direction(closes.at(-1)-m4.at(-1),m4.at(-1)-m4.at(-2)),pd:bounds(prev),day:bounds(intraday),four:bounds(four),ret:last/hrs.at(-25)[4]-1};
}
const ids=['FXG','PULL','SWEEP','LEVEL','RANK','MIX'];
const sigs=new Map(),price=[],series=pairs.map(s=>x[s]);
let ctx;
for(let t=from;t<to;t+=M){
 const rows=series.map(z=>z.m.get(t)),deals=sep?series.map(z=>z.tick.get(t)):rows;
 assert(rows.every(r=>r&&r[0]===t)&&deals.every(r=>r&&r[0]===t));
 price.push({rows,deals,t});
 if(t%SPAN) continue;
 const h=Math.floor(t/H)*H;
 if(t===h)ctx=map(s=>context(s,h));
 const cands=Object.fromEntries(ids.map(id=>[id,[]])),trends=[];
 for(let j=0;j<5;j++){
  const s=pairs[j],b=x[s],e=ctx[s],h15=bars(b,t,SPAN,32);
  const vols=Array.from({length:21},(_,u)=>{const v=t-(21-u)*SPAN;return [v,[0,1,2].reduce((n,k)=>n+b.v.get(v+k*FIVE)[5],0)]});
  const p=derive(h15,e.hrs,vols),{atr,close,volumeRatio,trend}=p,last=h15.at(-1),prior=h15.at(-2);
  trends[j]={trend,close};
  if(e.amp<.03||atr/close<.0033||atr/close>.015||last[2]-last[3]>3*atr||volumeRatio<1.5)continue;
  const line=ema(h15),lastRate=b.f.findLast(([u])=>u<=t-H);
  const rate=lastRate?.[1]??0;
  const dist=Math.max(.008,Math.min(.02,2*atr/close));
  const offer=(id,side)=>{
   if(!side||rate*side>=.0001)return;
   cands[id].push({j,s,side,close,dist,bar:t,score:2*side*e.longer+Math.sign((e.ret-ctx.BTCUSDT.ret)*side)+Math.min(1,volumeRatio/10)});
  };
  if(p.side){
   const d=p.side;
   offer('FXG',d);offer('RANK',d);
   // Distance from the prior-day / last complete 4h boundary to the entry, known at signal time.
   const room=[e.pd,e.four].map(r=>d*(r[d>0?1:0]/close-1));
   if(!room.some(v=>v>0&&v<Math.max(.029,2*dist+.0006)))offer('LEVEL',d);
  }
  const d=e.hr;
  const pull=d&&e.longer===d&&d*((d>0?prior[3]:prior[2])-line.at(-2))<=0&&
   d*(close-(d>0?prior[2]:prior[3]))>0&&d*(close-last[1])>0&&d*(close-line.at(-1))>0&&d*(close-line.at(-1))<=1.5*atr?d:0;
  const up=[e.pd,e.day].some(z=>last[3]<z[0]&&close>z[0]),dn=[e.pd,e.day].some(z=>last[2]>z[1]&&close<z[1]);
  const sweep=up===dn?0:up&&close>last[1]&&close>(last[2]+last[3])/2?1:dn&&close<last[1]&&close<(last[2]+last[3])/2?-1:0;
  offer('PULL',pull);offer('SWEEP',sweep);offer('MIX',e.strength>=25?pull:sweep);
 }
 cands.RANK.sort((a,b)=>b.score-a.score||a.j-b.j);
 sigs.set(t,{cands,trends});
}
const mon=t=>new Date(t+8*H).toISOString().slice(0,7);
function run(lo,hi,id,config,record=false){
 const {delay=1,cost=1,cap=5,lever=30,wick=true,trade=sep}=config;
 const fee=.0005*cost,sl=.0006*cost,N=5*lever;
 let cash=100,eq=100,bottom=100,peak=100,dd=0,lowAt=lo,maxN=0,maxNAt=lo,minFree=100,blocked=0,openN=0,closed=0,w=0,liqGap=1;
 let on=0,used=0,stopN=0,pt=0,least=Infinity,pnl=0,feeTotal=0,funding=0,worstGapEq=100,failedAt=0,week={},entryMonths={},trades=[],curve=[];
 const pos=new Map(),usedSide=new Map(),taken={};
 const mark=(r,adverse=false)=>cash+[...pos.values()].reduce((n,p)=>n+p.q*(r[p.j][adverse?(p.d>0?3:2):1]-p.entry),0);
 function measure(v,t){
  peak=Math.max(peak,v);dd=Math.max(dd,1-v/peak);if(v<bottom){bottom=v;lowAt=t}
  if(v<5+N*(fee+sl)&&!pos.size&&!failedAt)failedAt=t;
 }
 function calc(p,raw){
  const fill=raw*(1-p.d*sl),f=Math.abs(p.q)*fill*fee,gross=p.q*(fill-p.entry);
  return {fill,f,gross,net:gross-p.fee-f+p.fund};
 }
 function close(p,raw,t,why){
  const z=calc(p,raw);cash+=z.gross-z.f;feeTotal+=z.f;
  if(why.startsWith('SL'))stopN++;
  if(why==='TP'){assert(z.net>=4);pt++;least=Math.min(least,z.net)}
  pnl+=z.net;closed++;w+=Number(z.net>0);pos.delete(p.j);
  if(record)trades.push({s:p.s,side:p.d,start:p.time,end:t,bar:p.bar,entry:p.entry,exit:z.fill,notional:p.N,margin:p.N/lever,contracts:p.contracts,net:z.net,fund:p.fund,fees:p.fee+z.f,why});
 }
 for(let t=lo;t<hi;t+=M){
  const i=(t-from)/M,bar=t-t%SPAN,{rows:r,deals}=price[i],sig=sigs.get(bar);
  const exec=trade?deals:r;
  if(record&&t%H===0)curve.push([t,mark(r)]);
  if(!record&&!pos.size&&(t-bar>=5*M||!sig.cands[id].length)){t=bar+SPAN-M;continue}
  if(!pos.size&&(t===lo||t-bar<delay*M||t-bar>=5*M||!sig.cands[id].length))continue;
  if(pos.size){
   for(const [s,rate,ref] of stateTimes.get(t)||[]){
    const p=pos.get(pairs.indexOf(s));
    if(!p||p.time>=t)continue;
    const delta=-p.q*rate*ref;p.fund+=delta;cash+=delta;funding+=delta;
   }
   measure(mark(r),t);
   for(const p of pos.values()){
    const {d,j}=p,px=r[j][1],at=exec[j][1],ind=sig.trends[j],tick=lots[p.s].tick;
    const trigger=d>0?px:bar>p.time?ind.close:null;
    if(!p.moved&&trigger!=null&&d*(trigger/p.entry-1)>=p.dist){
     const breakeven=(p.q*p.entry+p.fee-p.fund)/((p.q-Math.abs(p.q)*fee)*(1-d*sl));
     const extra=(breakeven/p.entry-1)*d+.0011;
     p.stop=(d>0?Math.ceil:Math.floor)(p.entry*(1+d*Math.max(.0025,extra))/tick)*tick;p.moved=true;
    }
    if(d*(px-p.stop)<=0)close(p,at,t,p.moved?'MOVE':'SL');
    else if(d*(px-p.take)>=0&&calc(p,at).net>=4)close(p,at,t,'TP');
    else if(bar>p.time&&ind.trend*d<0)close(p,at,t,'TURN');
    else if(t-p.time>=12*H)close(p,at,t,'TIME');
   }
   measure(mark(r),t);
  }
  if(bar>lo&&t-bar>=delay*M&&t-bar<5*M)for(const v of sig.cands[id]){
   const {j,side:d,s,dist}=v;
   if(pos.has(j)||taken[j]===bar||usedSide.get(d)===bar||pos.size>=cap||Math.abs(r[j][1]/v.close-1)>.005)continue;
   const lot=lots[s],entry=exec[j][1]*(1+d*sl),q=d*Math.floor(N/entry/lot.step+1e-12)*lot.step,amt=Math.abs(q)*entry;
   if(Math.abs(q)<lot.min-1e-12||Math.abs(q)>lot.max)continue;
   const free=mark(r)-[...pos.values()].reduce((n,p)=>n+Math.abs(p.q)*r[p.j][1]/lever,0);
   if(free<amt/lever+amt*fee+Math.max(0,(entry-r[j][1])*q)){blocked++;continue}
   const stop=(d>0?Math.ceil:Math.floor)(entry*(1-d*dist)/lot.tick)*lot.tick;
   const take=(d>0?Math.floor:Math.ceil)(entry*(1+2*d*dist)/lot.tick)*lot.tick;
   assert(amt<=N+1e-6&&d*(entry-stop)>0);
   cash-=amt*fee;feeTotal+=amt*fee;
   pos.set(j,{j,d,s,entry,q,N:amt,contracts:Math.round(Math.abs(q)/lot.step)*lot.contractStep,dist,stop,take,moved:false,time:t,fee:amt*fee,fund:0,bar});
   taken[j]=bar;usedSide.set(d,bar);openN++;
   const mo=mon(t);entryMonths[mo]=(entryMonths[mo]||0)+1;measure(mark(r),t);
  }
  if(pos.size){
   const expo=[...pos.values()].reduce((n,p)=>n+Math.abs(p.q)*r[p.j][1],0);
   const live=mark(r);if(expo>maxN){maxN=expo;maxNAt=t}
   minFree=Math.min(minFree,live-expo/lever);on++;used=Math.max(used,pos.size);
   // Simultaneous adverse shocks, before stops. No exact liquidation price is claimed.
   worstGapEq=Math.min(worstGapEq,live-expo*(.10+fee+sl));
   liqGap=Math.min(liqGap,live/expo);
   if(wick)for(const p of pos.values()){
    const {j,d}=p;
    if(d*(r[j][d>0?3:2]-p.stop)<=0){
     const basis=exec[j][1]/r[j][1];
     close(p,p.stop*basis,t+M-1,p.moved?'MOVE_TOUCH':'SL_TOUCH');
    }
   }
   measure(mark(r),t+M-1);
  }
 }
 for(const p of pos.values())close(p,(trade?price[(hi-from)/M-1].deals:price[(hi-from)/M-1].rows)[p.j][4],hi,'END');
 measure(cash,hi);assert(Math.abs(pnl+100-cash)<1e-6&&openN===closed);
 return {lo,hi,id,config,cash,bottom,lowAt,dd,peak,pnl,openN,entryMonths,w,stopN,pt,least:Number.isFinite(least)?least:null,maxN,minFree,used,on,blocked,worstGapEq,liqGap,failedAt,feeTotal,funding,...(record?{trades,curve}:{})};
}

const configs={standard:{},double:{cost:2},single:{cap:1},single2:{cap:1,cost:2},reduced:{cap:2,lever:15},reduced2:{cap:2,lever:15,cost:2},...(sep?{mark:{trade:false}}:{})};
const periods=sep?{Sep:[from,to]}:{Oct:[from,iso('11-01')],Nov:[iso('11-01'),iso('12-01')],full:[from,to],last:[to-30*DAY,to],old:[iso('10-20'),cut]};
const output={stage,from,to,records:[],roll:[]};
for(const id of ids)for(const [cfg,c] of Object.entries(configs)){
 for(const [term,[lo,hi]] of Object.entries(periods))output.records.push({...run(lo,hi,id,c,true),cfg,term});
 for(let start=from;start+30*DAY<=to;start+=DAY)output.roll.push({...run(start,start+30*DAY,id,c),cfg});
}
fs.writeFileSync(base+stage+'.json',JSON.stringify(output));
console.log(stage,output.roll.length,output.records.filter(a=>a.id==='FXG'&&a.cfg==='standard').map(({term,cash,bottom,openN,w})=>[term,cash,bottom,openN,w]));
