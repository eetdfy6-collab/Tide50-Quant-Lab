"""Offline checks for the compact OKX samples. No network or writes.

Compact minute records have implicit timestamps. Start/end and row counts
check the implied grid. Raw source timestamps require outside/pull.py --verify.
"""
from datetime import datetime
from pathlib import Path
from math import isfinite
import json

ROOT = Path(__file__).resolve().parent
M = 60_000
H = 60 * M


def local(day):
    return int(datetime.fromisoformat(day + "T00:00:00+08:00").timestamp()) * 1000


def require(value, message):
    if not value:
        raise ValueError(message)


def number(value):
    return type(value) in (int, float) and isfinite(value)


def hours(data):
    require(len(data) % 60 == 0, "incomplete hour")
    result = []
    for offset in range(0, len(data), 60):
        rows = data[offset:offset + 60]
        result.append([rows[0][0], max(r[1] for r in rows),
                       min(r[2] for r in rows), rows[-1][3]])
    return result


def load(folder, symbol, begin, end):
    path = ROOT / folder / (symbol + ".json")
    label = f"{folder}/{symbol}"
    data = json.loads(path.read_bytes())
    require(type(data) is dict and set(data) == {"start", "end", "warm", "m", "deals", "f"},
            label + " fields")
    start = begin - 8 * H
    require(type(data["start"]) is int and type(data["end"]) is int
            and data["start"] == start and data["end"] == end, label + " endpoints")
    count = (end - start) // M
    for field, size, width in (("m", count, 4), ("deals", count, 5), ("warm", 100, 4)):
        rows = data[field]
        require(type(rows) is list and len(rows) == size, label + " length " + field)
        for idx, row in enumerate(rows):
            if type(row) is not list or len(row) != width or not all(map(number, row)):
                raise ValueError(f"{label} invalid {field}[{idx}]")
            o, h, low, c = row[:4]
            if not (0 < low <= o <= h and low <= c <= h):
                raise ValueError(f"{label} OHLC {field}[{idx}]")
            if width == 5 and row[4] < 0:
                raise ValueError(f"{label} negative volume {idx}")
    schedule = range(start, end + 1, 8 * H)
    require(type(data["f"]) is list and len(data["f"]) == len(schedule),
            label + " funding count")
    for idx, (row, ts) in enumerate(zip(data["f"], schedule, strict=True)):
        require(type(row) is list and len(row) == 2 and type(row[0]) is int
                and row[0] == ts and number(row[1]), f"{label} funding {idx}")
    require(hours(data["m"][:480]) == data["warm"][-8:], label + " warmup OHLC")
    return data


def check(symbol):
    boundary = local("2024-12-01")
    old = load("outside", symbol, local("2024-10-01"), boundary)
    nxt = load("reserve", symbol, boundary, local("2025-01-01"))
    overlap = (old["end"] - nxt["start"]) // M
    require(overlap == 480, symbol + " overlap length")
    for field in ("m", "deals"):
        require(old[field][-overlap:] == nxt[field][:overlap], symbol + " overlap " + field)
    require(hours(old["m"][-6000:]) == nxt["warm"], symbol + " overlap hours")
    require(old["f"][-2:] == nxt["f"][:2], symbol + " overlap funding")
    print(f"PASS {symbol} outside {len(old['m'])} minutes incl. 480 warmup, "
          f"{len(old['f'])} funding records incl. endpoints, "
          "reserve overlap 480 mark/trade pairs + 100 hours + 2 rates")


if __name__ == "__main__":
    for asset in ("BTC", "ETH"):
        check(asset)
