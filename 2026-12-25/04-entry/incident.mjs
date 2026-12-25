// Corporate credentials and trading API access are not used. All inputs are public or from the observed simulated fill.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {derive} from './core/candidate.mjs';
import {derive as cloud} from './core/inputs/code/rules.mjs';
const data=f=>JSON.parse(fs.readFileSync(new URL('evidence/'+f+'.json',import.meta.url),'utf8')).data.reverse();
const ohlc=f=>data(f).map(r=>r.slice(0,5).map(Number));
const m=ohlc('history-mark-price-candles-1m'),q=ohlc('mark-price-candles-15m'),h=ohlc('mark-price-candles-1H'),v=data('candles-15m').map(r=>[+r[0],+r[5]]);
const a=derive(q,h,v),actual=cloud(q,h,v);
assert.equal(a.side,1);assert.equal(a.edge,49624);assert.equal(a.edge,actual.edge);
assert.equal(a.bar,1798177500000);assert(Math.abs(1.9017045097017349-a.volumeRatio)<1e-8);
const fill=49779.3497,mark=fill/1.0006;
assert(m[6][3]<=mark&&m[6][2]>=mark);
const result={close:a.close,edge:a.edge,atr:a.atr,ratio:a.volumeRatio,quoted:mark,fill,priceMove:mark-a.close,slip:fill-mark,after105s:(mark/a.close-1)*10000,after105sAtr:(mark-a.close)/a.atr,guardLimit:a.close+.5*a.atr,passesNewRule:mark>a.edge&&mark<=a.close+.5*a.atr,firstMinuteMarkRange:m[5].slice(2,4),secondMinuteMarkRange:m[6].slice(2,4)};
console.log('PASS incident',result);
