from tape import *
import tape
tape.urls={d:'https://static.okx.com/cdn/okex/traderecords/trades/daily/'+d.replace('-','')+'/BTC-USDT-SWAP-trades-'+d+'.zip?v=1001' for d in ordered}
existing={}
for path in base.glob('*.index'):existing.update(index(path.stem))
assert len(existing)>0 and all(tape.urls[d]==u for d,u in existing.items() if d in tape.urls)
if __name__=='__main__':
 with cf.ThreadPoolExecutor(6) as ex:
  todo={ex.submit(pull,d):d for d in ordered if not (base/(d+'.json')).exists() and ('--skip' not in sys.argv or d not in existing)}
  for i,f in enumerate(cf.as_completed(todo)):
   try:print(i+1,f.result(),flush=True)
   except Exception as e:print('failed',todo[f],repr(e),flush=True)
 print('saved',len(list(base.glob('*.json'))))
