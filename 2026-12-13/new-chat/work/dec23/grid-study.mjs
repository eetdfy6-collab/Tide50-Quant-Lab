// 仅使用本机 BTC 永续历史数据和模拟引擎。示例: node grid-replay.mjs [study目录] [--check-data]
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {resolve,join} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const study = resolve(process.argv.slice(2).find(s=>!s.startsWith('--')) ??
  fileURLToPath(new URL('../../../../2026-12-18/crypto-trading-framework-skill-okx-1/study/',import.meta.url)));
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

const {createGrid,tickGrid,endGrid,trendGrid,gridSignal,checkGrid}=await import('./before/grid.mjs');
const results=[];for(const mode of ['base','slope','high','low','follow']){const maxLayers=21; // 首单加 20 次补仓
for(const [from,to] of [[start,start+30*DAY],[start+30*DAY,end],[end,stop]]){
  const books=[1,2].map(cost=>({cost,g:createGrid(from,to,cost),active:0,peak:200,observedDD:0}));
  let side,ema,gate;
  for(let t=from;t<to;t+=M){
    if(t%H===0){
      // 整点 t 仅取 t-100h 到 t-1h 的已收盘小时线。
      const rows=Array.from({length:100},(_,i)=>x.hour.get(t-(100-i)*H).slice(0,5));
      side=trendGrid(rows);ema=gridSignal(rows).ema;
      let old=rows[0][4];for(const r of rows.slice(1,-6))old+=(r[4]-old)*2/21;
      const h=rows.at(-1),vol=rows.slice(-14).reduce((v,r,i)=>v+Math.max(r[2],rows[85+i][4])-Math.min(r[3],rows[85+i][4]),0)/14/h[4];
      gate={base:true,slope:side*(ema-old)>0,high:vol>=.008,low:vol<.008,follow:side*(h[4]-h[1])>0}[mode];
      assert([1,0,-1].includes(side));
    }
    const price=x.m.get(t)[1];
    for(const b of books){
      const g=b.g;
      tickGrid(g,{t,price,side,ema,rates:fees.has(t)?[{...fees.get(t)}]:[],allow:!!g.position||gate});
      assert.equal(g.last,t);
      assert(Number.isFinite(g.eq)&&Number.isFinite(g.dd));
      b.peak=Math.max(b.peak,g.high,g.eq); b.observedDD=Math.max(b.observedDD,1-g.eq/b.peak);
      if(g.position){
        assert(g.position.layers>=1&&g.position.layers<=maxLayers);
        b.active++;
      }
    }
  }
  for(const b of books){
    const {g,cost,active}=b;
    endGrid(g,to,'期末模拟结算');
    assert(!g.position);checkGrid(g);
    const openings=Array(maxLayers).fill(0),deepest=Array(maxLayers).fill(0),exits={};
    let depth=0,wins=0,rounds=0,net=0,stops=0;
    for(const z of g.ledger){
      assert(z.t>=from&&z.t<=to);
      if(z.net===null){
        depth++;
        assert.equal(z.layer,depth);
        assert(depth<=maxLayers);
        openings[depth-1]++;
      }else{
        assert(depth>0&&Number.isFinite(z.net));
        deepest[depth-1]++;
        rounds++; wins+=Number(z.net>0); net+=z.net;
        exits[z.reason]=(exits[z.reason]||0)+1;
        if(z.reason.includes('止损'))stops++;
        depth=0;
      }
    }
    assert.equal(depth,0);
    assert.equal(rounds,g.closed);
    assert.equal(wins,g.wins);
    close(g.eq,200+net);
    assert(g.dd+1e-7>=b.observedDD);
    assert(Number.isFinite(g.fees)&&Number.isFinite(g.funding));
    results.push({mode,from:at(from),untilExclusive:at(to),days:(to-from)/DAY,cost,initial:200,
      equity:g.eq,net:g.eq-200,dd:g.dd,closed:g.closed,wins,
      winRate:rounds?wins/rounds:null,avgNet:rounds?net/rounds:null,
      fees:g.fees,funding:g.funding,exposure:active*M/(to-from),
      maxLayer:openings.findLastIndex(n=>n>0)+1,layerEntries:openings,roundsByMaxLayer:deepest,
      stops,exits});
  }
}
}
const report={coverage,maxLayers:21,notes:[
  '每段及每个成本情景独立重置 200 U。cost=2 表示手续费与滑点均加倍。回撤、胜率与持仓占比为小数。',
  '每分钟开盘标记价观测一次，整点用此前 100 根已收小时线决定方向。区间左闭右开，到期按最后观测价模拟平仓。',
  '资金费使用已结算费率和结算前一小时标记价收盘。未模拟分钟内路径、强平、盘口冲击、采样失败及费率发布延迟。',
  'layerEntries 为各层实际开仓次数，roundsByMaxLayer 按每轮达到的最深层分别计数，数组从第 1 层起。'
],results};
writeFileSync(new URL('./grid-replay.json',import.meta.url),JSON.stringify(report,null,2)+'\n');
