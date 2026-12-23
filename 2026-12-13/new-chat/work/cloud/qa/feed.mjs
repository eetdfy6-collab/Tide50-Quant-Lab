import {pairs,ok,signal,W,H,advance,settle} from './engine.mjs';
export async function get(path,params={}){
 ok(['time','exchangeInfo','markPriceKlines','fundingRate','premiumIndex'].includes(path));
 const url=new URL('https://fapi.binance.com/fapi/v1/'+path);
 url.search=new URLSearchParams(params).toString();
 const res=await out(new Request(url,{method:'GET',redirect:'manual',cache:'no-store',signal:AbortSignal.timeout(9000)}));
 ok(res.ok,'Binance '+path+' HTTP '+res.status);
 return await res.json();
}
function num(n){ok(n!=null&&n!==''&&Number.isFinite(Number(n)),'报价格式异常');return +n}
function pos(n){ok(num(n)>0,'价格或规则异常');return +n}
async function all(fn){return Object.fromEntries(await Promise.all(pairs.map(async s=>[s,await fn(s)])))}
export async function hourly(bar,read=get){
 const [info,clock]=await Promise.all([read('exchangeInfo'),read('time')]);
 ok(Math.abs(num(clock.serverTime)-Date.now())<15000,'服务器时间偏差');
 const rules={};
 for(const rec of info.symbols){
  if(!pairs.includes(rec.symbol))continue;
  ok(rec.status==='TRADING'&&rec.marginAsset==='USDT'&&rec.quoteAsset==='USDT'&&rec.contractType==='PERPETUAL');
  const fs=Object.fromEntries(rec.filters.map(a=>[a.filterType,a]));
  const a=fs.LOT_SIZE,b=fs.MARKET_LOT_SIZE;
  rules[rec.symbol]={step:pos(Math.max(num(a.stepSize),num(b.stepSize))),tick:pos(fs.PRICE_FILTER.tickSize),
   minqty:Math.max(num(a.minQty),num(b.minQty)),maxqty:Math.min(pos(a.maxQty),pos(b.maxQty)),minimum:pos(fs.MIN_NOTIONAL.notional)};
 }
 ok(Object.keys(rules).length===pairs.length,'合约不全');
 const inds=await all(async symbol=>{
  const startTime=bar-W*H;
  const raw=await read('markPriceKlines',{symbol,interval:'1h',startTime,endTime:bar-1,limit:W});
  return signal(raw.map((r,i)=>{
   const t=num(r[0]),o=pos(r[1]),h=pos(r[2]),l=pos(r[3]),c=pos(r[4]);
   ok(t===startTime+i*H&&num(r[6])===t+H-1&&h>=Math.max(o,c)&&l<=Math.min(o,c),'小时行情不连续');
   return [t,o,h,l,c];
  }));
 });
 return {rules,inds,bar};
}
export async function marks(read=get){
 return all(async symbol=>{
  const m=await read('premiumIndex',{symbol});
  ok(m.symbol===symbol);
  return {price:pos(m.markPrice),rate:num(m.lastFundingRate),ts:num(m.time)};
 });
}
export async function refresh(d,cache,read=get){
 const now=Date.now(),bar=Math.floor(now/H)*H;
 if(cache?.bar!==bar)cache=await hourly(bar,read);
 let warning='';
 if(now>=d.next_fund){
  try{
   const syms=new Set(Object.values(d.accounts).flatMap(a=>a.ledger.map(r=>r[1])));
   const events=await Promise.all([...syms].map(async symbol=>{
    ok(pairs.includes(symbol));
    const startTime=Math.max(d.start,(d.rates[symbol]||0)+1);
    const rows=await read('fundingRate',{symbol,startTime,endTime:now,limit:1000});
    return rows.map(r=>{
     const t=num(r.fundingTime);
     ok(r.symbol===symbol&&t>=startTime&&t<=now);
     return [symbol,t,num(r.fundingRate),pos(r.markPrice)];
    });
   }));
   for(const rows of events)for(const r of rows)settle(d,...r);
   d.next_fund=Math.min(now+900000,bar+H+30000);
  }catch{warning='资金费同步失败，下轮重试'}
 }
 const quotes=await marks(read);
 advance(d,Date.now(),cache.inds,quotes,cache.rules);
 if(warning){d.message=warning;d.issues++}
 return cache;
}

const out=async req=>{
 const url=new URL(req.url);const symbol=url.searchParams.get('symbol');
 
 switch(url.pathname.split('/').at(-1)){
 case 'time': return Response.json({serverTime:Date.now()});
 case 'exchangeInfo':return Response.json({symbols:pairs.map(symbol=>({symbol,status:'TRADING',marginAsset:'USDT',quoteAsset:'USDT',contractType:'PERPETUAL',filters:[
 {filterType:'LOT_SIZE',stepSize:0.001,minQty:0.001,maxQty:5000},{filterType:'MARKET_LOT_SIZE',stepSize:0.001,minQty:0.001,maxQty:5000},
 {filterType:'PRICE_FILTER',tickSize:.001},{filterType:'MIN_NOTIONAL',notional:5}]}))});
 case 'markPriceKlines':return Response.json(Array.from({length:336},(_,j)=>{const t=+url.searchParams.get('startTime')+H*j;return [t,100,110,85,100,0,t+H-1]}));
 case 'premiumIndex':return Response.json({symbol,markPrice:100,lastFundingRate:0,time:Date.now()});
 case 'fundingRate':return Response.json([]);
 default:throw Error('bad route')
 }
};
