// Node.js 24, offline. Use node events.mjs --save to create files, without args to verify.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const here=file=>new URL(file,import.meta.url);
const hash=b=>createHash('sha256').update(b).digest('hex');
const root=process.env.TIDE_BARS||'inputs/wave100';
const cloud=process.env.TIDE_CODE||'inputs/code';
const loader=path.resolve(root,'run.mjs'), rule=path.resolve(cloud,'rules.mjs');
const src=fs.readFileSync(loader);
const ha=hash(src),hb=hash(fs.readFileSync(rule));
assert.equal(ha,'d51aef7a09d363d1f8d36b59e66b63f343c95803cb3a5b30b0bf93ae1a92ffd9');
assert.equal(hb,'634cd9058de9f5ae4d08eb92434684f9e4e76a734e23adb6158c100f6bb7e13f');
const def=src.toString('utf8').split('function ema(hrs)')[0].replaceAll('./rules.mjs',pathToFileURL(rule).href).replaceAll('import.meta.url',JSON.stringify(pathToFileURL(loader).href));
const {derive,M,H,DAY,SPAN,FIVE,pairs,x,from,cut,to,bars}=await import('data:text/javascript;base64,'+Buffer.from(def+'\nexport {derive,M,H,DAY,SPAN,FIVE,pairs,x,from,cut,to,bars}').toString('base64'));
const cn=t=>new Date(t+8*H).toISOString().slice(0,16).replace('T',' ');
const fmt=(v,k=2)=>Number.isFinite(v)?v.toFixed(k):'—';
const nsum=(v,f)=>v.reduce((a,b)=>a+f(b),0);
const hs=[1,4,12], all=[];
const stages=[['训练',from,cut],['后段',cut,to]];
for(const [stage,begin,end] of stages){
 for(let t=begin;t<end;t+=SPAN){
  for(const symbol of pairs){
   const b=x[symbol];
   const rows=bars(b,t,SPAN,32);
   const hr=Array.from({length:100},(_,i)=>b.hour.get(Math.floor(t/H)*H-(100-i)*H));
   const vols=Array.from({length:21},(_,i)=>{const u=t-(21-i)*SPAN;return [u,nsum([0,1,2],k=>b.v.get(u+k*FIVE)[5])]});
   assert.equal(hr.at(-1)[0]+H,Math.floor(t/H)*H);
   const i=derive(rows,hr,vols);
   assert(i.bar===t&&i.volumeRatio!=null);
   if(!i.side)continue;
   let ema=rows[0][4];
   for(const r of rows.slice(1))ema+=(r[4]-ema)*2/21;
   const d=i.side*(i.close-ema)/i.atr;
   const enter=t+M,px=b.m.get(t)[4];
   const line={stage,symbol,when:t,enter,price:px,ema,atr:i.atr,close:i.close,type:i.entryType==='breakout'?'突破':'回踩',dir:i.side===1?'多':'空',volume:i.volumeRatio,d,kept:d<=2,check:Math.abs(px/i.close-1)<=.005};
   for(const h of hs){
    const exit=enter+h*H;
    if(exit>end)continue;
    const out=b.m.get(exit-M)[4],gross=10000*i.side*(out/px-1);
    const fund=nsum(b.f.filter(([ts])=>ts>enter&&ts<=exit),([ts,rt])=>-10000*i.side*rt*b.hour.get(ts-H)[4]/px);
    line[h]={out,gross,fund,net:gross-22,net2:gross-44};
   }
   all.push(line);
  }
 }
}
const metrics=(rows,h)=>{
 const r=rows.filter(v=>v[h]),n=r.length,w=nsum(r,v=>+(v[h].net>0)),avg=fn=>n?nsum(r,fn)/n:NaN;
 const values=r.map(v=>v[h].net).sort((a,b)=>a-b);
 return {n,w,wr:100*w/n,gross:avg(v=>v[h].gross),net:avg(v=>v[h].net),double:avg(v=>v[h].net2),med:n?(values[Math.floor((n-1)/2)]+values[Math.floor(n/2)])/2:NaN,
 withFund:avg(v=>v[h].net+v[h].fund),feesOnly:avg(v=>v[h].gross-15.5)};
};
let seed=20261224;
const rand=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296};
function paired(rows,start,end){
 const r=rows.filter(v=>v[4]),n=r.length,byDay=Array.from({length:Math.ceil((end-start)/DAY)},()=>[0,0]);
 for(const v of r){const z=byDay[Math.floor((v.when-start)/DAY)];z[0]++;if(!v.kept)z[1]-=v[4].net}
 const boot=[];
 for(let k=0;k<4000;k++){
  let count=0,gain=0;
  for(let i=0;i<byDay.length;i++){
   const [c,g]=byDay[Math.floor(rand()*byDay.length)];gain+=g;count+=c;
  }
  if(count)boot.push(gain/count);
 }
 boot.sort((a,b)=>a-b);
 return [nsum(byDay,v=>v[1])/n,boot[Math.floor(boot.length*.025)],boot[Math.floor(boot.length*.975)]];
}
const events=[['时段','信号北京时间','币种','方向','形态','收盘','EMA20','ATR14','顺势距离D','量比','D不超过2','信号后1分钟偏差不超过0.5%','入场时间','入场标记价',...hs.flatMap(h=>['退出标记价','毛bp','扣22bp','扣44bp','资金费bp'].map(k=>h+'h'+k))]];
for(const a of all)events.push([a.stage,cn(a.when),a.symbol,a.dir,a.type,a.close,fmt(a.ema,8),fmt(a.atr,8),fmt(a.d,8),fmt(a.volume,5),+a.kept,+a.check,cn(a.enter),a.price,...hs.flatMap(h=>a[h]?[a[h].out,...['gross','net','net2','fund'].map(k=>fmt(a[h][k],7))]:['','','','',''])]);
const summary=[['时段','分组','小时','笔数','盈利','净胜率%','毛均bp','扣22bp均值','扣22bp中位数','扣44bp均值','扣22bp加资金费均值','假设65%退手续费均值bp']];
const csv=a=>'\uFEFF'+a.map(r=>r.join(',')).join('\r\n')+'\r\n';
const body=[], comparisons=[], months=[];
const labels=['所有','多','空','突破','回踩','BTC','ETH','D≤2','D>2','突破且D≤2','突破且D>2'];
for(const [stage,start,end] of stages){
 const r=all.filter(v=>v.stage===stage);
 console.log(stage,'raw',r.length,'unconfirmed price at +1min',r.filter(x=>!x.check).length);
 const group={'所有':r,'多':r.filter(v=>v.dir==='多'),'空':r.filter(v=>v.dir==='空'),'突破':r.filter(v=>v.type==='突破'),'回踩':r.filter(v=>v.type==='回踩'),'BTC':r.filter(v=>v.symbol==='BTCUSDT'),'ETH':r.filter(v=>v.symbol==='ETHUSDT')};
 for(const tag of ['多','空'])for(const ty of ['突破','回踩'])group[tag+ty]=group[tag].filter(v=>v.type===ty);
 for(const sym of ['BTC','ETH'])for(const tag of ['多','空'])group[sym+tag]=group[sym].filter(v=>v.dir===tag);
 group['D≤2']=r.filter(v=>v.kept);group['D>2']=r.filter(v=>!v.kept);
 group['突破且D≤2']=group['突破'].filter(v=>v.kept);group['突破且D>2']=group['突破'].filter(v=>!v.kept);
 const free={},unique=r.filter(v=>{if(v.enter<(free[v.symbol]||0))return false;free[v.symbol]=v.enter+4*H;return true});
 group['同币4小时去重']=unique;
 group['延迟1分钟偏差合格']=r.filter(v=>v.check);
 for(const [tag,u] of Object.entries(group)){
  const results=hs.map(h=>metrics(u,h));
  for(const [index,k] of results.entries())summary.push([stage,tag,hs[index],k.n,k.w,...[k.wr,k.gross,k.net,k.med,k.double,k.withFund,k.feesOnly].map(v=>fmt(v,4))]);
  const [k,a,b]=results;
  if(labels.includes(tag))body.push('|'+[stage,tag,k.n,a.n,b.n,fmt(k.net),fmt(a.net),fmt(b.net),fmt(a.wr,1),fmt(a.med),fmt(a.double),fmt(a.withFund)].join('|')+'|');
 }
 for(const tag of ['所有','突破','同币4小时去重','延迟1分钟偏差合格']){
  const u=group[tag],a=metrics(u,4),keep=metrics(u.filter(v=>v.kept),4),skip=metrics(u.filter(v=>!v.kept),4),gain=paired(u,start,end);
  assert(a.n===keep.n+skip.n&&a.w===keep.w+skip.w);
  const line='|'+[stage,tag,a.n,keep.n,fmt(a.net),fmt(keep.net),skip.w,skip.n-skip.w,fmt(gain[0]),fmt(gain[1])+' 至 '+fmt(gain[2])].join('|')+'|';
  comparisons.push(line);console.log(line);
 }
 for(const month of Array.from(new Set(r.map(v=>cn(v.when).slice(0,7))))){
  const v=r.filter(v=>cn(v.when).startsWith(month));
  const a=metrics(v,4),b=metrics(v.filter(q=>q.kept),4),skip=metrics(v.filter(q=>!q.kept),4);
  months.push('|'+[month,a.n,b.n,fmt(a.net),fmt(b.net),fmt(-nsum(v.filter(v=>!v.kept&&v[4]),v=>v[4].net)/a.n)].join('|')+'|');
 }
}


