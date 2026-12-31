import {DurableObject} from 'cloudflare:workers';
import {SYMBOLS,CHANNELS,SECOND,MINUTE,DAY,instId,scopes,budget,SecondTape,decode} from './tape.mjs';

const revision='second-capture-v1';
const WS=['https://ws.okx.com/ws/v5/public','https://ws.okx.com:8443/ws/v5/public'];
const json=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'private, no-store'}});
const missing=()=>new Response('Not found',{status:404});
const slot=t=>Math.floor(t/MINUTE)*MINUTE;
const safeAfter=x=>Number.isSafeInteger(x)&&x>=0;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));

async function socket() {
  let failure;
  for(const endpoint of WS){
    try{
      const r=await fetch(endpoint,{headers:{Upgrade:'websocket'},redirect:'manual',signal:AbortSignal.timeout(6500)});
      if (!r.webSocket) throw new Error(`okx_upgrade_${r.status}`);
      r.webSocket.accept();
      return r.webSocket;
    }catch(err){failure=err;}
  }
  throw failure;
}
function subscribe(ws,op, symbols) {
  if(symbols.length) ws.send(JSON.stringify({op,args:symbols.flatMap(s=>CHANNELS.map(channel=>({channel,instId:instId(s)})))}));
}
export async function readSource(env) {
  if (!env.WATCH_SOURCE_TOKEN) throw new Error('source_secret_absent');
  const response=await env.SOURCE.fetch('https://shadow.local/status',{
    method:'GET',headers:{Authorization:`Bearer ${env.WATCH_SOURCE_TOKEN}`},redirect:'manual',signal:AbortSignal.timeout(7000)
  });
  if(!response.ok)throw new Error(`source_status_${response.status}`);
  const data=await response.json();
  if(!data.info||!Number.isSafeInteger(data.info.end))throw new Error('source_bad_schema');
  return data;
}
export async function wsProbe() {
  const ws=await socket(), channels=new Set();
  ws.addEventListener('message', ev=>{for(const p of decode(ev.data,Date.now())) channels.add(p.channel);});
  try {
    subscribe(ws,'subscribe',['ETHUSDT']);
    for(let i=0;i<7&&!CHANNELS.every(c=>channels.has(c));i++) await wait(650);
    return [...channels].sort();
  } finally {try{ws.close(1000,'probe complete')}catch{}}
}

