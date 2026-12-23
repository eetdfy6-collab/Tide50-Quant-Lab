// This object uses its own name in TIDE. It never reads or writes the swing ledger.
import {GRID_RUN,GRID_END,policy,ensure,gridSignal,createGrid,tickGrid,endGrid,checkGrid} from './grid.mjs';
const M=60000,H=M*60, PAGE=96, KEY='btcGrid';
const reply=(v,status=200)=>Response.json(v,{status,headers:{'Cache-Control':'no-store'}});
const onlyPositive=x=>{const v=Number(x);ensure(Number.isFinite(v)&&v>0,'行情字段无效');return v};
const safeError=e=>String(e.message||'网格同步失败').slice(0,90);
async function market(path,options={}){
 const url=new URL('https://www.okx.com/api/v5/'+path);
 url.search=new URLSearchParams({instId:policy.symbol,...options});
 const r=await fetch(url,{method:'GET',redirect:'manual',cache:'no-store',signal:AbortSignal.timeout(7200)});
 if(!r.ok){await r.body?.cancel().catch(()=>{});throw Error('OKX '+path+' HTTP '+r.status)}
 const body=await r.json();
 ensure(body.code==='0'&&Array.isArray(body.data)&&body.data.length,'OKX 未返回有效行情');
 if(path.startsWith('public/'))ensure(body.data.every(v=>v.instId===policy.symbol&&v.instType==='SWAP'),'网格合约标识不符');
 return body.data;
}
async function hourly(bar){
 const raw=await market('market/mark-price-candles',{bar:'1H',after:String(bar),limit:'100'});
 const rows=raw.slice().reverse().map((r,i)=>{
  ensure(r[5]==='1'&&+r[0]===bar-(100-i)*H,'小时线缺失或尚未收盘');
  return r.slice(0,5).map(onlyPositive);
 });
 const [info]=await market('public/instruments',{instType:'SWAP'});
 ensure(info.state==='live'&&info.ctType==='linear'&&info.ctValCcy==='BTC'&&info.settleCcy==='USDT'&&+info.lever>=policy.leverage,'合约状态异常');
 const unit=onlyPositive(info.ctVal)*onlyPositive(info.ctMult||1);
 return {bar,...gridSignal(rows),closes:rows.map(r=>r[4]),minQty:unit*onlyPositive(info.minSz),maxQty:unit*onlyPositive(info.maxMktSz)};
}
async function observe(g,cache){
 const now=Date.now(),bar=Math.floor(now/H)*H;
 let warning='',rates=[];
 try{
  if(cache?.bar!==bar||cache.candle==null)cache=await hourly(bar);
  if(!cache.fundNext||now>=cache.fundNext){
   const raw=await market('public/funding-rate-history',{limit:'100'});
   const list=raw.map(v=>{
    ensure(v.realizedRate!=null&&v.realizedRate!==''&&Number.isFinite(+v.realizedRate),'已结算费率无效');
    return {t:onlyPositive(v.fundingTime),rate:+v.realizedRate};
   }).filter(v=>v.t<=now).sort((a,b)=>a.t-b.t);
   ensure(list.length>0,'缺少已结算费率');
   for(const r of list){
    if(!g||r.t<=g.start||g.processedRates.includes(r.t))continue;
    const ref=cache.closes[99-(bar-r.t)/H];
    ensure(ref>0,'缺少资金费参考标记价');
    rates.push({...r,price:ref});
   }
   cache={...cache,fundNext:Math.min(bar+H,now+15*M),published:list.at(-1).t};
  }
 }catch(e){if(!g)throw e;warning=safeError(e)}
 const [quote]=await market('public/mark-price',{instType:'SWAP'});
 const t=Date.now(),price=onlyPositive(quote.markPx),ts=onlyPositive(quote.ts);
 ensure(Math.abs(t-ts)<=30000,'BTC 标记价格过期');
 if(t>=GRID_END){ensure(g,'已到期');endGrid(g,t);return {g,cache}}
 if(!g)g=createGrid(t);
 const aligned=cache?.bar===bar&&ts>=bar&&t<bar+H;
 if(!aligned)warning='小时行情待更新';
 const j=g.position?.layers||0;
 const qty=policy.leverage*policy.first*policy.multiplier**j/price;
 if(aligned&&j<=policy.maxAdds&&(qty/(1+policy.slip)<cache.minQty||qty/(1-policy.slip)>cache.maxQty))warning='模拟数量超出合约范围';
 if(!g.update23){
  g.update23={since:t,eq:g.eq,closed:g.closed,rows:g.ledger.length,entry:'hourly-candle'};
  // Do not use a cross observed before this policy was enabled.
  if(!g.position)g.price=null;
 }
 tickGrid(g,{t,price,candle:aligned?cache.candle:null,side:aligned?cache.side:0,ema:aligned?cache.ema:null,rates,allow:!warning});
 g.priceTime=ts;g.ema=aligned?cache.ema:null;g.signalClose=aligned?bar:null;g.ratePublished=cache?.published||null;
 g.message=warning;g.failures=0;if(warning)g.issues++;
 return {g,cache};
}
const chunk=i=>'grid-page-'+i;
async function load(storage,meta){
 if(!meta)return null;
 const {rows,...g}=meta;
 const keys=Array.from({length:Math.ceil(rows/PAGE)},(_,i)=>chunk(i));
 const pages=keys.length?await storage.get(keys):new Map();
 g.ledger=keys.flatMap(k=>pages.get(k)||[]);
 ensure(g.ledger.length===rows&&g.end===GRID_END&&g.cost===1,'网格记录不完整');
 checkGrid(g);return g;
}
async function save(storage,g,cache,old){
 checkGrid(g);ensure(g.end===GRID_END&&g.cost===1);
 const {ledger,...state}=g;
 const data={[KEY]:{...state,rows:ledger.length}};
 if(cache)data.gridFeed=cache;
 if(!old||old.ledger.length!==ledger.length||old.settlements.length!==g.settlements.length){
  for(let i=0;i<ledger.length;i+=PAGE){
   const block=ledger.slice(i,i+PAGE);
   if(!old||JSON.stringify(block)!==JSON.stringify(old.ledger.slice(i,i+PAGE)))data[chunk(i/PAGE)]=block;
  }
 }
 const next=g.complete?null:Math.min(g.end,Math.max(Date.now()+1000,g.last+M));
 await storage.transaction(async tx=>{
  data.gridView=view(g,next);await tx.put(data);
  if(next)await tx.setAlarm(next);else await tx.deleteAlarm();
 });
 return next;
}
function view(g,next){
 const {version,start,end,last,complete,eq,cash,price,dd,fees,funding,closed,wins,count,status,position,ema,side,policy}=g;
 return {update23:g.update23,version,start,end,last,complete,eq,cash,price,dd,fees,funding,closed,wins,count,status,position,ema,side,policy,
   scheduled:!!next,alert:!!g.message,recent:g.ledger.slice(-24).reverse()};
}
export async function gridRequest(obj,req,path){
 const db=obj.ctx.storage;
 if(req.method==='GET'&&path==='/grid/summary'){
  const v=await db.get('gridView');
  if(v)v.scheduled=!!(await db.getAlarm());
  return reply(v||null);
 }
 if(obj.busy)return reply({error:'正在更新网格'},409);
 obj.busy=true;
 try{
  const old=await load(db,await db.get(KEY));
  const next=await db.getAlarm();
  if(req.method==='GET'&&path==='/grid/snapshot')return reply({state:old,next});
  if(req.method!=='POST'||!['/grid/launch','/grid/settle'].includes(path))return reply({},404);
  const body=await req.json();
  ensure(body?.run===GRID_RUN&&body.mode==='paper'&&body.end===GRID_END,'仅限指定网格模拟');
  if(path==='/grid/launch'){
   if(old)return reply({state:old,next,already:true});
   ensure(Date.now()<GRID_END,'网格已到期');
   const {g,cache}=await observe(null,null);
   return reply({state:g,next:await save(db,g,cache,null)});
  }
  ensure(old&&body.confirm==='SETTLE-GRID','未确认网格结算');
  if(old.complete)return reply({state:old,next});
  const g=structuredClone(old);
  endGrid(g,Date.now(),'网格手动模拟结算');
  return reply({state:g,next:await save(db,g,null,old)});
 }catch(e){return reply({error:safeError(e)},422)}
 finally{obj.busy=false}
}
export async function gridAlarm(obj,meta){
 const db=obj.ctx.storage;
 if(meta.complete){await db.deleteAlarm();return}
 const now=Date.now();
 if(now>=GRID_END){
  const old=await load(db,meta),g=structuredClone(old);endGrid(g,now);
  await save(db,g,null,old);return;
 }
 if(now-meta.last<45000){await db.setAlarm(Math.min(GRID_END,meta.last+M));return}
 await db.setAlarm(Math.min(GRID_END,now+90000));
 const old=await load(db,meta);
 try{
  const {g,cache}=await observe(structuredClone(old),await db.get('gridFeed'));
  if(Date.now()>=GRID_END)endGrid(g,GRID_END);
  await save(db,g,cache,old);
 }catch(e){
  const g=structuredClone(old);
  g.issues++;g.failures=(g.failures||0)+1;g.message=safeError(e);
  if(Date.now()>=GRID_END){endGrid(g,GRID_END);await save(db,g,null,old);return}
  await db.transaction(async tx=>{
   await tx.put({[KEY]:{...meta,message:g.message,failures:g.failures,issues:g.issues},gridView:view(g,true)});
   await tx.setAlarm(Math.min(GRID_END,Date.now()+(g.failures>=3?3*M:M)));
  });
 }
}
