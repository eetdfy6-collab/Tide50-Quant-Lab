// Change nothing in signals. Re-credit accrued fees only at specified simulated settlement times.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
const home=path.dirname(fileURLToPath(import.meta.url));
const inline=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
const bootstrap=fs.readFileSync(path.join(home,'twopos.mjs'),'utf8').split('await import(inline(main));')[0].replace('fileURLToPath(import.meta.url)','fileURLToPath("'+pathToFileURL(path.join(home,'twopos.mjs')).href+'")');
const {main}=await import(inline(bootstrap+'\nexport {main};'));
async function auditTiming(){
 const before=fs.readFileSync(path.join(here,'cost-study.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(r=>r.split(','));
 const out=[['gate','size','fee_bp','slip_bp','rate','credit_days','trades','wins','closed_net','credited','pending','end_available','end_including_pending','dd','low','firstDenied','riskStop','lastExit','firstDeniedEquity','firstDeniedFree','firstDeniedCost','firstDeniedCoin','maxMonth','minTP']];
 let ctr=0;
 function patch(code,a,b){assert.equal(code.split(a).length,2,a);return code.replace(a,b)}
 let code=patch(sim,'cost=1,delay=1','cost=1,delay=1,rebate=0,days=0');
 code=patch(code,' let cash=100,',' let pending=0,paid=0,deniedAt=[]; let cash=100,');
 code=patch(code,'cash+=r.gross-r.f;','cash+=r.gross-r.f;pending+=r.f*rebate;');
 code=patch(code,'cash-=p.fee;','cash-=p.fee;pending+=p.fee*rebate;');
 code=patch(code,'  const allow=t-bar', '  if(days&&t>lo&&(t-lo)%(days*24*H)===0){cash+=pending;paid+=pending;pending=0;}\\n  const allow=t-bar'.replace('\\n','\n'));
 code=patch(code,'denied.add(s+bar);firstDenied??=cn(t);','if(!firstDenied)deniedAt=[eq,eq-gross/100,N/100+N*fee+Math.max(0,q*(entry-px)),s];denied.add(s+bar);firstDenied??=cn(t);');
 code=patch(code,'Math.abs(cash-100-net)','Math.abs(cash-100-net-paid)');
 code=patch(code,'reduce((a,b)=>a+b,0)-net)','reduce((a,b)=>a+b,0)-net-paid)');
 code=patch(code,'return {stat,trades,dayEq};','return {stat,trades,dayEq,paid,pending,deniedAt};');
 for(const [fee,slip] of [[5,6],[6,6],[6,12],[10,12]]){
  const adjusted=patch(code,'fee=.0005*cost,sl=.0006*cost','fee='+fee+'/10000,sl='+slip+'/10000');
  const replay=(await mod(adjusted)).simulate;
  for(const size of ['fixed','risk'])for(const rate of [0,.6,.65])for(const days of rate?[0,1,7]:[0]){
   const {stat:a,trades,paid,pending,deniedAt}=replay('surge',begin0,cut,size,1,1,rate,days);
   if(!a.breach)assert(Math.abs(a.fees*rate-paid-pending)<1e-6);
   if(!days){
    const z=before.find(r=>r[2]==='jun-dec'&&r[3]==='surge'&&r[4]===size&&+r[5]===fee&&+r[6]===slip);
    assert(+z[7]===a.n&&+z[8]===a.w&&Math.abs(Number(z[13])-a.dd)<1e-6);
    assert(a.breach?!!z[15]:Math.abs(+z[rate===0?10:rate===.6?11:12]-100-a.net-paid-pending)<1e-6);
    ctr++;
   }
   const months={};for(const t of trades){const k=cn(t.in).slice(0,7);months[k]=(months[k]||0)+1}
   const e=100+a.net+paid;
   out.push(['surge',size,fee,slip,rate,days,a.n,a.w,a.net,paid,pending,a.breach?null:e,a.breach?null:e+pending,a.dd,a.low,a.firstDenied,a.breach?.at,cn(trades.at(-1).out),...([0,1,2,3].map(j=>deniedAt[j])),Math.max(...Object.values(months)),a.minTake]);
   if(fee===6&&rate!==.6)console.log(size,slip,rate,days,a.n,a.breach?.at||e+pending,a.dd,a.firstDenied,deniedAt.slice(0,3));
  }
 }
 assert.equal(ctr,24);
 write('rebate-timing.csv',csv(out));console.log('PASS timing',out.length-1,'controls',ctr)
}
const init=main.split('const {simulate}=await mod(sim);')[0];
await import(inline(init+'\n'+auditTiming.toString()+'\nawait auditTiming();'));
