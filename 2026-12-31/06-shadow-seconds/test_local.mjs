import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';

const directory=fileURLToPath(new URL('.',import.meta.url));
const {Miniflare,convertV4MiniflareOptions}=await import(pathToFileURL(join(process.argv[2],'dist/src/index.js')));
const key='t'.repeat(43), sourceKey='simulated-source-key';
const fake=`export default {async fetch(req,env){
 const url = new URL(req.url);
 if(url.hostname==='shadow.local'){
   if(url.pathname!='/status'||req.method!=='GET'||req.headers.get('Authorization')!=='Bearer simulated-source-key')return new Response('Rejected',{status:418});
   const t=Date.now();
   return Response.json({info:{end:t+3600000,stopped:false},latest:{t,seen:t,fresh:true,
     accounts:{tripleShort:{positions:['BTCUSDT'],complete:false}}}});
 }
 if(url.hostname!=='ws.okx.com'||req.headers.get('Upgrade')!=='websocket')return new Response('Rejected',{status:418});
 const {0:client,1:server}=new WebSocketPair();server.accept();
 let handle=0;
 server.addEventListener('close',()=>clearInterval(handle));
 server.addEventListener('message',ev=>{
   const args=JSON.parse(ev.data).args;
   function send(){
   for(const arg of args){
    const fields={markPx:'3010',bids:[['3009','1']],asks:[['3011','1']],px:'3010',sz:'1',side:'buy'};
    server.send(JSON.stringify({arg,data:[{...fields,ts:String(Date.now())}]}));
   }
   }
   send();clearInterval(handle);handle=setInterval(send,185);
 });
 return new Response(null,{status:101,webSocket:client});
}};`;
const options={workers:[{
  name:'observer',modules:['worker.mjs','tape.mjs'].map(path=>({type:'ESModule',path:join(directory,path),
    contents:readFileSync(join(directory,path),'utf8').replace('await this.db.setAlarm(slot(Date.now())+MINUTE+22000);',
      'await this.db.setAlarm(Date.now()+1400);')})),modulesRoot:directory,compatibilityDate:'2025-10-01',
  bindings:{ACCESS_DIGEST:crypto.createHash('sha256').update(key).digest('hex'),WATCH_SOURCE_TOKEN:sourceKey},
  durableObjects:{CAPTURE:{className:'SecondCapture',useSQLite:true}},serviceBindings:{SOURCE:'fake'},outboundService:'fake',
},{name:'fake',modules:true,script:fake,compatibilityDate:'2025-10-01'}]};
const mock=new Miniflare(convertV4MiniflareOptions?convertV4MiniflareOptions(options):options);
try{
  const call=(path,method='GET',auth=true)=>mock.dispatchFetch('http://observer.local/'+path,
    {method,headers:auth?{Authorization:'Bearer '+key}:{}});
  assert.equal((await call('status','GET',false)).status,404);
  const initial=await (await call('status')).json();
  assert.equal(initial.next,null);assert.equal(initial.detailBatches,0);
  const probe=await (await call('probe')).json();
  assert.equal(probe.source?.running,true,JSON.stringify(probe));assert.deepEqual(probe.channels,['books5','mark-price','trades'],JSON.stringify(probe));
  const started=await (await call('start','POST')).json();
  assert.equal(started.enabled,true);assert.ok(started.next>Date.now());
  assert.deepEqual(await (await call('page')).json(),{batches:[]});
  await new Promise(r=>setTimeout(r,5200));
  const running=await (await call('status')).json();
  assert.deepEqual(running.health?.scope,['BTCUSDT'],JSON.stringify(running));
  assert.deepEqual(await (await call('stop','POST')).json(),{enabled:false});
  assert.equal((await (await call('status')).json()).next,null);
  const rows=(await (await call('page')).json()).batches.flatMap(b=>b.rows);
  assert.ok(rows.length>=2,JSON.stringify(rows));
  for (const [ts,s,why,mark,book,trade] of rows) {
    assert.equal(ts%1000,0);assert.equal(s,'BTCUSDT');assert.equal(why[0][1],'hold');
    assert.equal(mark[2],3010);assert.deepEqual(book.slice(2),[3009,3011,1,1]);assert.equal(trade[2],3010);
  }
  console.log('PASS local Cloudflare runtime, private endpoints, read-only source, scheduled capture, symbol gating, timestamped WebSocket frames, compressed SQLite rows, stop');
}finally{await mock.dispose()}
