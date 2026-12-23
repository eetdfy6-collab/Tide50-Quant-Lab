// 仅使用本机 BTC 永续历史数据和模拟引擎。示例: node check.mjs [study目录] [--check-data]
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const study = resolve(process.argv.slice(2).find(s=>!s.startsWith('--')) ??
  fileURLToPath(new URL('../../../../../2026-12-18/crypto-trading-framework-skill-okx-1/study/',import.meta.url)));
process.chdir(study); // common.mjs 使用相对路径读取 data 和 bulk
const {market,raw,end,H,DAY,M} = await import(pathToFileURL(join(study,'common.mjs')));
const symbol='BTCUSDT', instId='BTC-USDT-SWAP';
const x=market(symbol,false), tail=market(symbol,true);
const start=end-60*DAY, stop=end+5*DAY;
const at=t=>new Date(t+8*H).toISOString().slice(0,19).replace('T',' ');
const close=(a,b)=>assert(Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<1e-7,`${a} != ${b}`);
assert.equal(at(start),'2026-10-14 00:00:00');
assert.equal(at(stop),'2026-12-18 00:00:00');
for (const field of ['m','hour']) for(const [t,r] of tail[field]) if(t>=end&&t<stop)x[field].set(t,r);

// 逐根检查含趋势预热期的时间、收盘状态和价格范围，并核对小时线聚合。
const warm=start-100*H;
for (let h=warm; h<stop; h+=H){
  let hi=-Infinity, lo=Infinity;
  for(let t=h; t<h+H; t+=M){
    const a=x.m.get(t);
    assert(a&&a[0]===t&&a[5]===1,`分钟标记价缺失或未收盘 ${at(t)}`);
    const [,o,u,l,c]=a;
    assert([o,u,l,c].every(v=>Number.isFinite(v)&&v>0)&&u>=Math.max(o,c)&&l<=Math.min(o,c));
    hi=Math.max(hi,u); lo=Math.min(lo,l);
  }
  const row=x.hour.get(h);
  assert(row&&row[0]===h,`小时线缺失 ${at(h)}`);
  assert.deepEqual(row.slice(0,5),[h,x.m.get(h)[1],hi,lo,x.m.get(h+H-M)[4]]);
}
const fees=new Map();
for(const z of raw(symbol,'f')){
  const t=Number(z.fundingTime),rate=Number(z.realizedRate);
  if(t<start||t>=stop) continue;
  assert(z.instId===instId&&z.instType==='SWAP'&&Number.isFinite(t)&&!fees.has(t));
  assert(z.realizedRate!=null&&String(z.realizedRate).trim()&&Number.isFinite(rate));
  fees.set(t,{t,rate,price:x.hour.get(t-H)[4]});
}
// 本次 BTC 历史样本为 8 小时结算。若原始数据变化，复核后再计算。
for(let t=start;t<stop;t+=8*H)assert(fees.has(t),`缺结算费率 ${at(t)}`);
assert.equal(fees.size,(stop-start)/(8*H));
const coverage={instrument:instId,from:at(start),untilExclusive:at(stop),zone:'UTC+08:00',
  minutes:(stop-start)/M,warmupHours:100,hours:(stop-start)/H,fundingRows:fees.size};
console.log('数据连续性通过',coverage);
if(process.argv.includes('--check-data'))process.exit(0);

