// Shadow-only comparator. Does not submit orders, change the simulator or use private APIs.
const allowed=new Set(['BTC-USDT-SWAP','ETH-USDT-SWAP']);
export function choose(symbol,now,hint,primary,alternate){
 if(!allowed.has(symbol)||!(hint>0&&Number.isFinite(hint))||!Number.isSafeInteger(now))throw Error('bad reference');
 function parse(res,feed,key){
  const p=res?.data?.[0];
  if(res?.code!=='0'||p?.instId!==symbol)return null;
  const t=Number(p.ts),price=Number(p[key]);
  if(!Number.isSafeInteger(t)||t>now||now-t>=30000||!Number.isFinite(price)||price<=0)return null;
  if(key==='px'&&(!(Number(p.sz)>0)||!['buy','sell'].includes(p.side)))return null;
  // Shadow diagnostic bound only. Exceedance triggers manual inspection, never fabricated fills.
  if(Math.abs(price/hint-1)>=0.01)return null;
  return {feed,price,ts:t,age:now-t};
 }
 return parse(primary,'ticker','last')||parse(alternate,'trades','px');
}
