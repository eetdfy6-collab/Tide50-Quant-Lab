import {H, pairs, LEVERAGE, ok, SPAN} from './engine.mjs';
import {derive} from './candidate.mjs';
import {early} from './fast.mjs';
const W=100,M=60000;
const paths=['public/instruments','market/mark-price-candles','public/mark-price','public/funding-rate-history','market/candles','market/history-candles','market/ticker'];
const id=s=>s.slice(0,-4)+'-USDT-SWAP';
const num=v=>{ok(v!=null&&v!==''&&Number.isFinite(+v),'OKX 数据格式异常');return +v};
const pos=v=>{ok(num(v)>0,'OKX 价格或数量异常');return +v};
const units=(a,b)=>Number((pos(a)*pos(b)).toPrecision(13));
const allFor=list=>async f=>Object.fromEntries(await Promise.all(list.map(async s=>[s,await f(s)])));
async function read(path,s,args={},timeout=8500){
 ok(paths.includes(path)&&pairs.includes(s));
 const url=new URL('https://www.okx.com/api/v5/'+path);
 url.search=new URLSearchParams({instId:id(s),...args});
 const res=await fetch(url,{method:'GET',cache:'no-store',redirect:'manual',signal:AbortSignal.timeout(timeout)});
 if(!res.ok){
  const err=Error('OKX '+path+' HTTP '+res.status);
  const value=res.headers.get('Retry-After');
  if(value)err.retryAt=/^\d+$/.test(value)?Date.now()+1000*Number(value):Date.parse(value);
  err.limited=res.status===429;
  await res.body?.cancel().catch(()=>{});
  throw err;
 }
 const a=await res.json();
 if(String(a.code)==='50011')throw Object.assign(Error('OKX '+path+' 50011'),{limited:true});
 ok(a.code==='0'&&Array.isArray(a.data)&&a.data.length,'OKX '+path+' 未返回有效数据 '+s);
 if(!path.startsWith('market/'))ok(a.data.every(v=>v.instId===id(s)&&v.instType==='SWAP'),'合约标识异常');
 return a.data;
}
async function rule(s){
 const [v]=await read(paths[0],s,{instType:'SWAP'});
 ok(v.state==='live'&&v.ctType==='linear'&&v.ctValCcy===s.slice(0,-4)&&v.settleCcy==='USDT'&&pos(v.lever)>=30,'合约状态异常 '+s);
 const unit=units(v.ctVal,v.ctMult||1);
 return {maxLever:pos(v.lever),step:units(v.lotSz,unit),tick:pos(v.tickSz),minqty:units(v.minSz,unit),maxqty:units(v.maxMktSz,unit),minimum:0};
}
async function quarter(s,end,volume,key='recent',timeout=8500){
 const n=volume?21:32;
 const raw=await read(paths[volume?(key==='history'?5:4):1],s,{bar:'15m',after:String(end),limit:String(n)},timeout);
 ok(raw.length===n,'15分钟数据不足 '+s);
 return raw.slice().reverse().map((r,i)=>{
  const t=pos(r[0]);
  ok(t===end-(n-i)*SPAN&&r.at(-1)==='1','15分钟线未收完或缺失 '+s);
  if(volume){ok(r.length===9&&typeof r[5]==='string'&&r[5].trim()!=='','成交张数格式异常');const v=num(r[5]);ok(v>=0);return [t,v]}
  const [o,h,l,c]=r.slice(1,5).map(pos);
  ok(h>=Math.max(o,c)&&l<=Math.min(o,c),'标记价范围异常');
  return [t,o,h,l,c];
 });
}
async function bars(s,bar,old){
 let end=bar, out=[];
 const prev=old?.at(-1)?.[0]+H;
 for(let n=0;n<4&&out.length<W;n++){
  if(prev===end){out=old.concat(out);break}
  const want=Math.min(100,W-out.length,prev<end?(end-prev)/H:W);
  const raw=await read(paths[1],s,{bar:'1H',after:String(end),limit:String(want)});
  const rows=raw.slice().reverse().map((r,i)=>{
   const [t,o,h,l,c]=r.slice(0,5).map(pos);
   ok(t===end-(raw.length-i)*H&&r[5]==='1'&&h>=Math.max(o,c)&&l<=Math.min(o,c),'OKX 小时线未收完或缺失 '+s);
   return [t,o,h,l,c];
  });
  end=rows[0][0];out=rows.concat(out);
 }
 out=out.slice(-W);
 ok(out.length===W&&out[0][0]===bar-W*H&&out.at(-1)[0]===bar-H,'OKX 小时线不足 '+s);
 return out;
}
// Both routes are public OKX trade candles for the very same SWAP contract.
// Each route has its own backoff. Explicit Retry-After also pauses the batch.
function backoff(v,key,err){
 const lane=v[key],now=Date.now();
 if(err.limited)lane.limited++;else lane.errors++;
 lane.streak=Math.min(4,lane.streak+1);
 const retry=Number.isFinite(err.retryAt)?err.retryAt:0;
 lane.until=Math.max(retry,now+(err.limited?45000:15000)*2**(lane.streak-1));
 if(retry>now)v.pauseUntil=Math.max(v.pauseUntil||0,retry);
}
function success(lane,closed){
 lane.streak=0;lane.until=0;lane.valid++;lane.lastValid=closed;
}
function efficiency(hours){
 const closes=hours.slice(-25).map(r=>r[4]);
 const total=closes.slice(1).reduce((v,x,j)=>v+Math.abs(x-closes[j]),0);
 return total?Math.abs(closes.at(-1)-closes[0])/total:0;
}
export function pricePlan(rows,hour){
 const shape=derive(rows,hour,null);
 // Probe geometry only. A placeholder ratio cannot be used for confirmation or entry.
 const fast=early(rows,hour,{...shape,volumeRatio:3});
 return {rows,trend:shape.trend,needed:!!(shape.needsVolume||fast)};
}
export function resolveSignal(s,plan,hours,volume,peerTrend,waiting,allowed=true){
 const rows=plan.rows,i=derive(rows,hours,volume),z=rows.at(-1),er=efficiency(hours),t=i.bar;
 const f={s,bar:t,t,close:i.close,reference:i.close,atr:i.atr,trend:i.trend,er,v:i.volumeRatio,code:{},type:{},start:{},edges:{},reason:i.reason||''};
 if(!allowed){delete waiting[s];f.reason='等待新收盘';return f}
 if(plan.needed&&i.volumeRatio==null){delete waiting[s];f.reason='量能未确认';return f}
 const e=!i.side?early(rows,hours,i):null;
 const fast=e&&e.side===peerTrend;
 const d=i.side||(fast?e.side:0),edge=fast?e.edge:i.edge,kind=fast?'fast':i.entryType;
 const put=(side,why,b,origin)=>{f.code.B=side;f.type.B=why;f.start.B=origin;f.edges.B=b;f.reason='信号确认'};
 const delay=d&&!(s==='BTCUSDT'&&d<0)&&kind!=='pullback'&&er<.30;
 if(d&&!delay){put(d,kind,edge,t);delete waiting[s];return f}
 const w=waiting[s];
 if(w){
  if(t-w.time>4*SPAN||w.dir*(f.close-w.edge)<=0||f.trend*w.dir<0)delete waiting[s];
  else if(w.dir*(z[w.dir>0?3:2]-w.edge)<=.25*w.atr){f.origin=w.origin;put(w.dir,'retest',w.edge,w.time);delete waiting[s]}
  else if(t-w.time>=4*SPAN)delete waiting[s];
 }
 if(delay&&!waiting[s]&&!f.code.B)waiting[s]={edge,dir:d,time:t,atr:f.atr,origin:kind};
 if(waiting[s])f.reason='等待回踩';
 return f;
}
async function load(d,c,t){
 if(c.readyBar===t)return '';
 if(c.batch?.bar!==t){
  if(c.batch)for(const s of pairs)if(c.batch[s]?.needed&&!c.batch[s].vol)d.volume.expired++;
  c.batch={bar:t};
 }
 const batch=c.batch;
 for(const s of pairs){
  if(!batch[s]){
   const rows=await quarter(s,t,false);
   batch[s]=pricePlan(rows,c.hours[s]);
   if(batch[s].needed&&t>d.start)d.volume.candidates++;
  }
 }
 const needed=pairs.filter(s=>batch[s].needed&&t>d.start&&!batch[s].vol);
 const pending=()=>needed.some(s=>!batch[s].vol);
 const deadline=t+5*M;
 for(const s of needed){
  for(const k of ['history','recent']){
   if(Date.now()>=deadline||Date.now()<c.lanes.pauseUntil)break;
   if(c.lanes[k].until>Date.now())continue;
   try{
    d.volume.requests++;
    const v=await quarter(s,t,true,k,3400);
    ok(derive(batch[s].rows,c.hours[s],v).volumeRatio!=null,'量比无效');
    success(c.lanes[k],t);
    if(Date.now()<deadline){batch[s].vol=v;d.volume.valid++}
    break;
   }catch(err){
    if(err.limited)d.volume.limited++;
    backoff(c.lanes,k,err);
   }
  }
 }
 if(pending()&&Date.now()<deadline)return '等待成交量复核';
 const waiting=structuredClone(d.waiting);
 c.inds={};
 for(const s of pairs){
  const peer=pairs.find(a=>a!==s),b=batch[s];
  const i=resolveSignal(s,b,c.hours[s],b.vol||null,batch[peer].trend,waiting,t>d.start);
  if(t>d.start&&b.needed&&!b.vol)d.volume.expired++;
  if(b.vol&&!i.code.B&&!waiting[s])d.volume.blocked++;
  c.inds[s]=i;
 }
 d.waiting=waiting;d.signalClose=t;c.readyBar=t;c.batch=null;
 return pending()?'未及时获得完整量能，已跳过该信号':'';
}
const safe=e=>String(e.message||'行情不可用').replace(/https?:\/\/\S+/g,'').slice(0,92);
async function previous(s,t){
 const rows=await read(paths[1],s,{bar:'1m',after:String(t),limit:'1'},3800);
 const r=rows[0];ok(+r[0]===t-M&&r[5]==='1','1 分钟收盘缺失');
 return r.slice(0,5).map(pos);
}
async function quotes(s){
 const [p]=await read(paths[2],s,{instType:'SWAP'});
 return {ts:pos(p.ts),price:pos(p.markPx),trade:null};
}
async function trade(s){
 const [p]=await read(paths[6],s,{},3800);
 ok(p.instId===id(s)&&Math.abs(Date.now()-pos(p.ts))<30000,'成交价过期');
 return pos(p.last);
}
export async function observe(d,c={}){
 const now=Date.now(),hour=Math.floor(now/H)*H,bar=Math.floor(now/SPAN)*SPAN,minute=Math.floor(now/M)*M;
 const all=allFor(pairs),warnings=[];
 const starts=!d.count;
 c.lanes??={history:{streak:0,until:0,limited:0,errors:0,valid:0},recent:{streak:0,until:0,limited:0,errors:0,valid:0},pauseUntil:0};
 try{
  if(c.hour!==hour){
   const [rules,hours]=await Promise.all([all(rule),all(s=>bars(s,hour,c.hours?.[s]))]);
   c.hour=hour;c.hours=hours;c.rules=rules;
  }
  const warn=await load(d,c,bar);if(warn)warnings.push(warn);
 }catch(err){warnings.push(safe(err))}
 const rates=[];
 if(c.hour===hour&&(!c.fundNext||now>=c.fundNext)){
  try{
   const list=await all(async s=>{
    const data=await read(paths[3],s,{limit:'100'});
    const items=data.map(a=>({s,t:pos(a.fundingTime),rate:num(a.realizedRate)})).filter(r=>r.t<=now).sort((a,b)=>a.t-b.t);
    ok(items.length,'缺少费率');
    return items;
   });
   for(const s of pairs)for(const r of list[s]){
    if(r.t<=d.start||r.t<=(d.fundLast[s]||0))continue;
    const h=c.hours[s].find(x=>x[0]+H===r.t);ok(h,'缺结算参考价');
    rates.push({...r,price:h[4]});
   }
   c.fundNext=Math.min(now+15*M,hour+H+20000);
  }catch{warnings.push('资金费待补齐')}
 }
 const inds=c.readyBar===bar?c.inds:null;
 if(starts)ok(!warnings.length&&inds&&c.rules,'初次加载未完成 '+warnings.join(' '));
 const candles={},book={},active=pairs.filter(s=>d.positions[s]||d.queue[s]||inds?.[s]?.code.B&&now-bar<5*M);
 await Promise.all(active.map(async s=>{
  const needs=!!(d.positions[s]||d.queue[s]);
  const [prev,px]=await Promise.allSettled([needs?previous(s,minute):null,trade(s)]);
  if(prev.status==='fulfilled'&&prev.value)candles[s]=prev.value;
  if(prev.status==='rejected')warnings.push('分钟行情待更新');
  if(px.status==='fulfilled')book[s]=px.value;else warnings.push('最新成交价暂不可用');
 }));
 const marks=await all(quotes),t=Date.now();
 for(const s of pairs){
  ok(Math.abs(marks[s].ts-t)<30000&&marks[s].ts>=bar,'标记价过期');
  if(book[s])marks[s].trade=book[s];
 }
 if(Math.floor(t/M)*M!==minute)warnings.push('采样跨分钟');
 const warning=warnings.join(' · ').slice(0,148);
 return {t,quotes:marks,inds:t<bar+SPAN?inds:null,rules:c.rules,candles,rates,allow:!warning&&!!inds,warning};
}