import {readFileSync} from 'node:fs';
const src = new URL('../../../outputs/Tide50Cloud/grid.mjs', import.meta.url);
const prod = readFileSync(src,'utf8');
const plan=[['现行止盈0.8%',.008],['止盈0.25%',.0025],['止盈0.4%',.004],['止盈0.6%',.006],['中性退出',.008],['回撤保护',.008]];
async function variant([name,tp]){
 let source=prod.replace('tp:.008,','tp:'+tp+',');
 if(name==='中性退出')source=source.replace("else if(!allow)g.status='仅管理止盈止损';","else if(side===0)exit(g,t,'中性退出');else if(!allow)g.status='仅管理止盈止损';");
 if(name==='回撤保护')source=source.replace("else if(!allow)g.status='仅管理止盈止损';",`else if(p.locked&&d*(price/p.avg-1)<=.0025)exit(g,t,'回撤保护');
  else if(p.locked||d*(price/p.avg-1)>=.005)p.locked=true;
  else if(!allow)g.status='仅管理止盈止损';`);
 const api=await import(name===plan[0][0]?src:'data:text/javascript;base64,'+Buffer.from(source).toString('base64'));
 assert.equal(api.policy.tp,tp);
 if(name==='中性退出'||name==='回撤保护')assert(source.includes(name));
 return {name,api}
}
const variants=await Promise.all(plan.map(variant));
const results=[];const old=JSON.parse(readFileSync(new URL('../grid-final.json', import.meta.url))).results;
const windows=[[start,start+30*DAY,'前30天'],[start+30*DAY,stop,'后35天'],[start+30*DAY,end,'复核30天'],[end,stop,'复核5天']];
for(const [from,to,window] of windows){
 const books=variants.flatMap(({name,api})=>[1,2].map(cost=>({name,api,g:api.createGrid(from,to,cost),active:0})));
 let s;
 for(let t=from;t<to;t+=M){
  if(t%H===0)s=variants[0].api.gridSignal(Array.from({length:100},(_,i)=>x.hour.get(t-(100-i)*H).slice(0,5)));
  const info={...s,t,price:x.m.get(t)[1],rates:fees.has(t)?[fees.get(t)]:[],allow:true};
  for(const b of books){b.api.tickGrid(b.g,info);if(b.g.position)b.active++}
 }
 for(const {g,api,name,active} of books){
  api.endGrid(g,to,'期末模拟结算');api.checkGrid(g);
  const closed=g.ledger.filter(z=>z.net!==null);assert.equal(closed.length,g.closed);assert.equal(g.wins,closed.filter(z=>z.net>0).length);
  const n=g.closed,w=g.wins,loss=closed.filter(z=>z.net<0).length;
  const grossWin=closed.filter(z=>z.net>0).reduce((u,z)=>u+z.net,0),grossLoss=-closed.filter(z=>z.net<0).reduce((u,z)=>u+z.net,0);
  close(g.eq-200,grossWin-grossLoss);
  if(name===plan[0][0]&&window!=='后35天'){
   const a=old.find(r=>r.from===at(from)&&r.cost===g.cost);
   assert(a);close(a.net,g.eq-200);close(a.dd,g.dd);assert.equal(n,a.closed);assert.equal(w,a.wins);
  }
  results.push({name,window,from:at(from),to:at(to),cost:g.cost,n,w,loss,grossWin,grossLoss,dd:g.dd,net:g.eq-200,fees:g.fees,funding:g.funding,active,mins:(to-from)/M,deep:Math.max(...closed.map(z=>z.layer)),stops:closed.filter(z=>z.reason.includes('止损')).length,forced:closed.filter(z=>z.reason.includes('期末')).length});
 }
}
const group=(name,cost,tag,tw)=>{const rows=results.filter(r=>r.name===name&&r.cost===cost&&tw.includes(r.window));const sum=k=>rows.reduce((v,r)=>v+r[k],0);return {name,cost,window:tag,from:rows[0].from,to:rows.at(-1).to,dd:Math.max(...rows.map(r=>r.dd)),deep:Math.max(...rows.map(r=>r.deep)),...Object.fromEntries('n w loss grossWin grossLoss net fees funding active mins stops forced'.split(' ').map(k=>[k,sum(k)]))}};
const all=plan.flatMap(([name])=>[1,2].flatMap(cost=>[...results.filter(r=>r.name===name&&r.cost===cost),group(name,cost,'主表合计30+35',['前30天','后35天']),group(name,cost,'复核合计30+30+5',['前30天','复核30天','复核5天'])]));
const rows=all.map(r=>{const {name,cost,window,from,to,n,w,loss,grossWin,grossLoss,net,dd,fees,funding,active,mins,deep,stops,forced}=r; const f=(v,k=4)=>Number.isFinite(v)?v.toFixed(k):'';
return [name,cost,window,from.slice(0,10),to.slice(0,10),n,w,loss,f(100*w/n,2),f(net),f(net/n),f(grossWin/w),f(grossLoss/loss),f(grossWin/w/(grossLoss/loss)),f(dd*100),f(100*active/mins,2),f(fees),f(funding),deep,stops,forced]});
const out=(f,body)=>writeFileSync(new URL(f,import.meta.url),body);
out('records.json',JSON.stringify({coverage,all},null,2));
const csv='规则,成本倍数,分段,起点含,终点不含,平仓轮数,盈利轮数,亏损轮数,净胜率百分数,净额U,平均每轮U,平均盈利U,平均亏损绝对值U,平均盈亏比,最大分段回撤百分数,持仓时间百分数,手续费U,资金费收支U,最深层数,整轮止损数,期末强制结清轮数';
out('BTC网格75胜率检验.csv','\ufeff'+[csv,...rows.map(r=>r.join(','))].join('\r\n')+'\r\n');
console.log('现行回放已与旧程序逐段核对。');
for(const r of rows)if(!r[2].includes('复核')&&(r[1]===1||r[2].includes('合计')))console.log(r.slice(0,3).join(' '),r.slice(5,16).join(' '));

