"""Independent read-only price/volume audit. Python 3.11+, no online access."""
from collections import Counter
from datetime import datetime
from math import isclose, fsum
from pathlib import Path
from statistics import median
import json

ROOT = Path(__file__).resolve().parent
M = 60000
Q, H = 15*M, 60*M


def read(p):
    return json.loads((ROOT / p).read_bytes())


def ts(day):
    return int(datetime.fromisoformat(day.replace(" ", "T") + "+08:00").timestamp()) * 1000


def same(a, b):
    assert isclose(a, b, rel_tol=1e-10, abs_tol=1e-8), (a, b)


def merge(rows):
    return rows[0][0], max(r[1] for r in rows), min(r[2] for r in rows), rows[-1][3]


def load(symbol):
    # Timestamped keys represent bar closing instants throughout this verifier.
    bar, volume, hour, closes = {}, {}, {}, {}
    for path in sorted((ROOT / "prior").rglob("*" + symbol + "*.json")):
        x = read(path)
        if isinstance(x, list):
            assert all(row[0] == x[0][0]+i*M for i, row in enumerate(x))
            u, marks, trades = x[0][0], [], [row[1:] for row in x]
        else:
            marks, trades = x.get("m", []), x.get("deals", [])
            if "start" in x:
                u = x["start"]
            elif path.name.startswith("main-"):
                u = ts("2026-10-01 00:00")
            elif path.name.startswith("sep-"):
                u = ts("2026-09-01 00:00") - 8*H
            elif path.parent.name in ("aug", "marks", "tape"):
                u = ts("2026-08-01 00:00" if path.parent.name == "aug" else "2026-07-01 00:00") - 8*H
            else:
                continue
            if x.get("warm"):
                for i, v in enumerate(x["warm"]):
                    hour[u+8*H-(99-i)*H] = tuple(v)
        assert u % Q == len(marks) % 15 == len(trades) % 15 == 0
        for i in range(0, len(marks), 15):
            t = u+(i+15)*M
            r = merge(marks[i:i+15])
            if t in bar:
                assert bar[t] == r
            bar[t] = r
            closes[t] = [j[3] for j in marks[i:i+15]]
        for i in range(0, len(trades), 15):
            t = u+(i+15)*M
            value = fsum(j[4] for j in trades[i:i+15])
            if t in volume:
                same(value, volume[t])
            volume[t] = value
    for t in bar:
        if not t % H and all(t-k*Q in bar for k in range(4)):
            hour[t] = merge([bar[t-k*Q] for k in (3, 2, 1, 0)])
    return bar, volume, hour, closes


