// Independent original-exit and first executable stop replay, no network or account methods.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
const root=fileURLToPath(new URL('./',import.meta.url)), p0=path.resolve(root,'../..');
const study=path.resolve(process.argv[2]??path.resolve(root,'../../../../../../../../../../2026-12-18/crypto-trading-framework-skill-okx-1/study'));
const read=f=>JSON.parse(fs.readFileSync(path.join(p0,f),'utf8'));
process.chdir(study);
const {market,pairs,H,M,DAY,end,rules}=await import(pathToFileURL(path.join(study,'common.mjs')));
const C=end+5*DAY,span=15*M,sl=.0006,fee=.0005,N=150;
const beijing=t=>t?new Date(t+8*H).toISOString().slice(0,19).replace('T',' '):'';
const ok=(a,b,k='')=>assert(Math.abs(a-b)<1e-7,[k,a,b].join(' '));
const stages={history:'历史59天',recent:'近期130小时',hold:'更早13天'};
const initial=Object.keys(stages).map(stage=>{
 const {lo,hi,results}=read(stage+'.json');
 const list=results.filter(r=>r.id==='FXG'&&r.cost===1&&r.delay===0&&r.capital===100);
 assert.equal(list.length,1);
 return {stage,lo,hi,...list[0]}
});
function step(x,t,up){
 // Integer arithmetic on the same JS decimal string as the ledger.
 const parts=y=>{const [p,e='0']=String(y).split('e'),[a,b='']=p.split('.');return [BigInt(a+b),b.length-Number(e)]};
 const [a,b]=parts(x),[c,d]=parts(t),l=Math.max(b,d,0);
 const v=a*10n**BigInt(l-b),u=c*10n**BigInt(l-d);
 return Number(String((up?(v+u-1n)/u:v/u)*c)+'e'+(-d));
}
function group(arr,t){
 assert(arr.every((a,j)=>a&&a[0]===t+j*M&&a[5]===1&&a[2]>=Math.max(a[1],a[4])&&a[3]<=Math.min(a[1],a[4])&&a[3]>0),'Invalid OHLC '+beijing(t));
 return [t,arr[0][1],Math.max(...arr.map(a=>a[2])),Math.min(...arr.map(a=>a[3])),arr.at(-1)[4]];
}
const rows=[];
for(const sym of pairs){
 const info=market(sym,false),tail=market(sym,true),mins=info.m,hours=info.hour;
 for(const name of ['m','hour'])for(const [t,a] of tail[name])if(t>=end)info[name].set(t,a);
 const s=sym.slice(0,-4),get=(file)=>read('data/'+s+'-'+file+'.json');
 for(const m of [...get('m'),...read('../data/'+s+'-m.json')])mins.set(m[0],m);
 for(const h of get('warm'))hours.set(h[0],h);
 const roll=(t,n)=>group(Array.from({length:n},(_,j)=>mins.get(t+j*M)),t);
 const holdLo=initial.find(a=>a.stage==='hold').lo;
 for(const [lo,hi] of [[holdLo,holdLo+7*DAY],[C,C+130*H]])
   for(let t=lo;t<hi;t+=H)hours.set(t,roll(t,60));
 const rates=info.f.filter(([t])=>t<C).concat(read('../data/'+s+'-f.json').filter(([t])=>t>=C));
 assert(rates.every(([t,r],j)=>Number.isFinite(r)&&(!j||t>rates[j-1][0])));
 const tick=rules[sym].tick;
 for(const {trades,stage,lo,hi} of initial)for(const [id,tr] of trades.entries()){
  if(tr.s!==sym)continue;
  const a=tr.start,b=tr.end,d=tr.side==='long'?1:-1,e=tr.entry,q=d*N/e,n=N*fee;
  assert(a===tr.origin&&!(a%span)&&!(b%M)&&a>=lo&&b<hi&&b>a);
  ok(e,mins.get(a)[1]*(1+d*sl),'entry');
  const candles=Array.from({length:15},(_,k)=>roll(a-(15-k)*span,15));
  let atr=0;for(let j=1;j<15;j++)atr+=Math.max(candles[j][2],candles[j-1][4])-Math.min(candles[j][3],candles[j-1][4]);
  atr/=14;
  const signalClose=candles.at(-1)[4],dist=Math.max(.008,Math.min(.02,2*atr/signalClose));
  const stop0=step(e*(1-d*dist),tick,d>0),target=step(e*(1+2*d*dist),tick,d<0);
  const settles=new Map(rates.filter(([t])=>a<t&&t<=b).map(([t,r])=>[t,-q*r*hours.get(t-H)[4]]));
  let stop=stop0,active=0,fin=0,touched=null,check=null;
  function pnl(px){
    const exit=px*(1-d*sl),fees=n+Math.abs(q)*exit*fee,net=q*(exit-e)-fees+fin;
    return {exit,fees,net,fin};
  }
  for(let t=a;t<=b;t+=M){
   const m=mins.get(t);
   const [,o,u,l]=m;
   assert(m&&m[0]===t&&m[5]===1&&u>=Math.max(m[4],o)&&l<=Math.min(m[4],o)&&l>0);
   fin+=settles.get(t)||0;
   // Only use the opening sample or already closed 15-minute bar. Never ratchet from intraminute high/low.
   const trigger=t===a?null:d>0?o:(t%span===0?mins.get(t-M)[4]:null);
   if(!active&&trigger!==null&&d*(trigger/e-1)>=dist){
    const flat=(q*e+n-fin)/((q-Math.abs(q)*fee)*(1-d*sl));
    const adj=step(e*(1+d*Math.max(.0025,(flat/e-1)*d+.0011)),tick,d>0);
    if((adj-stop)*d>0){stop=adj;active=t}
   }
   // Reconstruct original end independently. At the original end only the opening quote exists.
   const onOpen=(o-stop)*d<=0;
   let why='';
   if(t>a){
    if(onOpen)why=active?'移动止损':'止损';
    else if((o-target)*d>=0&&pnl(o).net>=4)why='止盈';
    else {
     const hour=Math.floor(t/H)*H,win=Array.from({length:24},(_,j)=>hours.get(hour-(24-j)*H));
     const high=Math.max(...win.map(r=>r[2])),low=Math.min(...win.map(r=>r[3]));
     const level=(win.at(-1)[4]-(high+low)/2)/Math.max(1e-12,high-low);
     if(level*d<-.15)why='小时区间反向';
     else if(t-a>=12*H)why='持仓超时';
    }
   }
   if(why||t===b){
    assert.equal(t,b,'original exit time');assert.equal(why,tr.why,'original exit reason');
    check=pnl(o);
    for(const [k,key] of [['exit','exit'],['fees','fee'],['net','net'],['fin','fund']])ok(check[k],tr[key],key);
   }
   if(!touched){
    const extreme=d>0?l:u;
    if(onOpen||t<b&&d*(extreme-stop)<=0){
     const px=onOpen?o:stop;
     touched={t,stop,active,onOpen,source:onOpen?(o===stop?'开盘恰触':'开盘越线'):'分钟内触线',o,u,l,extreme:onOpen?null:extreme,px,alsoTP:!onOpen&&d*((d>0?u:l)-target)>=0&&pnl(d>0?u:l).net>=4,...pnl(px)};
    }
   }
  }
  assert(check);
  if(tr.why.includes('止损'))assert(touched);
  const x=touched??{t:b,source:'原时点平仓',stop,active,o:mins.get(b)[1],extreme:null,px:mins.get(b)[1],...check};
  assert(x.t<=b&&(!x.active||x.active<=x.t));
  if(x.t===b)ok(tr.net,x.net);
  ok(x.fin,[...settles].reduce((v,[t,f])=>v+(t<=x.t?f:0),0),'new funding');
  rows.push({stage,id:id+1,sym,d,a,b,q,e,signalClose,atr,dist,tick,stop0,target,oldReason:tr.why,oldExit:tr.exit,oldFund:tr.fund,oldFee:tr.fee,oldNet:tr.net,
    hit:touched?x.active?'移动止损':'初始止损':'未触线',...x,
    changed:x.t<b,delta:x.net-tr.net,oldWin:tr.net>0,newWin:x.net>0});
 }
}
for(const {stage,trades,eq,w} of initial){
 const rs=rows.filter(r=>r.stage===stage);
 assert.equal(rs.length,trades.length);ok(rs.reduce((x,r)=>x+r.oldNet,100),eq);assert.equal(rs.filter(r=>r.oldWin).length,w);
}
rows.sort((a,b)=>a.a-b.a||a.id-b.id);
const file=(name,body)=>fs.writeFileSync(path.join(root,name),body,'utf8');
file('details.json',JSON.stringify(rows,null,2));
const csv=(name,arr)=>file(name,'\ufeff'+[Object.keys(arr[0]).join(','),...arr.map(a=>Object.values(a).map(n=>typeof n==='number'?+n.toFixed(12):n).join(','))].join('\r\n')+'\r\n');
csv('逐笔止损审计.csv',rows.map(r=>({
 '区间':stages[r.stage],'原平仓序号':r.id,'币种':r.sym,'方向':r.d>0?'多':'空','入场北京时间':beijing(r.a),'原平仓北京时间':beijing(r.b),'原平仓原因':r.oldReason,
 '标记价信号收盘':r.signalClose,'15分钟ATR14':r.atr,'初始距离%':r.dist*100,'报价单位':r.tick,'原开仓成交价':r.e,'有符号数量':r.q,'初始止损价':r.stop0,'2R目标价':r.target,'原平仓成交价':r.oldExit,'原双边手续费U':r.oldFee,'原净资金费U':r.oldFund,'原净额U':r.oldNet,
 '有效移动保护开始':beijing(r.active),'止损状态':r.hit,'首次触线情况':r.source,'触线所属分钟或原平仓时间':beijing(r.t),'该分钟开盘价':r.o,'首触分钟高':r.onOpen?'':r.u??'', '首触分钟低':r.onOpen?'':r.l??'','同分钟区间也覆盖止盈条件':r.alsoTP?'是':'否','分钟内触发时的不利极值':r.extreme,'当时有效止损':r.stop,'模拟执行参考价':r.px,'含滑点退出价':r.exit,'新双边手续费U':r.fees,'新净资金费U':r.fin,'新净额U':r.net,'差异U':r.delta,'提前退出':r.changed?'是':'否','盈亏翻转':r.oldWin===r.newWin?'无':r.newWin?'亏转盈':'盈转亏'
})));
const metrics=group=>{
 const n=group.length,select=f=>group.filter(f).length,sum=k=>group.reduce((s,a)=>s+a[k],0);
 return {笔数:n,原盈利笔数:select(r=>r.oldWin),调整后盈利笔数:select(r=>r.newWin),原净额U:sum('oldNet'),调整净额U:sum('net'),差异U:sum('delta'),早于原平仓前一分钟:select(r=>r.b-r.t>M),原平仓前一分钟:select(r=>r.b-r.t===M),提前初始止损:select(r=>r.changed&&r.hit==='初始止损'),提前移动止损:select(r=>r.changed&&r.hit==='移动止损'),原时点开盘触线:select(r=>r.onOpen),盈转亏:select(r=>r.oldWin&&!r.newWin),亏转盈:select(r=>!r.oldWin&&r.newWin),原减新资金费收支U:sum('oldFund')-sum('fin'),手续费变化U:sum('fees')-sum('oldFee')};
};
const report=[];
for(const stage of [...Object.keys(stages),'all']){
 const set=stage==='all'?rows:rows.filter(r=>r.stage===stage);
 for(const [title,f] of [['全部',r=>true],['做多',r=>r.d>0],['做空',r=>r.d<0],['提前触发初始止损',r=>r.changed&&r.hit==='初始止损'],['提前触发移动止损',r=>r.changed&&r.hit==='移动止损'],...['止盈','止损','移动止损','持仓超时'].map(name=>['原'+name,r=>r.oldReason===name])]){
  const z=metrics(set.filter(f));if(z.笔数)report.push({样本:stages[stage]||'三区间合计',分类:title,...z});
 }
}
csv('止损对照汇总.csv',report);
console.table(report.filter(x=>x.分类==='全部'||x.样本==='三区间合计'));
console.log('checked',rows.length,'old/executions and stop pathways',rows.filter(r=>r.changed).length,'earlier');