const extra=[];
for(const [stage,begin,end] of stages){
 const r=all.filter(v=>v.stage===stage&&v[4]);
 for(const [name,u] of [['全部',r],['过滤后',r.filter(v=>v.kept)],['过滤后剔除12月',r.filter(v=>v.kept&&cn(v.when).slice(0,7)!=='2026-12')]]){
  if(name.includes('12')&&stage==='训练')continue;
  const q=metrics(u,4);
  const top=Math.max(...u.map(a=>a[4].net)),rest=(nsum(u,a=>a[4].net)-top)/(u.length-1);
  const signed=u.reduce((s,z)=>s+z[4].gross,0)/u.length;
  extra.push('|'+[stage,name,u.length,fmt(signed),fmt(q.net),fmt(q.feesOnly),fmt(q.withFund),fmt(top),fmt(rest)].join('|')+'|');
 }
}
const report=[
 '# 100 倍波段研究 · 入场信号能否经受交易成本',
 '',
 '固定时间观察没有显示稳定的方向优势。首段的 4 小时平均毛收益连 0 都不到，后段转正却仍不足以覆盖双边 22 个基点的成本。只保留距均线不远的信号，后段的优势主要出现在 12 月，删掉 12 月就转负。暂不采用简单距离过滤。',
 '',
 '## 范围与事前规则',
 '',
 '复用本机 OKX BTC、ETH USDT 永续标记价和交易量，直接调用云端源文件的 derive 函数。训练段是北京时间 2026 年 7 月 1 日 00:00 至 10 月 1 日 00:00 前，后段是 10 月 1 日 00:00 至 12 月 23 日 10:00 前。每段仅纳入可在段内完成持有的事件。后段曾在其他研究中用过，属于时间分组复查，不能作为全新样本外证据。',
 '',
 '单一过滤假设在读出结果前固定。以多头为 +1、空头为 −1，在 15 分钟收盘时计算 D＝方向 ×（标记收盘价 − EMA20）÷ ATR14。按规则原样用最近 32 根已收盘 15 分钟线，第一根收盘价为 EMA 初值，ATR 取最后 14 根真实波幅的简单均值。D > 2 记为价格延伸过远。无其他阈值扫描。主观察 4 小时，1 和 12 小时只做反证。',
 '',
 '原始候选指已通过价格形态与成交量验证的信号。训练段 95 个、后段 133 个。共 225 个突破和 3 个首次回踩，不能用这 3 个估计回踩的胜率。228 个信号延迟 1 分钟后，标记价相对信号收盘偏离均未超过 0.5%。原始信号允许相互重叠，不检查资金、同币已有仓位、限流或杠杆资格。',
 '',
 '## 按币种、方向、形态分组',
 '',
 '表内收益均使用基点 bp，100 bp 为 1%。H 小时净收益＝方向 ×（延迟 1 分钟后的第 H 小时标记价 ÷ 入场标记价 − 1）× 10000 − 22。标记价均取截至该时点已结束的最后一分钟收盘。每边按 5 bp 手续费、6 bp 滑点近似，成本按入场名义额固定计算。双倍成本改扣 44 bp。最后一列计入历史资金费，按结算前一小时的收盘标记价估算，入场时刻不计，离场时刻计入。',
 '',
 '|阶段|组别|1h 样本|4h 样本|12h 样本|1h 净均|4h 净均|12h 净均|4h 净胜率 %|4h 中位数|4h 双倍成本|4h 含资金费|',
 '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',...body,
 '',
 '## 排除 D 大于 2 的信号，能否实质改善结果',
 '',
 '比较同一批 4 小时足期信号。保留组按保留笔数计算均值。配对增量将被过滤的信号计为不交易，收益为零，分母始终是原信号数。正增量可能仅仅说明少做几笔亏损单，仍须核对保留组的净均值。净盈利判断严格大于零。',
 '',
 '|阶段|范围|原信号|保留|原均值|保留均值|错过盈利|跳过非盈利|每原信号配对增量|95% 区间|',
 '|---|---|---:|---:|---:|---:|---:|---:|---:|---|',...comparisons,
 '',
 '按北京时间信号日成组，对包含无交易日的日历天有放回抽样 4,000 次，取增量的 2.5% 和 97.5% 分位数，固定伪随机种子 20261224。同日 BTC 和 ETH 一起抽样，跨日依赖仍可能低估误差。同币去重按时间先后接受首个信号，在 4 小时持有期内跳过其他同币信号，然后在同一子集比较是否过滤。该子集只用于检查重叠偏差。',
 '',
 '## 盈利是否集中',
 '',
 '|阶段|分组|4h 数量|毛均|净均|退 65% 手续费|含资金费|最大单笔|去掉最大单笔后净均|',
 '|---|---|---:|---:|---:|---:|---:|---:|---:|',...extra,
 '',
 '假定退回双边手续费 10 bp 中的 65%，保留双边滑点 12 bp，等价于扣 15.5 bp。该列独立计算，不同时加入资金费。返还没有实际到账。',
 '',
 '|信号月|足 4h 信号|保留数|原净均|保留净均|每原信号配对增量|',
 '|---|---:|---:|---:|---:|---:|',...months,
 '',
 '分月使用信号月份。只在两段分界和数据末尾截断，普通月末信号允许持有到下月。12 月只有 23 日 10 时以前的数据。对新信号的前瞻观察应继续保留所有被过滤的机会，检验回踩样本能否积累、距离过滤能否在其他月份复现。',
 '',
 '## 解释限制与复算',
 '',
 '本表隔离方向信号，不运行原止损、止盈、保护、强平或到期处置，忽略原资金限制和不同交易之间的占用冲突。不能把重叠信号按 500 U 相加当作账户收益、最大回撤或真实订单。相同历史样本反复研究会产生选择偏差。',
 '',
 '本地执行 node events.mjs 验证三份输出，只有显式加 --save 且文件不存在时才写入。默认加载 '+root+' 和 '+cloud+'。文件 [逐信号明细](signals.csv) 和 [扩展分组](groups.csv) 可供复核。重新复算可用 TIDE_BARS、TIDE_CODE 指向同版数据与云端代码。本脚本未修改源文件。',
 '',
 '行情读入脚本 SHA-256 为 '+ha+'。信号源文件 SHA-256 为 '+hb+'。'
].join('\n')+'\n';
for(const [name,data] of [['signals.csv',csv(events)],['groups.csv',csv(summary)],['入场事件研究.md',report]]){
 if(process.argv.includes('--save'))fs.writeFileSync(here(name),data,{flag:'wx'});
 const readback=fs.readFileSync(here(name));
 assert.equal(readback.toString('utf-8'),data);
 console.log(name,readback.length,hash(readback));
}
console.log(extra.join('\n'));
console.log('PASS',events.length-1,summary.length-1);
