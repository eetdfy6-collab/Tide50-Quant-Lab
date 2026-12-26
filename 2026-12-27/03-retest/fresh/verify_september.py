"""Check the BTC/ETH September 2024 sample offline, including the adjacent pre-roll.

With --raw, also check every API response and the compact conversion.
Use --outside PATH to point at the existing October/November directory.
When that directory is unavailable, this tool can compare the pre-roll digests
captured from the adjacent October data on the research computer.
"""
from argparse import ArgumentParser
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from math import isfinite
import json
import os
import subprocess
import sys

HOME = Path(__file__).resolve().parent
M = 60000
H = 60 * M
SYM = ("BTC", "ETH")


def iso(date):
    return int(datetime.fromisoformat(date + "T00:00:00+08:00").timestamp()) * 1000


START = iso("2024-09-01") - 8 * H
END = iso("2024-10-01")


def require(check, label):
    if not check:
        raise ValueError(label)


def digest(rows):
    return sha256(json.dumps(rows, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def hourly(rows):
    require(len(rows) % 60 == 0, "partial hour")
    data = []
    for j in range(0, len(rows), 60):
        batch = rows[j:j + 60]
        data.append([batch[0][0], max(r[1] for r in batch), min(r[2] for r in batch), batch[-1][3]])
    return data


def october(directory):
    data = {}
    for s in SYM:
        p = directory / (s + ".json")
        nxt = json.loads(p.read_bytes())
        require(nxt["start"] == END - 8 * H and nxt["end"] == iso("2024-12-01"), str(p))
        data[s] = dict(file=sha256(p.read_bytes()).hexdigest(),
                       m=digest(nxt["m"][:480]), deals=digest(nxt["deals"][:480]),
                       warm=digest(nxt["warm"]), f=digest(nxt["f"][:2]))
    return data


def record(path, data):
    blob = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True).encode()
    if not path.exists():
        with path.open("xb") as stream:
            stream.write(blob)
    require(path.read_bytes() == blob, str(path))


def compact(s, ref):
    p = HOME / (s + ".json")
    data = json.loads(p.read_bytes())
    require(set(data) == {"start", "end", "warm", "m", "deals", "f"}, s + " unexpected schema")
    require(data["start"] == START and data["end"] == END, s + " period")
    for name, count, width in (("m", 43680, 4), ("deals", 43680, 5), ("warm", 100, 4)):
        require(len(data[name]) == count, s + " " + name)
        for i, r in enumerate(data[name]):
            require(len(r) == width and all(type(n) in (int, float) and isfinite(n) for n in r),
                    (s, name, i, "width or values"))
            o, h, low, c = r[:4]
            require(0 < low <= min(o, c) <= max(o, c) <= h, (s, name, i, "OHLC"))
            if width == 5:
                require(r[4] >= 0, (s, name, i, "volume"))
    schedule = list(range(START, END + 1, 8 * H))
    require(len(schedule) == 92 and [v[0] for v in data["f"]] == schedule, s + " funding clock")
    require(all(len(r) == 2 and isfinite(r[1]) for r in data["f"]), s + " funding values")
    require(hourly(data["m"][:480]) == data["warm"][-8:], s + " local warmup")
    require(digest(hourly(data["m"][-6000:])) == ref["warm"], s + " 100 hourly seam")
    require(digest(data["f"][-2:]) == ref["f"], s + " two funding records at seam")
    for field in ("m", "deals"):
        require(digest(data[field][-480:]) == ref[field], s + " 480 minutes at seam " + field)
    print("PASS", s, "43680 minute pairs, 92 rates, warmup 100h, October overlap 480m + 100h + 2 rates",
          p.stat().st_size, sha256(p.read_bytes()).hexdigest())


def main():
    parser = ArgumentParser()
    parser.add_argument("--outside", type=Path)
    parser.add_argument("--raw", action="store_true")
    parser.add_argument("--capture-adjacent", action="store_true", help="Record the October reference digests once")
    options = parser.parse_args()
    dest = HOME / "october_reference.json"
    reference = options.outside
    if reference is None:
        search = [HOME.parent / "outside", HOME.parent.parent / "Trend" / "outside"]
        if "TREND_HOME" in os.environ:
            search.insert(0, Path(os.environ["TREND_HOME"]) / "outside")
        reference = next((p for p in search if (p / "BTC.json").exists()), None)
    if options.capture_adjacent:
        require(reference is not None, "need --outside PATH to capture references")
        record(dest, october(reference))
        print("PASS reference captured", dest.stat().st_size)
        return
    ref = json.loads(dest.read_bytes())
    if reference is not None:
        require(october(reference) == ref, "October source changed")
        print("PASS October/November compact inputs compared directly")
    else:
        print("Using archived October pre-roll digests")
    for s in SYM:
        compact(s, ref[s])
    if options.raw:
        raw = HOME / "raw"
        require(len(list(raw.glob("*.json"))) == 1229, "expected 1228 API pages plus funding index")
        require(len(list(raw.glob("*.zip"))) == 6, "expected six funding archives")
        for s in SYM:
            for month in ("08", "09", "10"):
                require((raw / f"{s}-USDT-SWAP-fundingrates-2024-{month}.zip").is_file(),
                        (s, month, "missing rate archive"))
        subprocess.run([sys.executable, "-B", "-X", "utf8", str(HOME / "pull.py"), "--verify"],
                       cwd=HOME, check=True)
        print("PASS public cache 1228 candle responses + funding index + six monthly archives")


if __name__ == "__main__":
    main()
