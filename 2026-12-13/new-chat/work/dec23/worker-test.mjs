import pkg from '../cloud/node_modules/miniflare/dist/src/index.js';
import {readFileSync, readdirSync} from 'node:fs';
import {resolve} from 'node:path';
import {randomBytes,createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {GRID_RUN,GRID_END} from '../../outputs/Tide50Cloud/grid.mjs';
import {RUN} from '../../outputs/Tide50Cloud/rules.mjs';
const {Miniflare}=pkg;
const dir=resolve(import.meta.dirname,'dry');
const auth=randomBytes(32).toString('base64url'),head={authorization:'Bearer '+auth};
const hash=x=>createHash('sha256').update(x).digest('hex');
const btc='BTC-USDT-SWAP';
let failed=false,px=50000;
const out=async req=>{
 const url=new URL(req.url);assert.equal(url.host,'www.okx.com');assert.equal(req.method,'GET');
 const q=url.searchParams,instId=q.get('instId'),api=url.pathname.split('/').at(-1),now=Date.now();
 const h=3600000,last=Math.floor(now/h)*h,span=q.get('bar')==='1H'?h:900000;
 const fields={instId,instType:'SWAP'};
 const data=api==='mark-price-candles'?Array.from({length:+q.get('limit')},(_,j)=>[+q.get('after')-(j+1)*span,50000,50200,49720,50100-j*2,'1']):
 api==='instruments'?[{...fields,state:'live',ctType:'linear',ctValCcy:instId.split('-')[0],settleCcy:'USDT',lever:100,ctVal:.01,ctMult:1,minSz:.01,lotSz:.01,maxMktSz:5000,tickSz:.1}]:
 api==='mark-price'?[{...fields,ts:now,markPx:px}]:
 api==='funding-rate-history'?[{...fields,realizedRate:.0001,fundingTime:last}]:
 api.endsWith('candles')?Array.from({length:21},(_,j)=>[+q.get('after')-(j+1)*span,50000,50200,49720,50100-j*2,'1','1','1','1']):null;
 assert(data);if(failed)return new Response('',{status:429});
 return Response.json({code:'0',data});
};
const js=readFileSync(resolve(dir,'worker.js'),'utf8');
const mf=new Miniflare(pkg.convertV4MiniflareOptions({compatibilityDate:'2025-10-01',modulesRoot:dir,modules:[
 {type:'ESModule',path:resolve(dir,'worker.js'),contents:js},
 ...readdirSync(dir).filter(n=>n.endsWith('.html')).map(n=>({type:'Text',path:resolve(dir,n),contents:readFileSync(resolve(dir,n),'utf8')}))
],bindings:{CONTROL_HASH:hash(auth),VIEW_HASH:hash('A'.repeat(20))},durableObjects:{TIDE:{className:'Tide',useSQLite:true}},outboundService:out}));
const get=async(path,body)=>{
 const r=await mf.dispatchFetch('https://internal.test/'+path,{headers:head,...(body?{method:'POST',body:JSON.stringify(body)}:{})});
 if(!r.ok)throw Error(path+' '+r.status+' '+(await r.text()).slice(0,160));
 return await r.json();
};
try{
 assert.equal((await mf.dispatchFetch('https://internal.test/grid/snapshot')).status,404);
 assert.equal((await get('grid/snapshot')).state,null);
 const base=await get('start',{run:RUN,venue:'OKX'});
 const cfg={mode:'paper',run:GRID_RUN,end:GRID_END};
 const grid=await get('grid/launch',cfg);
 assert.equal(grid.state.eq,200);assert(grid.next>Date.now());assert.equal(grid.state.policy.first,.5);
 assert.deepEqual((await get('grid/launch',cfg)).state,grid.state);
 assert.deepEqual(await get('snapshot'),base);
 const r=await mf.dispatchFetch('https://internal.test/m/data?v=4',{headers:{Cookie:'__Host-tideview='+'A'.repeat(20)}});
 const v=await r.json();assert.equal(v.grid.eq,200);assert.equal(v.accounts.length,2);
 assert.equal(v.grid.scheduled,true);
 assert.equal((await mf.dispatchFetch('https://internal.test/m/data?v=4')).status,401);
 const ended=await get('grid/settle',{...cfg,confirm:'SETTLE-GRID'});
 assert.equal(ended.next,null);assert.equal(ended.state.complete,true);
 assert.equal((await get('grid/launch',cfg)).state.complete,true);
 assert.deepEqual(await get('snapshot'),base);
 console.log('PASS local-only SQLite, independent clocks and balances, separate settlement, page access, launch idempotency, no restart');
}finally{await mf.dispose()}