export class SecondCapture extends DurableObject {
  constructor(ctx,env) {
    super(ctx,env);this.db=ctx.storage;this.sql=this.db.sql;this.env=env;
    this.ws=null;this.symbols=[];this.timer=null;this.lease=0;this.rows=[];this.processing=false;
    this.tape=new SecondTape(row=>this.rows.push(row));
    this.sql.exec('CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT NOT NULL)');
    this.sql.exec('CREATE TABLE IF NOT EXISTS detail(id INTEGER PRIMARY KEY, first_s INTEGER NOT NULL, last_s INTEGER NOT NULL, payload BLOB NOT NULL)');
  }
  get(k) {const a=this.sql.exec('SELECT v FROM meta WHERE k=?',k).toArray();return a.length?JSON.parse(a[0].v):null;}
  put(k,v) {this.sql.exec('INSERT INTO meta VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v',k,JSON.stringify(v));}
  async flush() {
    if (!this.rows.length) return;
    const rows=this.rows;this.rows=[];
    const body=await new Response(new Blob([JSON.stringify(rows)]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer();
    this.sql.exec('INSERT INTO detail(first_s,last_s,payload) VALUES(?,?,?)',rows[0][0],rows.at(-1)[0],body);
  }
  async detach(reason='inactive') {
    const ws=this.ws;this.ws=null;this.symbols=[];
    if (this.timer!==null) {clearInterval(this.timer);this.timer=null;}
    this.tape.reset(Date.now());
    if(ws) try{ws.close(1000,reason)}catch{}
    await this.flush();
  }
  async maintain() {
    const now=Date.now();
    if (now>=this.lease || !this.symbols.some(s=>this.tape.allowed(s,now))) {await this.detach();return;}
    this.tape.flush(now);
    if (this.rows.length>=24 || (this.rows[0] && now-this.rows[0][0]>=24*SECOND)) await this.flush();
  }
  async syncSocket(gates) {
    const now=Date.now();
    const names=SYMBOLS.filter(s=>gates[s]?.expiry>now);
    if (!names.length) {await this.detach();return;}
    this.tape.update(gates,now);
    if (this.ws) {
      subscribe(this.ws,'unsubscribe',this.symbols.filter(s=>!names.includes(s)));
      subscribe(this.ws,'subscribe',names.filter(s=>!this.symbols.includes(s)));
      this.symbols=names;return;
    }
    const ws=await socket();
    if(Date.now()>=this.lease || !names.some(s=>this.tape.allowed(s,Date.now()))) {
      ws.close(1000,'window expired');return;
    }
    this.ws=ws;this.symbols=names;
    ws.addEventListener('message',ev=>{if(this.ws===ws&&Date.now()<this.lease)this.tape.accept(ev.data,Date.now());});
    const onEnd=()=>{if(this.ws===ws)this.ctx.waitUntil(this.detach('feed closed'));};
    ws.addEventListener('close',onEnd);ws.addEventListener('error',onEnd);
    this.timer=setInterval(()=>this.ctx.waitUntil(this.maintain().catch(()=>this.detach('storage error'))),SECOND);
    subscribe(ws,'subscribe',names);
  }
  reserve(now, end, gates) {
    const day=Math.floor(now/DAY)*DAY;
    const record=this.get('budget'), old=record?.day===day?record:{day,used:0,until:0};
    const chargedThrough=Math.max(now,old.until);
    const r=budget({used:old.used,now:chargedThrough,end:Math.min(end,day+DAY,now+100*SECOND),storageBytes:this.sql.databaseSize});
    this.lease=r.reason==='storage_limit'?0:chargedThrough+r.seconds*SECOND;
    if(r.seconds) this.put('budget',{day,used:old.used+r.seconds,until:this.lease});
    for(const s of Object.keys(gates))gates[s].expiry=Math.min(gates[s].expiry,this.lease);
    return r.reason;
  }
  async alarm() {
    if (this.processing) return;
    const settings=this.get('settings');
    if (!settings?.enabled) {await this.detach();return;}
    this.processing=true;
    const now=Date.now(),t=slot(now);
    try {
      await this.db.setAlarm(t+MINUTE+22000);
      const {info,latest,collectorRevision}=await readSource(this.env);
      if(info.stopped || Date.now()>=info.end){
        await this.detach();await this.db.deleteAlarm();
        this.put('settings',{...settings,enabled:false,reason:'source_finished'});return;
      }
      const decisionAt=Date.now();
      // Repeat the read once if the source collector has not published this minute yet.
      if(latest?.t<t && decisionAt<t+42000){await this.db.setAlarm(t+42000);return;}
      const sourceTime=latest?.t??null;
      const gates=scopes(latest,decisionAt,Boolean(info.halt));
      let reason=Object.keys(gates).length?'eligible_window':latest && decisionAt-latest.t<90000?'idle':'missing_source_minute';
      if(Object.keys(gates).length) reason=this.reserve(decisionAt,info.end,gates)??reason;
      await this.syncSocket(gates);
      this.put('health',{t,seen:decisionAt,sourceTime,collectorRevision,reason,scope:Object.keys(gates).filter(s=>gates[s].expiry>decisionAt),connected:!!this.ws});
    } catch(error) {
      this.put('health',{t,seen:Date.now(),reason:String(error?.message??'capture_error').match(/^(?:source_[a-z0-9_]+|okx_upgrade_\d+)$/)?.[0]??'feed_or_storage_error'});
      await this.detach('read failed');
    } finally {this.processing=false;}
  }
  async fetch(req) {
    const u=new URL(req.url),p=u.pathname;
    if(req.method==='GET'&&p==='/status')return json({revision,settings:this.get('settings'),health:this.get('health'),
      budget:this.get('budget'),detailBatches:this.sql.exec('SELECT COALESCE(MAX(id),0) AS n FROM detail').one().n,
      bytes:this.sql.databaseSize,next:await this.db.getAlarm()});
    if(req.method==='GET'&&p==='/page') {
      const after=Number(u.searchParams.get('after')??'0');if(!safeAfter(after))return missing();
      const rows=this.sql.exec('SELECT id,payload FROM detail WHERE id>? ORDER BY id LIMIT 15',after).toArray();
      const batches=await Promise.all(rows.map(async r=>({id:r.id,rows:JSON.parse(await new Response(
        new Blob([r.payload]).stream().pipeThrough(new DecompressionStream('gzip'))).text())})));
      return json({batches});
    }
    if(req.method==='GET'&&p==='/probe') {
      const result=await Promise.allSettled([readSource(this.env),wsProbe()]);
      const [source,stream]=result;
      return json({revision,source:source.status==='fulfilled'?{running:!source.value.info.stopped,
        minuteAgeMs:source.value.latest?.t?Date.now()-source.value.latest.t:null}:null,
        channels:stream.status==='fulfilled'?stream.value:[],
        sourceError:source.status==='rejected'?String(source.reason?.message).match(/^source_[a-z0-9_]+$/)?.[0]??'source_unavailable':null,
        streamError:stream.status==='rejected'?String(stream.reason?.message).match(/^okx_upgrade_\d+$/)?.[0]??'stream_unavailable':null});
    }
    if(req.method==='POST'&&p==='/start'){
      if(this.get('settings')?.enabled)return json({enabled:true,already:true});
      const [s,w]=await Promise.allSettled([readSource(this.env),wsProbe()]);
      const status={at:Date.now(),source:s.status==='fulfilled'?'ok':String(s.reason?.message).match(/^source_[a-z0-9_]+$/)?.[0]??'source_unavailable',
        minuteAgeMs:s.value?.latest?.t?Date.now()-s.value.latest.t:null,
        channels:w.status==='fulfilled'?w.value:[],stream:w.status==='fulfilled'?'ok':String(w.reason?.message).match(/^okx_upgrade_\d+$/)?.[0]??'stream_unavailable'};
      this.put('preflight',status);
      if(s.status!=='fulfilled'||w.status!=='fulfilled')return json({enabled:false,reason:'source_or_stream_not_ready'},424);
      const {info,latest}=s.value, channels=w.value;
      if(info.stopped || !latest || Date.now()-latest.t>2*MINUTE || !CHANNELS.every(c=>channels.includes(c)))
        return json({enabled:false,reason:'source_or_stream_not_ready'},424);
      this.put('settings',{enabled:true,since:Date.now(),end:info.end});
      await this.db.setAlarm(slot(Date.now())+MINUTE+22000);
      return json({enabled:true,next:await this.db.getAlarm()});
    }
    if(req.method==='POST'&&p==='/stop'){
      this.put('settings',{...this.get('settings'),enabled:false});
      await this.db.deleteAlarm();await this.detach();return json({enabled:false});
    }
    return missing();
  }
}

export default {async scheduled(event,env){
  // A temporary deployment preflight can start production only after both live checks pass.
  if(!Number.isSafeInteger(Number(env.PREFLIGHT_UNTIL)) || Math.max(event.scheduledTime,Date.now())>Number(env.PREFLIGHT_UNTIL))return;
  const res=await env.CAPTURE.get(env.CAPTURE.idFromName('second-capture-v1')).fetch('https://capture.local/start',{method:'POST'});
  if(!res.ok || !(await res.json()).enabled)throw Error('observer preflight did not start collection');
},async fetch(req,env){
  const p=new URL(req.url).pathname;
  if(!['/status','/probe','/page','/start','/stop'].includes(p))return missing();
  const auth=req.headers.get('Authorization')??'';
  if(!/^Bearer [A-Za-z0-9_-]{43}$/.test(auth))return missing();
  const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(auth.slice(7))));
  const expected=env.ACCESS_DIGEST??'';
  let diff=expected.length^64;
  for(let i=0;i<32;i++)diff|=hash[i]^(Number.parseInt(expected.slice(i*2,i*2+2),16)||0);
  if(diff!==0)return missing();
  return env.CAPTURE.get(env.CAPTURE.idFromName('second-capture-v1')).fetch(req);
}};
