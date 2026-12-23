"""Comparison with fixed windows. The last segment does not determine the strategy."""
from model import *
from public_data import stamp
import csv,json,gzip
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def prepare(dataset):
    data=dataset['data'];start=dataset['from_ms'];end=dataset['to_ms']
    assert end-start==450*DAY and dataset['warm']==WARM
    rates={}
    for s,o in data.items():
        assert len(o['bars'])==WARM+450*24 and all(r[0]==start+(j-WARM)*HOUR for j,r in enumerate(o['bars']))
        assert len(o['rates'])==1350 and all(0<y[0]-x[0]<9*HOUR for x,y in zip(o['rates'],o['rates'][1:]))
        for t,r,m in o['rates']: rates.setdefault(t//HOUR,[]).append((s,t,r,m))
    tape=[]
    for i,t in enumerate(range(start,end,HOUR),WARM):
        rows={s:data[s]['bars'][i] for s in SYMS}
        inds={s:indicators(data[s]['bars'][i-WARM:i]) for s in SYMS}
        tape.append((t,rows,inds,{s:b[1] for s,b in rows.items()},{s:b[4] for s,b in rows.items()},rates.get(t//HOUR,[])))
    return tape

def replay(tape,rules,kind,slip=SLIP):
    st=account(kind)
    for t,rows,inds,prices,closes,rates in tape:
        mark(st,t,prices)
        for s,ft,rate,px in rates:funding(st,s,ft,rate,px)
        cycle(st,t,inds,prices,rules,slip)
        for s in list(st['positions']):
            intrabar(st,t+HOUR-1,s,rows[s][2],rows[s][3],slip)
        mark(st,t+HOUR-1,closes)
    finish(st,t+HOUR-1,closes,slip)
    assert abs(sum(a[7] or 0 for a in st['ledger'])+START-st['eq'])<1e-7
    return dict(balance=round(st['eq'],6),ret=round((st['eq']/START-1)*100,5),dd=round(st['dd']*100,5),
        closed=st['closed'],wins=st['wins'],fees=round(st['fees'],6),funding=round(st['funding'],6))
def study(data):
    tape=prepare(data);rules=data['rules']
    rows=[];table={}
    def run(name,i,j,k,slip):
        res=replay(tape[i*24:j*24],rules,k,slip)
        rows.append([name,stamp(tape[i*24][0]),stamp(tape[j*24-1][0]+HOUR),NAMES[k],slip,*res.values()])
        table.setdefault(name,{})[k]=res
        print(name,k,res,flush=True)
        return res
    scores={}
    for k in NAMES:
        x=run('前240天',0,240,k,SLIP)
        y=run('中120天',240,360,k,SLIP)
        stress=run('前360天高滑点',0,360,k,.001)
        if k!='base' and min(x['closed'],y['closed'])>=20:
            scores[k]=min(x['ret']/2,y['ret'])+stress['ret']/3-.5*max(x['dd'],y['dd'])
    pick=max(scores,key=scores.get)
    print('Selected for paper trial',pick, scores,flush=True)
    for k in NAMES:run('末90天',360,450,k,SLIP)
    for k in ('base',pick):
        run('全450天',0,450,k,SLIP)
        run('全450天高滑点',0,450,k,.001)
        run('末90天高滑点',360,450,k,.001)
    blocks=[]
    for k in ('base',pick):
        for i in range(30):
            segment=tape[i*360:(i+1)*360]
            result=replay(segment,rules,k)
            blocks.append([stamp(segment[0][0]),stamp(segment[-1][0]+HOUR),NAMES[k],*result.values()])
    with (ROOT/'periods.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['起点 UTC','截止 UTC 不含','规则','期末权益 U','收益率 %','最大回撤 %','平仓数','盈利数','手续费 U','资金费净额 U'])
        w.writerows(sorted(blocks))
    with (ROOT/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['区间','起点 UTC','截止 UTC 不含','规则','单边滑点比例','期末权益 U','收益率 %','最大回撤 %','平仓数','盈利数','手续费 U','资金费净额 U'])
        w.writerows(rows)
    (ROOT/'study.json').write_text(json.dumps(dict(selected=pick,scores=scores,table=table),ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    study(json.loads(gzip.decompress((ROOT/'sample.json.gz').read_bytes())))

