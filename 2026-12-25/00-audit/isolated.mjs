// Read-only OKX paper replay. Node 24. Pass --save to write new local results.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {pathToFileURL,fileURLToPath} from 'node:url';
import path from 'node:path';
const cloud=process.env.TIDE_CODE||fileURLToPath(new URL('./reference/',import.meta.url));
const source=process.env.TIDE_BARS||fileURLToPath(new URL('../01-paths/inputs/wave100/',import.meta.url));
const out=n=>new URL(n,import.meta.url);
const hash=b=>createHash('sha256').update(b).digest('hex');
const checks={};
function checked(dir,name,digest){
 const data=fs.readFileSync(path.resolve(dir,name));
 checks[name]=hash(data);
 if(digest)assert.equal(checks[name],digest.toLowerCase());
 return data.toString('utf8');
}
function mod(code){return import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'))}
function change(code,find,repl){assert.equal(code.split(find).length,2,find);return code.replace(find,repl)}
const local=n=>pathToFileURL(path.resolve(cloud,n)).href;
const signal=checked(cloud,'rules.mjs','634CD9058DE9F5AE4D08EB92434684F9E4E76A734E23ADB6158C100F6BB7E13F');
const engine=checked(cloud,'engine.mjs','38DC4EB48B155BD435CB42302659D2599C452040B0D1ED27608CC66103E803FD');
checked(cloud,'okx.mjs','F39FEED3019A26DA0EA47C29A11FEAB87797328170B18E7C57A4F733BF965FE6');
const {derive,SPAN}=await import(local('rules.mjs'));
const {derive:wider}=await mod(change(signal,'level>.15?1:level<-.15','level>.10?1:level<-.10'));
const {createPaper}=await import(local('okx.mjs'));
const src=checked(source,'run.mjs','D51AEF7A09D363D1F8D36B59E66B63F343C95803CB3A5B30B0BF93AE1A92FFD9');
const loader=src.split('function ema(hrs)')[0].replaceAll('./rules.mjs',local('rules.mjs')).replaceAll('import.meta.url',JSON.stringify(pathToFileURL(path.resolve(source,'run.mjs')).href));
const {M,H,from,cut,to,pairs,map,x,bars,FIVE,stateTimes,specs,tiers,lots}=await mod(loader+'\nexport {M,H,from,cut,to,pairs,map,x,bars,FIVE,stateTimes,specs,tiers,lots};');
const cn=t=>new Date(t+8*H).toISOString().slice(0,16).replace('T',' ');
const rules=map(s=>({tick:lots[s].tick,minimum:0,minqty:lots[s].min,maxqty:lots[s].max,maxLever:+specs.find(v=>v.instId===s.slice(0,3)+'-USDT-SWAP').lever}));
const signals=new Map();
for(let t=from;t<to;t+=SPAN){
 const a={},b={};
 for(const s of pairs){
  const l=x[s],qh=bars(l,t,SPAN,32);
  const hour=Array.from({length:100},(_,j)=>l.hour.get(Math.floor(t/H)*H-(100-j)*H));
  const v=Array.from({length:21},(_,j)=>{const u=t-(21-j)*SPAN;return [u,[0,1,2].reduce((n,k)=>n+l.v.get(u+k*FIVE)[5],0)]});
  a[s]=derive(qh,hour,v);b[s]=wider(qh,hour,v);
  // Wider band applies to entries only. Preserve the original hourly exit.
  b[s].trend=a[s].trend;
  assert(a[s].bar===t&&b[s].bar===t&&a[s].volumeRatio!==null);
 }
 signals.set(t,[a,b]);
}
const engines=new Map();
async function choose(minute,net4,cost){
 const key=[minute,net4,cost].join('-');
 if(engines.has(key))return engines.get(key);
 let m=engine.replaceAll('./rules.mjs',local('rules.mjs'));
 if(cost===2)m=change(m,'SL=.0006,F=.0005','SL=.0012,F=.0010');
 if(minute){
  m=change(m,'minuteProtect:d>0','minuteProtect:true');
  m=change(m,'p.minuteProtect&&d>0&&t>p.since','p.minuteProtect&&t>p.since');
 }
 if(net4)m=change(m,"if((px-p.take)*d>=0)return '止盈';","const fx=px*(1-d*SL); if(p.qty*(fx-p.entry)-p.fee-Math.abs(p.qty)*fx*F+p.fund>=4)return '止盈';");
 const obj=minute||net4||cost===2?await mod(m):await import(local('engine.mjs'));
 engines.set(key,obj);return obj;
}
const summary=[],ledger=[];
const names=['云端原规则','空单每分钟保护','净4U主动止盈','分钟保护＋净4U','只放宽区间至40%'];
const num=n=>Number(n.toFixed(5));
async function replay(id,start,cost,to,period){
 const minute=id===1||id===3,net4=id===2||id===3;
 const {cycle,settle,finish,F}=await choose(minute,net4,cost);
 const d=createPaper();d.switchAt=d.start=start-1;d.end=to;d.last=start-1;
 d.latest=map(s=>{const [t,rate]=x[s].f.findLast(v=>v[0]<start);return {t,rate}});
 const ac=Object.values(d.accounts);
 let peak=100,dd=0,minEq=100,exposed=0,lowBuffer=[Infinity,Infinity],insufficient=[new Set(),new Set()];
 let active=false,price={},inds,hasSignal,bar,held=[0,0];
 let firstRisk=null;
 function inspect(a,j,t,stage){
   const keys=Object.keys(a.positions);
   if(!keys.length)return;
   const eq=keys.reduce((v,s)=>{const p=a.positions[s];return v+p.qty*(price[s]-p.entry)},a.cash);
   const need=keys.reduce((v,s)=>v+Math.abs(a.positions[s].qty*price[s])*(+tiers[s].mmr+F),0);
   lowBuffer[j]=Math.min(lowBuffer[j],eq-need);
   if(eq<=need&&!firstRisk)firstRisk={time:cn(t),account:a.kind,stage,eq:num(eq),need:num(need),syms:keys};
 }
 function markTotal(){
  const total=ac[0].eq+ac[1].eq;
  peak=Math.max(peak,total);dd=Math.max(dd,1-total/peak);minEq=Math.min(minEq,total);
 }
 for(let t=start;t<=to;t+=M){
  if(t%SPAN===0&&t<to){bar=t;inds=signals.get(bar)[id===4?1:0];hasSignal=!!(inds.BTCUSDT.side||inds.ETHUSDT.side)}
  if(stateTimes.has(t))for(const [s,rate,px] of stateTimes.get(t)){
   if(active)settle(d,s,t,rate,px);
   d.latest[s]={rate,t};
  }
  const allowed=t>bar&&t<bar+5*M&&hasSignal&&t<to;
  if(!active&&!allowed&&t<to)continue;
  price=map(s=>x[s].m.get(t-M)[4]);
  for(let j=0;j<2;j++){
   const a=ac[j],keys=Object.keys(a.positions);
   if(keys.length)held[j]++;
   inspect(a,j,t,'执行前');
  }
  if(active)exposed++;
  d.last=t;
  if(t===to){d.quotes=map(s=>({price:price[s]}));finish(d,to,'到期');markTotal();break}
  cycle(d,t,inds,price,rules,allowed);
  active=false;
  for(let j=0;j<2;j++){
   const a=ac[j];
   inspect(a,j,t,'执行后');
   if(Object.keys(a.positions).length)active=true;
   for(const s of pairs){
    if(a.positions[s])assert(Math.sign(a.positions[s].qty)===(j?-1:1));
    assert(!(ac[0].positions[s]&&ac[1].positions[s]));
    if(allowed&&a.status[s]==='保证金或数量不符')insufficient[j].add(s+'-'+bar);
   }
  }
  markTotal();
 }
 const trades=[],monthly={},stats=[];
 for(const [j,a] of ac.entries()){
  const pos={};let sum=0,w=0;
  for(const row of a.ledger){
   const [t,s,action,q,fill,fee,fund,net,why]=row;
   assert(row[9]===500&&row[10]===5&&row[11]===100);
   if(net===null){assert(!pos[s]);pos[s]=row;continue}
   const o=pos[s];assert(o&&q===o[3]&&t>o[0]&&Math.abs(net-(q*(fill-o[4])-fee-o[5]+fund))<1e-7);
   delete pos[s];
   if(net4&&why==='止盈')assert(net>=4);
   sum+=net;w+=+(net>0);
   const month=cn(o[0]).slice(0,7);monthly[month]=(monthly[month]||0)+1;
   const line=[period,names[id],cost,a.kind,s,cn(o[0]),cn(t),num(o[4]),num(fill),num(o[5]+fee),num(fund),num(net),why];
   ledger.push(line);trades.push({net,why});
  }
  assert(Object.keys(pos).length===0&&Math.abs(50+sum-a.eq)<1e-7&&w===a.wins);
  stats.push({side:a.kind,trades:a.closed,wins:w,end:num(a.eq),dd:num(a.dd*100),insufficient:insufficient[j].size,buffer:Number.isFinite(lowBuffer[j])?num(lowBuffer[j]):null,inMarket:num(held[j]*M/(to-start)*100)});
 }
 const n=trades.length,w=trades.filter(x=>x.net>0).length,profit=ac[0].eq+ac[1].eq-100,tps=trades.filter(v=>v.why==='止盈');
 const obj={period,firstRisk,name:names[id],cost,n,w,wr:n?num(100*w/n):null,net:num(profit),average:n?num(profit/n):null,dd:num(dd*100),minEq:num(minEq),exposure:num(exposed*M/(to-start)*100),tps:tps.length,minTP:tps.length?num(Math.min(...tps.map(a=>a.net))):null,monthly,stats};
 summary.push(obj);
 if(cost===1&&id===0)console.log(period,n,w,obj.net,firstRisk?.time||'ok',firstRisk?.account||'ok');
}
const windows=[[from,to,'全段'],[cut,to,'时间留出']];
for(let i=7;i<=12;i++){
 const start=Date.UTC(2026,i-1,1)-8*H,stop=Math.min(to,Date.UTC(2026,i,1)-8*H);
 windows.push([start,stop,cn(start).slice(0,7)]);
}
for(const [a,b,label] of windows)for(const cost of [1,2])for(let id=0;id<5;id++)await replay(id,a,cost,b,label);
const orig=JSON.parse(fs.readFileSync(out('summary.json'),'utf8'));
for(const b of orig.summary){
 const a=summary.find(v=>v.period===b.period&&v.name===b.name&&v.cost===b.cost);
 for(const k of ['net','wr','dd','n','w'])assert.equal(a[k],b[k]);
}
const notes='北京时间，2026-07-01 或 2026-10-01 各自空仓起算，另有 7 至 12 月逐月从 50+50 U 独立空仓启动，各月不承接上月盈亏，12 月为不完整月份，到 12-23 10:00。两户各 50 U 不互补。名义 500 U，入场在信号后第 1 至第 4 分钟检查。以分钟收盘标记价为采样近似。单边费率 0.05%、滑点 0.06%，压力组两者均翻倍，历史资金费按前一小时收盘估算。无返佣，未模拟真实强平或订单簿。资金余量按第一档维持保证金加估计平仓费在分钟收盘价执行前后检查，负值之后的模拟路径不代表可执行交易。时间留出段曾用于其他研究，不是未见样本。';
const json=JSON.stringify({notes,checks,summary},null,2)+'\n';
const csv='\ufeff'+[['时段','规则','成本倍数','账户','币种','开仓北京时间','平仓北京时间','模拟开仓成交价','模拟平仓成交价','双边手续费U','资金费U','净盈亏U','平仓原因'],...ledger].map(row=>row.join(',')).join('\r\n')+'\r\n';
for(const [filename,content] of [['risk.json',json],['monthly.csv',csv]]){
 if(process.argv.includes('--save'))fs.writeFileSync(out(filename),content,{flag:'wx'});
 assert.equal(fs.readFileSync(out(filename),'utf8'),content);
 console.log(filename,Buffer.byteLength(content),hash(content));
}
console.log('PASS',summary.length,ledger.length);
