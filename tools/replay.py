"""Offline checks. Test on temporary copies only. No exchange, cloud or API login."""
import csv
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "2026-12-23"
SOURCE = RESEARCH / "new-chat-2/wave100"
RUN = RESEARCH / "new-chat-3"
PROJECT = ROOT / "2026-12-13/new-chat"
NODE = shutil.which("node")

def check(ok, label):
    if not ok:
        raise RuntimeError(label)

def near(a, b):
    check(math.isclose(float(a), float(b), abs_tol=1e-7, rel_tol=1e-10), (a, b))

def run(script, cwd, *args):
    p = subprocess.run([NODE, str(script), *map(str, args)], cwd=cwd,
                       capture_output=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise RuntimeError(p.stdout + p.stderr)
    print("PASS", Path(script).name)

def results(actual, stored):
    if isinstance(stored, dict):
        check(actual.keys() == stored.keys(), "different keys")
        for k in stored:
            results(actual[k], stored[k])
    elif isinstance(stored, list):
        check(len(actual) == len(stored), "different length")
        for v, s in zip(actual, stored):
            results(v, s)
    elif isinstance(stored, (float, int)) and type(stored) is not bool:
        near(actual, stored)
    else:
        check(actual == stored, "different literal")

def csv_rows(name):
    with (RUN / "outputs" / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))[1:]

def verify_tables(data):
    scenarios = csv_rows("BG_fee_scenarios.csv")
    trades = csv_rows("BG_fee_trades.csv")
    series = data["all"] + data["rolling"]
    check(len(series) == len(scenarios) == 296, "windows")
    check(len(trades) == 425, "trade rows")
    n = 0
    for z, row in zip(series, scenarios):
        for i, key in [(3,"cost"),(4,"openN"),(5,"w"),(6,"netWin65"),(7,"feeTotal"),
                       (8,"slippage"),(9,"funding"),(10,"bottom"),(12,"cash"),
                       (14,"after60"),(16,"after65")]:
            near(row[i],z[key])
        near(row[11], z["dd"]*100)
        near(row[13], z["feeTotal"]*.60)
        near(row[15], z["feeTotal"]*.65)
        near(row[17], z["after65"]-100)
        for r in [.60,.65]:
            near(z["cash"] + r*z["feeTotal"], z["after"+str(round(100*r))])
        for t in z.get("trades", []):
            line = trades[n]
            check(line[4] == t["s"] and line[8] == t["why"], "trade order")
            for i, key in enumerate(["equity","margin","notional","entry","exit","fees","slip","fund","net"],9):
                near(line[i],t[key])
            for i,r in [(18,.6),(20,.65)]:
                near(line[i], r*t["fees"])
                near(line[i+1], t["net"]+r*t["fees"])
            n+=1
    check(n == len(trades), "count")
    print("PASS 296 scenarios and 425 trade rows. Windows overlap.")

def main():
    check(NODE, "Node.js 24 required")
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".check-") as scratch:
        tmp = Path(scratch)
        src = PROJECT / "work/dec23"
        app = PROJECT / "outputs/Tide50Cloud"
        run(src / "grid-test.mjs",app)
        lev = tmp / "lev100"
        lev.mkdir()
        for f in ["smoke.mjs","before.json"]:
            shutil.copyfile(src / "lev100" / f, lev / f)
        shutil.copytree(src / "lev100/prior", lev / "prior")
        run(lev / "smoke.mjs",app)
        part = tmp / "monthfxg"
        part.mkdir()
        (tmp / "transfer").mkdir()
        shutil.copyfile(RUN / "transfer/rules.mjs", tmp / "transfer/rules.mjs")
        for f in ["bitget-fees.mjs","monthly.json","crossmonth.json"]:
            shutil.copyfile(RUN / "monthfxg" / f, part / f)
        run(part / "bitget-fees.mjs",part,SOURCE)
        actual = json.loads((part / "bitget-fees.json").read_text(encoding="utf-8"))
        stored = json.loads((RUN / "monthfxg/bitget-fees.json").read_text(encoding="utf-8"))
        results(actual,stored)
        verify_tables(actual)
        print("Normal slippage. Independent 100-USDT initial balances:")
        for z in actual["all"]:
            if z["cost"]==1:
                print(z["term"], z["openN"], "trades | 0%, 60%, 65%:", *(round(z[k],4) for k in ["cash","after60","after65"]))

if __name__=="__main__":
    main()
