import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as e from './paper.mjs';
import {pricePlan,resolveSignal} from './signals.mjs';
const pairs=e.pairs,M=60000,H=60*M,Q=15*M,DAY=24*H,cn=t=>new Date(t).toISOString(),key=(s,t)=>s+t;
const map=f=>Object.fromEntries(pairs.map(s=>[s,f(s)])),x=map(s=>({m:new Map(),hour:new Map()}));
const memo=new Map(),decisions=[];
function environment(s,t){
 const h=Math.floor(t/H)*H,k=key(s,h);
 if(memo.has(k))return memo.get(k);
 const hist=coin=>Array.from({length:97},(_,j)=>{
  const r=x[coin].hour.get(h-(97-j)*H);
  assert(r&&r[0]===h-(97-j)*H&&r[0]+H<=t);return r;
 });
 const b=hist('BTCUSDT'),e=hist('ETHUSDT'),r=s==='BTCUSDT'?b:e;
 const side=(a,z)=>Math.sign(a.at(-1)[4]-a.at(-1-z)[4]);
 const both=z=>side(b,z)===side(e,z)?side(b,z):0;
 const dist=r.slice(-24).reduce((n,p,j)=>n+Math.abs(p[4]-r[j+72][4]),0);
 const eff=dist?Math.abs(r[96][4]-r[72][4])/dist:0;
 const amp=Array.from({length:4},(_,j)=>{
  const c=r.slice(1+j*24,25+j*24);return (Math.max(...c.map(p=>p[2]))-Math.min(...c.map(p=>p[3])))/c[0][1];
 });
 const current=amp.pop(),median=amp.sort((a,b)=>a-b)[1];
 const f={h:cn(h),d24:both(24),d72:both(72),d96:both(96),self:side(r,24),eff,current,median};
 memo.set(k,f);return f;
}
let pool=[],cold=[];
function refresh(lo,hi){
 pool=[];
 const m=x.ETHUSDT.m;
 for(let j=lo+315*M;j+180*M<hi;j+=Q){
  if(pool.length&&j-pool.at(-1).j<180*M)continue;
  let low=Infinity;
  for(let k=j-315*M;k<j-15*M;k+=M)low=Math.min(low,m.get(k)[3]);
  if(m.get(j-M)[4]>=low)continue;
  pool.push({j,down:Number(m.get(j+180*M)[1]<m.get(j+6*M)[1])});
 }
}
function pass(ctx,id,n,s,t,when,dir,kind){
 assert(when>t);
 let z=environment(s,t),v=n[0],normal=z.current>=z.median;
 let yes=v==='U'||normal&&z.d96*dir>=0;
 const tag=n.replace(/2$/,'').slice(2);
 if(tag==='align')yes=normal&&z.d96*dir>0;
 if(tag==='nodir')yes=normal;
 if(true)yes=yes&&z.d24*dir>=0;
 if(tag==='flex')yes=yes||z.d96*dir>0;
 if(tag==='free')yes=z.d96*dir>=0;
 if(kind==='fast'&&dir<0){
  assert(dir===-1&&s==='ETHUSDT');
  const hist=(tag==='start'?cold:pool).filter(p=>p.j+180*M<t&&p.j>=t-43200*M);
  const lower=hist.reduce((s,p)=>s+p.down,0);
  if(n[1]==='C'||tag!=='noeth'&&n[1]==='G'&&hist.length>=10&&2*lower<=hist.length)yes=false;
  Object.assign(z={...z},{priorN:hist.length,lower});
 }
 assert(typeof yes==='boolean');
 
 return yes;
}
const closed=(s,t)=>{const row=x[s].m.get(t-M);assert(row&&row[0]+M===t);return row[4]};
function filter(ctx,id,n,s,t,i,entry,q,goal,f,sl){
 const bar=i.bar,kind=i.type.B,v=n[0],tap=kind==='tap',other=s===pairs[0]?pairs[1]:pairs[0];
 assert(bar<t&&['pullback','tap','retest','fast','breakout','upturn','snap','holdhi'].includes(kind)&&q>0);
 const ret=k=>closed(k,bar)/closed(k,bar-H)-1;
 const self=ret(s),peer=ret(other),sync=self>0&&peer>0,lead=self>0&&self>=peer;
 const h=Math.floor(bar/H)*H;
 const high=Math.max(...Array.from({length:24},(_,j)=>x[s].hour.get(h-(j+1)*H)[2]));
 const target=(entry*(1+f)+goal/q)/((1-sl)*(1-f)),space=entry>=high||target<=high;
 function width(end){
  const rows=Array.from({length:30},(_,j)=>x[s].m.get(end-(j+1)*M));
  return Math.max(...rows.map(r=>r[2]))-Math.min(...rows.map(r=>r[3]));
 }
 const narrow=width(bar-5*M)<=width(bar-35*M);
 let status='pass';
 if(tap){
  if('CWR'.includes(v)&&!narrow)status='width';
  else if('JWR'.includes(v)&&!sync)status='peer';
  else if('JWR'.includes(v)&&!space)status='space';
 }else{
  if(v==='Z'||v==='X'&&s===pairs[0]||v==='Y'&&s===pairs[1])status='symbol';
  else if('PB'.includes(v)&&!sync)status='peer';
  else if(v==='L'&&!lead)status='lead';
  else if('NB'.includes(v)&&!space)status='space';
 }
 if(false)tests.push({...ctx,id,n,s,kind,bar:cn(bar),setup:cn(i.start.B),t:cn(t),entry,q,goal,self,peer,sync,lead,high,target,space,narrow,status});
 return status;
}
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const {t,feed,rules,rates,halt}=input,state=input.state||{},bar=t-t%Q,hour=t-t%H;
const first=!state.accounts,gap=!first&&state.last!==t-M;
assert(first||t>state.last);
if(first){
 state.begin=t;state.accounts={};
 for(const tag of ['guard','triple'])for(const side of [1,-1]){
  const a=e.create(t,100*DAY);
  Object.assign(a,{oneSide:side,tag,arm:'D',variant:'O',mode2:'G',method:'A',path:'U',orders:{},orderLog:[],attempts:[],test:{},lastFlat:{},diag:[],cool:{},deferred:{},decisions:[],blocks:{},delayLog:[],groups:{},cancelled:[]});
  state.accounts[tag+(side>0?'Long':'Short')]=a;
 }
}
if(gap||halt||first){state.clean=0;state.wait={};state.bar=null}
state.clean=(state.clean||0)+1;
const fresh=state.clean>=3&&!halt;
const candles={},quotes={};
for(const s of pairs){
 const a=feed[s],b=x[s];
 for(const r of a.m)b.m.set(r[0],r);
 for(const r of a.h)b.hour.set(r[0],r);
 candles[s]=b.m.get(t-M);assert(candles[s]&&a.h.at(-1)[0]+H===hour&&a.q.at(-1)[0]+Q===bar);
 quotes[s]={...a.quote,ts:t};
}
if(state.bar!==bar){
 state.bar=bar;
 const plans=map(s=>pricePlan(feed[s].q,feed[s].h));
 state.inds=map(s=>{
  const p=plans[s],a=feed[s],peer=pairs.find(v=>v!==s),h=a.h;
  const f=resolveSignal(s,p,h,p.needed?a.v:null,plans[peer].trend,state.wait,bar>state.begin&&fresh);
  const dir=f.code.B;
  if(f.type.B==='retest')f.extreme=p.rows.at(-1)[dir>0?2:3];
  if(['fast','breakout'].includes(f.type.B)&&!(s==='BTCUSDT'&&dir<0)){
   const cut=Math.floor((bar-Q)/H)*H,window=h.filter(v=>v[0]+H<=cut).slice(-24);
   assert(window.length===24);
   f.high=Math.max(...window.map(z=>z[2]));f.low=Math.min(...window.map(z=>z[3]));
   f.risk=Math.min(.02,Math.max(.008,2*f.atr/f.close));
   const room=dir*((dir>0?f.high:f.low)/f.close-1);
   f.crowded=room>0&&room<2*f.risk;
  }
  return f;
 });
}
if(state.inds.ETHUSDT.type.B==='fast'&&state.inds.ETHUSDT.code.B===-1){
 const past=JSON.parse(fs.readFileSync(new URL('./warm.json',import.meta.url)));
 for(const r of past)x.ETHUSDT.m.set(r[0],r);
 const lo=bar-32*DAY;
 assert(x.ETHUSDT.m.has(lo));refresh(lo,bar);
}
const events=[],snapshot={},rejects=[];
for(const [name,d] of Object.entries(state.accounts)){
 const n='LG'+d.tag,k=d.ledger.length;
 if(gap||halt){d.queue={};d.deferred={};d.test={};d.waiting={};}
 Object.assign(d,{rejections:[],fresh,halt,closedPrice:closed,deals:(s,t)=>x[s].m.get(t),pass:(...args)=>pass({},name,n,...args),filter:(...args)=>filter({},name,'BG'+d.tag,...args),five:()=>({alert:false}),logWatch:()=>{}});
 if(!d.complete){
  if(t>=d.end){d.quotes=quotes;for(const r of rates)if(r.t<=d.end)e.settle(d,r);e.finish(d,d.end,'观察期结束，按首次可用报价模拟退出');}
  else e.tick(d,{t,quotes,inds:state.inds,rules,candles,rates,allow:fresh});
 }
 e.check(d);
 for(const r of d.rejections)rejects.push({...r,name,simulated:true});
 
 for(const row of d.ledger.slice(k)){
  assert(Math.sign(row.q)===d.oneSide);
  const q=quotes[row.s],dir=(row.net===null?1:-1)*d.oneSide;
  const orderId=name+'-'+row.n+'-'+(row.net===null?'open':'exit');
  const side=dir===1?'asks':'bids';
  let remain=Math.abs(row.q),total=0;
  for(const [px,sz]of feed[row.s][side]){
   const size=Math.min(remain,sz);total+=size*px;remain-=size;if(remain<1e-10)break;
  }
  events.push({...row,name,orderId,simBps:1e4*dir*(row.fill/q.trade-1),bookBps:remain<1e-10?1e4*dir*(total/Math.abs(row.q)/q.trade-1):null,depthShort:remain>=1e-10,referenceMid:q.trade,signalAgeMs:row.signal?t-row.signal:null});
 }
 d.curve=d.curve.slice(-8);d.diag=d.diag.slice(-4);
 snapshot[name]={eq:d.eq,cash:d.cash,entries:d.entries,closed:d.closed,net:d.realized,fees:d.fees,funding:d.funding,dd:d.dd,positions:Object.keys(d.positions),status:d.status,complete:d.complete};
}
state.last=t;
const indicators=map(s=>({signal:state.inds[s].code.B||0,kind:state.inds[s].type.B,atr:state.inds[s].atr/state.inds[s].close,amp:environment(s,bar).current,regime:environment(s,bar).current>=environment(s,bar).median?'较高':'较低'}));
console.log(JSON.stringify({state,events,snapshot,indicators,gap,fresh,rejects}));
