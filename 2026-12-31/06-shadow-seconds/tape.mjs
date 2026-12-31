export const SECOND = 1000, MINUTE = 60000, DAY = 86400000;
export const SYMBOLS = ['BTCUSDT', 'ETHUSDT'];
export const CHANNELS = ['mark-price', 'books5', 'trades'];
export const instId = s => s.replace('USDT', '-USDT-SWAP');
const idSymbol = Object.fromEntries(SYMBOLS.map(s => [instId(s), s]));
const floor = (t, u) => Math.floor(t/u)*u;

// Use the recorded minute strategy state. This observer never makes orders or changes that state.
export function scopes(latest, now, riskOnly=false) {
  if (!latest || !Number.isSafeInteger(latest.seen) || latest.seen > now + 1000 ||
      !Number.isSafeInteger(latest.t) || latest.t > now || now - latest.t >= 90*SECOND) return {};
  const out = {};
  const until = Math.min(latest.t + 90*SECOND, latest.seen + 80*SECOND);
  if (until <= now) return out;
  const bar = floor(latest.t,15*MINUTE);
  for (const symbol of SYMBOLS) {
    const reasons = [];
    let expiry = 0;
    for (const [account, a] of Object.entries(latest.accounts ?? {})) {
      if (a.complete || !Array.isArray(a.positions)) continue;
      if (a.positions.includes(symbol)) { reasons.push([account,'hold']); expiry=until; continue; }
      if (riskOnly || !latest.fresh || latest.halt) continue;
      const status=a.status?.[symbol];
      if (status === '等待 BTC 反弹' || status === '等待回踩') {
        reasons.push([account, status === '等待 BTC 反弹'?'rebound':'retest']); expiry=until; continue;
      }
      const direction = account.endsWith('Long') ? 1 : account.endsWith('Short') ? -1 : 0;
      if (direction && latest.indicators?.[symbol]?.signal === direction &&
          (status === '等待执行' || status === '等待确认时间') &&
          now < bar + 5*MINUTE && latest.signalCheck?.evaluated) {
        reasons.push([account,'entry']);expiry=Math.max(expiry, Math.min(until,bar+5*MINUTE));
      }
    }
    if (reasons.length) out[symbol]={expiry,why:reasons};
  }
  return out;
}

export function decode(text, seen) {
  if (typeof text !== 'string' || text.length > 32000) return [];
  let msg;
  try { msg=JSON.parse(text); } catch { return []; }
  const symbol = idSymbol[msg.arg?.instId], channel = msg.arg?.channel;
  if (!symbol || !CHANNELS.includes(channel) || !Array.isArray(msg.data)) return [];
  const found = [];
  for (const entry of msg.data.slice(-100)) {
    const source=Number(entry.ts);
    if (!Number.isSafeInteger(source) || source > seen+1000 || seen-source > 4000) continue;
    let values;
    if (channel === 'mark-price') values=[Number(entry.markPx)];
    else if (channel === 'books5') values=[Number(entry.bids?.[0]?.[0]), Number(entry.asks?.[0]?.[0]),
      Number(entry.bids?.[0]?.[1]),Number(entry.asks?.[0]?.[1])];
    else values=[Number(entry.px),Number(entry.sz),entry.side==='buy'?1:entry.side==='sell'?-1:0];
    if (!values.every(Number.isFinite) || values[0]<=0 ||
        (channel==='books5' && (values[1]<values[0] || values[2]<=0 || values[3]<=0)) ||
        (channel==='trades' && (values[1]<=0 || !values[2]))) continue;
    found.push({symbol,channel,values,source,seen});
  }
  return found;
}

export class SecondTape {
  constructor(emit) { this.emit=emit; this.gates={}; this.latest={}; this.last={}; }
  allowed(s, now) { return (this.gates[s]?.expiry ?? 0)>now; }
  update(gates, now) {
    this.flush(now);
    for (const s of SYMBOLS) if (!gates[s] || !this.allowed(s,now)) delete this.latest[s];
    this.gates=gates;
  }
  flush(now) {
    for (const s of SYMBOLS) {
      const q=this.latest[s];
      if (!q) continue;
      const end=q.bucket+SECOND;
      if (now<end || this.last[s]===q.bucket) continue;
      this.last[s]=q.bucket;
      if (!q.why || end>q.expiry || now-end>2500) continue;
      const pack = x => x && end-x.seen<=2000 && end-x.source<=3000 && x.seen<end
        ? [x.source-q.bucket,x.seen-q.bucket,...x.values] : null;
      const m=pack(q['mark-price']), b=pack(q.books5), d=pack(q.trades);
      if (!m && !b && !d) continue;
      this.emit([q.bucket,s,q.why,m,b,d]);
    }
  }
  accept(data,now) {
    this.flush(now);
    for (const r of decode(data,now)) {
      const s=r.symbol,bucket=floor(now,SECOND);
      if (!this.allowed(s,now) || this.last[s]===bucket) continue;
      const node=this.latest[s]??={};
      node.bucket=bucket;node.expiry=this.gates[s].expiry;node.why=this.gates[s].why;
      const last=node[r.channel];
      if (!last || r.source>=last.source) node[r.channel]=r;
    }
  }
  reset(now) { this.update({},now); this.latest={}; }
}

export function budget({used=0,now,end,storageBytes,secondsPerDay=21600}) {
  const day=floor(now,DAY), reserve=Math.min(100,Math.max(0,Math.floor((end-now)/SECOND)),
    (day+DAY-now)/SECOND,Math.max(0,secondsPerDay-used));
  if (storageBytes>=420*1024*1024) return {day,seconds:0,reason:'storage_limit'};
  return {day,seconds:Math.floor(reserve),reason:reserve<1?'daily_or_end_limit':null};
}