def direction(hour, t):
    v = [hour[t//H*H-i*H] for i in range(24,-1,-1)]
    _, hi, low, c = merge(v[1:])
    pos = (c-low)/(hi-low)
    return int(pos > .65) - int(pos < .35), abs(c-v[0][3])/fsum(abs(r[3]-l[3]) for l,r in zip(v,v[1:]))


def audit(row, z, y, gate, markets):
    coin = z["s"][:3]
    bars, volume, hours, closes = markets[coin]
    peer, _, peer_hours, _ = markets["ETH" if coin=="BTC" else "BTC"]
    t, a, end = ts(z["signal"]), ts(z["origin"]), ts(z["lo"])+15*24*H
    assert z["t"]==t and z["originMs"]==a and a<t<end
    d, er = direction(hours, a)
    same(er, z["er"])
    same(direction(hours, t)[1], z["currentEr"])
    assert er<.3 and d==z["d"] and d*row["q"]>0 and not (coin=="BTC" and d<0)
    r = [bars[a-i*Q] for i in range(21,-1,-1)]
    atr = fsum(max(y0[1]-y0[2],abs(y0[1]-x0[3]),abs(y0[2]-x0[3])) for x0,y0 in zip(r[-15:-1],r[-14:]))/14
    same(atr,z["A"])
    same(r[-1][3],z["originClose"])
    v0=volume[a]
    ratio=v0/median(volume[a-i*Q] for i in range(1,21))
    same(ratio,z["originVolRatio"])
    same(v0,z["originVolume"])
    def bound(rows):
        return max(q[1] for q in rows) if d>0 else min(q[2] for q in rows)
    edge=bound(r[:-2])
    delta=d*(r[-1][3]-r[-2][3])
    base=d*(r[-2][3]-edge)>0 and 0<delta<=1.5*atr and ratio>=(1.5 if d>0 else 3)
    if base:
        assert z["source"]=="breakout"
    else:
        edge=bound(r[1:-1])
        assert z["source"]=="fast" and ratio>=3 and direction(peer_hours,a)[0]==d
        assert d*(r[-1][3]-edge)>=.25*atr and d*(r[-1][3]-r[-1][0])>0
    same(edge,z["E"])
    assert 1<=z["age"]==(t-a)//Q<=4
    for u0 in range(a+Q,t,Q):
        assert d*(bars[u0][3]-edge)>0 and d*(bars[u0][2 if d>0 else 1]-edge)>.25*atr
    o,hi,lo,c=bars[t]
    u=d*((lo if d>0 else hi)-edge)/atr
    b=d*(c-edge)/atr
    h=(c-lo if d>0 else hi-c)/(hi-lo) if hi!=lo else .5
    k=sum(d*(price-edge)>0 for price in closes[t])
    v=volume[t]/v0
    change=d*(peer[t][3]-peer[t][0])
    p=int(change>0)-int(change<0)
    assert b>0 and u<=.2500000001 and z["minuteClose"]==closes[t]
    for field,val in dict(open=o,high=hi,low=lo,C=c,u=u,b=b,h=h,k=k,v=v,p=p,vol=volume[t]).items():
        same(z[field],val)
    main=u>=-.25 and h>=2/3 and b>=.25
    for field,val in dict(H=main,D=k>=10,V=v<1,J=p>0,C=k>=10 and h>=2/3,U=main and v<1).items():
        assert z["accept"][field]==val
    for m in (30,60,120):
        tag,elapsed="open",None
        if t+m*M>end:
            tag="missing"
        else:
            for step in range(15,m+1,15):
                px=bars[t+step*M][3]
                if d*(px-c)>=atr:
                    tag="follow"
                elif d*(px-edge)<=0:
                    tag="lost"
                if tag!="open":
                    elapsed=step
                    break
        assert (y["tag"+str(m)],y["minutes"+str(m)])==(tag,elapsed)
    if t+Q>=end:
        assert not gate
        return False
    nxt=bars[t+Q][3]
    assert ts(gate["arrival"])==t+Q and gate["high"]==(d*(nxt-(hi if d>0 else lo))>0)
    same(gate["newRef"],nxt)
    same(gate["moveBP"],1e4*d*(nxt/c-1))
    if gate["accept"]=="other":
        # Source-signal collision is identified by the deployed signal generator.
        return False
    status=("against" if direction(hours,t+Q)[0]*d<0 else "lost" if d*(nxt-edge)<=0
            else "stalled" if d*(nxt-c)<=0 else "ok")
    assert gate["accept"]==status
    return True


def main():
    if not __debug__:
        raise RuntimeError("Do not use Python -O")
    features={z["key"]:z for z in read("out/main-features.json")}
    labels={z["key"]:z for z in read("out/main-labels.json")}
    gates={z["k"]:z for z in read("out/main-gate.json")}
    original=[r for r in read("ref/main.json")["records"] if r["n"]=="A" and r["g"] in ("dev","check") and r["reason"]=="retest"]
    assert len(original)==210 and sum(r["net"]>0 for r in original)==77
    markets={coin:load(coin) for coin in ("BTC","ETH")}
    checked=0
    counts=Counter()
    for row in original:
        key=row["s"]+"_"+row["signal"]
        try:
            checked+=audit(row,features[key],labels[key],gates.get(key),markets)
            counts[labels[key]["tag60"]]+=1
        except Exception:
            print("ERROR",key)
            raise
    print("PASS original 210 / features 210 / horizon labels 630 / gates",checked,"/ collision or boundary excluded",210-checked)
    print("PASS 60 min",dict(counts))


if __name__=="__main__":
    main()