const f=x=>(x>0?'+':'')+x.toFixed(4);
const flips=rows.filter(r=>r.oldWin&&!r.newWin);
assert.equal(flips.length,4);assert(flips.every(r=>r.oldReason==='止盈'&&r.hit==='初始止损'));
assert(!rows.some(r=>r.alsoTP));
assert(rows.filter(r=>r.changed).length===102&&rows.filter(r=>r.onOpen).length===0);
const reportLines=[
 '# 分钟内触及止损后，原有收益能剩多少',
 '',
 '**三段净额简单相加从 +26.2135 U 降到 +7.6231 U，少 18.5904 U。** 净胜笔数却从 67 增至 71。四笔原来达到主动止盈的交易，持仓期间更早触及当时有效的初始止损。四笔合计由 +18.8766 U 变为 −8.2053 U，仅此一项就少 27.0819 U。其他交易部分抵消了下降。',
 '',
 '固定采用 FXG 共享本金 100 U 的普通成本、零额外延迟开仓记录。北京时间 2026 年，历史段 10 月 20 日至 12 月 18 日，近期段 12 月 18 日至 12 月 23 日 10 时，更早段 10 月 1 日至 10 月 14 日。未注明时刻的边界为零时，含起点不含终点。各段独立重置，10 月 14 日至 10 月 20 日不在样本中。合计不能视为连续账户的收益率。',
 '',
 '| 样本 | 笔数 | 原净胜 | 对照净胜 | 初始止损先触 | 移动止损先触 | 原净额 U | 对照净额 U | 差额 U |',
 '|---|---:|---:|---:|---:|---:|---:|---:|---:|',
 ...report.filter(x=>x.分类==='全部'||x.样本==='三区间合计'&&['做多','做空'].includes(x.分类)).map(x=>'| '+[x.分类==='全部'?x.样本:x.样本+' · '+x.分类,x.笔数,x.原盈利笔数,x.调整后盈利笔数,x.提前初始止损,x.提前移动止损,f(x.原净额U),f(x.调整净额U),f(x.差异U)].join(' | ')+' |'),
 '',
 '102 笔在原平仓前已触线。60 笔的首次触线发生在原平仓前一分钟，另 42 笔还要更早。移动止损提前触线的 38 笔中，8 笔由亏转盈。模拟在止损线按固定滑点成交，可能比真实跳价有利。原普通止损、原移动止损和原持仓超时三组净额分别变动 +5.5412、+5.1385 和 −2.1883 U。',
 '',
 '## 四笔由盈转亏的原主动止盈',
 '',
 '| 币种方向 | 开仓时间 | 首触分钟起点 | 原结算时间 | 初始止损 | 原净额 U | 对照净额 U | 差额 U |',
 '|---|---|---|---|---:|---:|---:|---:|',
 ...flips.map(r=>'| '+[r.sym+(r.d>0?' 多':' 空'),beijing(r.a),beijing(r.t),beijing(r.b),r.stop0,f(r.oldNet),f(r.net),f(r.delta)].join(' | ')+' |'),
 '',
 '## 计算与核验',
 '',
 '1. 用本地 OKX 永续分钟标记价、合约报价单位、结算费率、原 FXG 逐笔账本独立重建。按原开仓方向和时间固定 150 U 名义金额，开仓和退出均收单边 0.05% 手续费，成交价相对参考价向不利方向加 0.06% 滑点。逐笔重建原退出时点和原因，开仓价、平仓价、手续费、资金费及净额最大容许绝对误差为 0.0000001，138 笔全部通过。',
 '2. 初始止损距离为 2 × 已收 15 分钟 ATR14 ÷ 信号收盘价，限制在 0.8% 至 2%。用滑点后的入场价算止损，多单向上取整至报价单位，空单向下。达到 1R 时，只按原信号规则首次移动保护，多单用每分钟开盘标记价，空单用已收 15 分钟收盘价。保护距离取 0.25% 与计入当时资金费、双边手续费及退出滑点后的保本距离再加 0.11% 二者较大值。没有用该分钟有利极值激活移动止损，也没有用未来止损价格回扫历史。',
 '3. 原退出以前每根分钟线先查开盘价，若已越线按开盘价，否则多单看最低、空单看最高。若首次触及有效止损，取该止损为执行参考价并计退出滑点。原平仓分钟只看开盘，不使用平仓后的高低点。开盘越线首先触发的交易为 0 笔。所有提前退出的首触分钟，均未同时覆盖原 2R 和净赚 4 U 的主动止盈条件。未改动止盈的观察频率。原账本后续订单维持原时间和规模，不让释放的仓位再进场。',
 '4. 用上个完整小时收盘标记价乘有符号数量和已结费率的相反数计入资金费。只计开仓之后至模拟退出时刻（含）发生的结算，先过账再检查止损。按成交后价格计算净额，不重复扣滑点。逐笔时间是触线所属分钟的起点，无法确定秒级成交时刻。首触时使用的标记价无法验证真实订单簿上的成交、跳价、深度和流动性，实际净额可能更低。固定队列对照不推断再投资、强平或新策略实际权益曲线。',
 '',
 '## 复算',
 '',
 '在本目录运行 `node audit.mjs`，默认使用项目本地行情目录，也可将 study 目录的绝对路径作为首个参数。依赖上级 p0 文件夹中的 history.json、recent.json、hold.json、历史补充数据和 regimes/data。脚本只重建本目录输出。',
 '',
 '[逐笔止损审计](逐笔止损审计.csv) · [分方向与退出原因汇总](止损对照汇总.csv) · [完整精度数据](details.json) · [本地复算脚本](audit.mjs)'
];
file('分钟内止损审计.md',reportLines.join('\n')+'\n');

