from pathlib import Path
import sys,json,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"develop"))
from market import *
root=Path(__file__).resolve().parent
old=json.loads((root.parent/'develop/sample/history.json').read_text(encoding='utf8'))
end=old['to_ms']; first=end-450*DAY
warm=336
api=Client()
def retry(fn):
    for n in range(5):
        try:return fn()
        except Exception as e:
            print('retry',n,e,flush=True)
            if n==4:raise
            time.sleep(2+2*n)
def get(s):
    b=[];last=old["data"][s]["bars"][0][0]
    for lo in range(first-warm*HOUR,last,HOUR*1000):
        k=min(1000,(last-lo)//HOUR)
        path=root/f'{s}-{lo}.json'
        if not path.exists():
            path.write_text(json.dumps(retry(lambda:api.bars(s,lo,k))))
        b.extend(json.loads(path.read_text()))
    b.extend(old['data'][s]['bars'])
    assert len(b)==450*24+warm and all(x[0]==first+(i-warm)*HOUR for i,x in enumerate(b))
    rates=retry(lambda:api.funding(s,first,old['from_ms']-1))+old['data'][s]['rates']
    print(s,len(b),len(rates),max((b[0]-a[0])/HOUR for a,b in zip(rates,rates[1:])),flush=True)
    obj=dict(bars=b,rates=rates)
    (root/(s+'.json')).write_text(json.dumps(obj))
    return obj
rules=retry(api.rules)
print(rules,flush=True)
print(retry(api.marks),flush=True)
out=dict(from_ms=first,to_ms=end,warm=warm,rules=rules,data=parallel(get),source=BASE)
(root/'history.json').write_text(json.dumps(out,separators=(',',':')))
print(stamp(first),stamp(end),flush=True)
