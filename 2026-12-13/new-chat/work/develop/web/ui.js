'use strict';
const $=id=>document.getElementById(id);
const f=(n,d=2)=>n==null?'—':n.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const sign=(n,d=2)=>n==null?'—':(n>0?'+':'')+f(n,d);
const color=n=>n>0?'up':n<0?'down':'';
const pct=(n,d=2)=>f(n*100,d)+'%';
const price=n=>f(n,n<10?5:n<100?3:2);
const text=(id,t)=>$(id).textContent=t;
const date=(t,full=false)=>new Date(t+28800000).toISOString().replace('T',' ').slice(full?0:5,full?19:16);
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const row=items=>'<tr>'+items.map(x=>'<td>'+x+'</td>').join('')+'</tr>';
const empty=(n,t)=>'<tr><td colspan="'+n+'" class="empty">'+t+'</td></tr>';
const pill=(d,a='偏多',b='偏空')=>'<span class="pill '+(d<0?'short':'')+'">'+(d>0?a:b)+'</span>';
const stat=(label,value,hint,c='')=>'<div class="stat"><div class="label">'+label+'</div><strong class="'+c+'">'+value+'</strong><small>'+hint+'</small></div>';
const coins={BTC:['₿','#e7922e'],ETH:['Ξ','#6278c2'],BNB:['◇','#cea128'],SOL:['≋','#6951b6'],XRP:['X','#34404a']};
function symbol(s){
 const coin=s.slice(0,-4),[icon,bg]=coins[coin];
 return '<span class="symbol"><span class="coin" style="background:'+bg+'">'+icon+'</span><span>'+coin+'<small> /USDT</small></span></span>';
}
function mini(points){
 const lo=Math.min(...points),hi=Math.max(...points);
 const d=points.map((v,i)=>(i?'L':'M')+(2+i*82/(points.length-1)).toFixed(1)+' '+(25-22*(v-lo)/(hi-lo||1)).toFixed(1)).join('');
 return '<svg class="spark" width="86" height="28" viewBox="0 0 86 28"><path d="'+d+'" stroke="'+(points.at(-1)>=points[0]?'#138c70':'#d25b69')+'" stroke-width="1.7" stroke-linejoin="round" fill="none"/></svg>';
}
function chart(id,values){
 const el=$(id); if(!el.clientWidth)return;
 if(!values.length){el.innerHTML='<div class="caption">首次同步后开始记录权益。</div>';return;}
 const w=Math.max(260,el.clientWidth-36),h=id==='curve'?166:248;
 const x=i=>12+i*(w-101)/Math.max(1,values.length-1);
 let lo=Math.min(...values.map(v=>v[1])),hi=Math.max(...values.map(v=>v[1]));
 const pad=Math.max(.1,(hi-lo)*.12);lo-=pad;hi+=pad;
 const y=v=>12+(hi-v)/(hi-lo)*(h-45);
 const ink='#07816b';
 let s='<defs><linearGradient id="fill'+id+'" x2="0" y2="1"><stop stop-color="'+ink+'" stop-opacity=".19"/><stop offset="1" stop-color="'+ink+'" stop-opacity=".01"/></linearGradient></defs>';
 for(let i=0;i<5;i++){
  const v=hi-(hi-lo)*i/4,yp=y(v);
  s+='<path d="M12 '+yp+'H'+(w-82)+'" stroke="#e5eceb" stroke-dasharray="4 4"/><text x="'+(w-76)+'" y="'+(yp+4)+'">'+f(v)+'</text>';
 }
 const n=values.length-1;
 const path=values.map(([t,v],i)=>(i?'L':'M')+x(i).toFixed(2)+' '+y(v).toFixed(2)).join('');
 s+='<path d="'+path+'L'+x(n)+' '+(h-33)+' H12Z" fill="url(#fill'+id+')"/><path d="'+path+'" fill="none" stroke="'+ink+'" stroke-width="1.8"/><circle cx="'+x(n)+'" cy="'+y(values[n][1])+'" r="4" fill="'+ink+'"/>';
 const k=Math.min(n,Math.max(1,Math.floor((w-90)/142)));
 for(let j=0;j<=k;j++){
   const i=Math.round(j*n/(k||1));
   s+='<text text-anchor="'+(j?'middle':'start')+'" x="'+x(i)+'" y="'+(h-7)+'">'+date(values[i][0]).slice(0,id==='curve'?11:5)+'</text>';
 }
 s+='<g visibility="hidden"><line y1="8" y2="'+(h-30)+'" stroke="#50766f"/><rect x="4" y="3" width="184" height="26" fill="#103e3b" rx="5"/><text x="13" y="20" fill="white"></text></g>';
 el.innerHTML='<svg class="chart" role="img" aria-label="权益历史走势" viewBox="0 0 '+w+' '+h+'" fill="#667d7b" font-size="11">'+s+'</svg>';
 const svg=el.firstChild,g=svg.lastChild;
 svg.onpointermove=e=>{
  const i=Math.max(0,Math.min(n,Math.round(((e.clientX-svg.getBoundingClientRect().left)-12)/(w-101)*n)));
  g.setAttribute('visibility','visible');g.setAttribute('transform','translate('+x(i)+',0)');
  let left=x(i)+190>w?-190:0;
  for(const a of [g.children[1],g.children[2]])a.setAttribute('transform','translate('+left+',0)');
  g.lastChild.textContent=date(values[i][0])+'   '+f(values[i][1])+' USDT';
 };
 svg.onpointerleave=()=>g.setAttribute('visibility','hidden');
}
let live=null,bt=null,historyTab=false,logs=false,closed=false,offline=false,loading=false;
function trades(){
 $('logs').hidden=historyTab;
 $('logs').classList.toggle('selected',logs);
 $('fills').classList.toggle('selected',!logs);
 $('events').hidden=!logs;$('list').hidden=logs;$('csv').hidden=logs;
 $('csv').href=historyTab?'replay.csv':'trades.csv';
 const src=historyTab?bt:live;if(!src)return;
 $('trades').innerHTML=src.trades.map(r=>row([date(Date.parse(r.time.replace(' ','T')+'Z'),true),r.symbol,r.action,r.quantity,
   r.price==null?'—':price(r.price),f(r.fee,4),'<span class="'+color(r.net)+'">'+sign(r.net,4)+'</span>',esc(r.reason)])).join('')||empty(8,'暂时没有交易记录');
 $('events').innerHTML=live?.events.map(([t,v])=>'<div><time>'+date(t,true)+'</time>'+esc(v)+'</div>').join('')||'<div class="empty">暂无策略事件</div>';
 text('foot',logs?'显示最近 30 条事件':historyTab||live.mode==='paper'?'显示最近 100 条，平仓净损益含开平手续费、滑点和资金费。':'实际成交明细、手续费、资金费与最终损益以币安账单为准。');
}
function render(){
 if(!live)return;
 const a=live,c=a.config,md=a.mode,eq=a.equity;
 const stale=a.updated&&Date.now()-a.updated>Math.max(c.poll_seconds*2500,90000);
 const ok=!offline&&!closed&&!stale&&a.status==='ok',blocked=a.halt||a.brake||a.paused;
 text('mode',{paper:'本地模拟',demo:'币安测试网',live:'实盘 · 真实资金'}[md]);
 $('mode').className='chip '+md;
 text('pause',a.paused?'恢复开仓':'暂停开仓');$('pause').disabled=offline||closed||!!a.halt;
 text('health',closed?'已请求停止':offline?'本机服务断开':ok?blocked?'暂停开仓':'策略运行中':a.status==='wait'?'连接币安中':'交易暂停');
 $('health').className=ok&&!blocked?'ok':(!ok&&a.status!=='wait'?'error':'');
 text('updated',a.updated?'上次同步 '+date(a.updated,true):'等待首次行情同步');
 const warning=closed?'程序正在停止。请在币安核对未平仓位及保护单。':offline?'无法连接本机程序。以下为上次数据，请检查控制台。':a.halt|| (stale?'数据已过期，请检查行情连接。':(!ok?a.message:''))
   ||(a.brake?'日亏损达到阈值，暂停新开仓至下一个北京时间 08:00，仍管理持仓。':a.paused?'新开仓已暂停，已有持仓仍按策略管理。':'');
 $('alert').hidden=!warning;text('alert',warning);
 const gross=a.pos.reduce((v,p)=>v+Math.abs(p.q)*p.price,0);
 const pnl=a.pos.reduce((v,p)=>v+p.pnl,0);
 $('stats').innerHTML=stat('账户权益 · USDT',f(eq),md==='paper'?'模拟本金 '+f(a.initial):'USDT 合约账户')+
  stat('当日盈亏 · USDT',a.daily==null?'—':sign(a.daily),'北京时间 08:00 重置',color(a.daily))+
  stat('持仓浮盈亏 · USDT',eq==null?'—':sign(pnl),'持仓 '+a.npositions+' / '+c.max_positions+' 个合约',color(pnl))+
  stat('总名义价值 · USDT',eq==null?'—':f(gross),'估算初始保证金 '+(eq==null?'—':f(gross/30)));
 $('quotes').innerHTML=a.marks.map(m=>row([symbol(m.sym),price(m.price),mini(m.trail),pct(m.rate,4),
   '<span title="EMA20 '+price(m.fast)+' / EMA60 '+price(m.slow)+'">'+pill(m.fast-m.slow)+'</span>',ok?esc(m.action):'待同步'])).join('')
    ||empty(6,'正在连接币安，读取 5 个合约的价格与历史 K 线…');
 $('rules').innerHTML=[['信号','EMA 20 / 60 交叉'],['单笔名义价值','权益 × '+pct(c.notional_fraction,1)],['单笔上限',c.max_order_usdt+' USDT'],['同时持仓','最多 '+c.max_positions+' 个'],['止损 / 止盈幅度',pct(c.stop_fraction,1)+' / '+pct(c.take_fraction,1)],['日亏损暂停开仓',pct(c.daily_loss_fraction,1)],['平仓后冷却','6 小时']].map(([k,v])=>'<div>'+k+'<b>'+v+'</b></div>').join('');
 text('count',a.npositions+' / '+c.max_positions);
 $('positions').innerHTML=a.pos.map(p=>row([symbol(p.sym),pill(p.q,'多','空'),Math.abs(p.q),price(p.entry),price(p.price),price(p.stop),price(p.take),'<span class="'+color(p.pnl)+'">'+sign(p.pnl)+'</span>'])).join('')||
 empty(8,a.npositions?'等待重新同步持仓':ok&&!blocked?'当前空仓 · 等待已收盘的 1 小时均线交叉信号':'当前没有本地持仓记录');
 chart('curve',a.curve);trades();
}
async function refresh(){
 if(closed||loading)return;
 loading=true;
 try{let res=await fetch('state',{signal:AbortSignal.timeout(4000)});if(!res.ok)throw Error();live=await res.json();offline=false;}
 catch{offline=true;text('health','本机服务断开');}
 finally{loading=false;}render();
}
async function panel(show){
 if(show&&!bt){
  const r=await fetch('report');bt=await r.json();
  const ret=bt.balance/bt.initial-1,c=live.config;
  $('btstats').innerHTML=stat('期末权益 · USDT',f(bt.balance),'起始本金 '+f(bt.initial))+
  stat('区间收益率',sign(ret*100,3)+'%','含费用与模拟滑点',color(ret))+
  stat('最大回撤',pct(bt.dd),'按小时权益采样','down')+
  stat('平仓胜率',bt.closed?pct(bt.wins/bt.closed,1):'—','盈利 '+bt.wins+' / '+bt.closed+' 笔');
  text('period',date(bt.start,true).slice(0,10)+' — '+date(bt.end,true).slice(0,10));
  text('costs','累计模拟手续费 '+f(bt.fees,4)+' USDT   ·   净资金费 '+sign(bt.funding,4)+' USDT   ·   币安历史标记价格');
  text('explain','使用 90 天已结束的 1 小时行情，EMA 20/60 交叉后按下一根开盘价模拟成交。单边手续费 '+pct(c.fee_fraction,3)+'，单边滑点 '+pct(c.slippage_fraction,3)+'。同根 K 线同时触及止损、止盈时先算止损，期末平仓。忽略盘口深度、维持保证金阶梯和强平。');
 }
 historyTab=show;logs=false;
 $('live').hidden=show;$('replay').hidden=!show;
 $('now').classList.toggle('selected',!show);$('history').classList.toggle('selected',show);
 text('heading',show?'策略回测 · 90 天':'永续合约工作台');
 if(show)chart('btcurve',bt.curve);render();
}
async function control(cmd){
 try{
  const res=await fetch(cmd,{method:'POST',headers:{'X-Tide':'local'}});
  if(!res.ok)throw Error();
  if(cmd==='quit'){closed=true;$('quit').disabled=true;render();}else await refresh();
 }catch{alert('操作未确认，请检查控制台。');}
}
$('now').onclick=()=>panel(false);
$('history').onclick=()=>{if(live)panel(true).catch(()=>alert('无法读取回测报告，请检查本机程序。'));};
$('logs').onclick=()=>{logs=true;trades();};
$('fills').onclick=()=>{logs=false;trades();};
$('pause').onclick=()=>{if(!live)return;if(!live.paused||confirm('确认恢复自动开仓？实盘会使用真实资金。'))control(live.paused?'resume':'pause');};
$('quit').onclick=()=>{if(confirm('确定停止整个程序？已有仓位不会平仓，停止后程序将不再监控。'))control('quit');};
window.onresize=()=>{if(historyTab&&bt)chart('btcurve',bt.curve);else if(live)chart('curve',live.curve);};
refresh();setInterval(refresh,4000);
