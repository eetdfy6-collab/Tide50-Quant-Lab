"""Read-only audit of exported BTC/ETH paper trades. Standard library only.

Run from any directory with 'python -B audit/verify_pairs.py [orders.csv]'.
All timestamps are milliseconds. Same-minute fills are ordered by the number
of already open positions at commit, not by the order in which trades closed.
"""
import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[1] / "out" / "orders.csv"
# Frozen OKX spec/okx_public.json in the input archive: lotSz * ctVal * ctMult.
STEP = {"BTCUSDT": .0001, "ETHUSDT": .001}
LIMIT = {"BTCUSDT": 350., "ETHUSDT": 9000.}
REQUIRED = set("key s d type in out reason equity margin N q entry exit fee fund net goal other maker".split())
NUM = "equity margin N q entry exit fee fund net goal".split()
EPS = 1e-6


def require(ok, row, note):
    if not ok:
        raise ValueError(f"line {row.get('_line')} {row.get('key')} {row.get('s')} "
                         f"{row.get('in')}: {note}")


def close(actual, expected, row, what, tol=EPS):
    require(math.isclose(actual, expected, abs_tol=tol, rel_tol=2e-9), row,
            f"{what}: {actual:.10g} vs {expected:.10g}")


def flag(v):
    if v in ("true", "True"):
        return 1
    if v in ("false", "False"):
        return 0
    return int(v)


def read_rows(path):
    groups = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as fp:
        source = csv.DictReader(fp)
        missing = REQUIRED.difference(source.fieldnames or ())
        if missing:
            raise ValueError(f"Missing columns {sorted(missing)}")
        for row in source:
            row["_line"] = source.line_num
            for field in ("in", "out", "d", "other", "maker"):
                row[field] = flag(row[field])
            if "reserved" in row:
                row["reserved"] = flag(row["reserved"])
                require(row["reserved"] in (0, 1), row, "reservation flag")
            for field in NUM:
                row[field] = float(row[field])
                require(math.isfinite(row[field]), row, f"nonfinite {field}")
            groups[row["key"]].append(row)
    if not groups:
        raise ValueError("No account rows to audit")
    return groups


def validate(key, rows):
    variant = next((name for name in ("D", "H", "EB") if f"_{name}_" in key), "")
    # Any positions closed exactly at the current minute have already left
    # before new offers. A stop in the fill minute has exit time t+59999.
    active = []
    cash = 100.
    pairs = []
    tp = 0
    reserved_count = 0
    inverted = 0
    for p in sorted(rows, key=lambda r: (r["in"], r["other"], r["maker"], r["s"])):
        require(p["s"] in STEP and p["d"] in (-1, 1), p, "unknown contract or direction")
        require(p["maker"] in (0, 1) and p["other"] in (0, 1), p, "position flags")
        require(0 < p["in"] < p["out"], p, "open/close chronology")
        require(min(p[k] for k in ("equity","entry","exit","margin","N")) > 0, p, "nonpositive price or equity")
        require(p["q"] * p["d"] > 0 and p["fee"] >= 0, p, "signed quantity or fee")
        for old in active:
            if old["out"] <= p["in"]:
                cash += old["net"]
        active = [q for q in active if q["out"] > p["in"]]
        require(len(active) == p["other"] and len(active) < 2, p, "open position count")
        require(all(p["s"] != old["s"] for old in active), p, "same-symbol overlap")
        if not active:
            # Prior realized gains already contain both fees and funding.
            # Open-position mark P&L cannot be reconstructed from orders alone.
            close(p["equity"], cash, p, "unencumbered equity", 2.e-5)
        same = bool(active and active[0]["d"] == p["d"])
        if variant == "D":
            require(not p.get("reserved", 0), p, "D filled despite a reserved direction")
        if variant == "H":
            require("reserved" in p, p, "missing reservation flag")
            reserved_count += p["reserved"]
            if same:
                old = active[0]
                if old["in"] == p["in"]:
                    # BTC proposals precede ETH proposals, but market fills
                    # precede maker fills. An ETH market fill may be first.
                    require({old["s"], p["s"]} == set(STEP), p, "simultaneous symbols")
                    for x in (p, old):
                        require(x["reserved"] == int(x["s"] == "ETHUSDT"),
                                x, "wrong simultaneous reservation order")
                    if old["s"] == "ETHUSDT":
                        require(p["maker"] and not old["maker"], p, "invalid maker sequencing")
                        inverted += 1
                else:
                    require(p["reserved"], p, "H missed an existing same-direction position")
            elif p["reserved"]:
                require(not active and p["s"] == "ETHUSDT", p, "unexplained reservation")
        if same:
            require(variant != "D", p, "D allowed a second same-side fill")
            old = active[0]
            amount = old["net"] + p["net"]
            # An order can overlap two others in succession. Pair totals must
            # not be accumulated to estimate portfolio returns.
            pairs.append((100 * amount / old["equity"], amount, old["in"], p["in"]))
        step = STEP[p["s"]]
        quantity = abs(p["q"])
        require(step - 1e-10 <= quantity <= LIMIT[p["s"]] + 1e-10, p, "size bounds")
        close(quantity / step, round(quantity / step), p, "lot step")
        close(p["N"], quantity * p["entry"], p, "notional")
        close(100 * p["margin"], p["N"], p, "leverage")
        budget = p["equity"] * (.025 if variant == "H" and p["reserved"] else .05)
        require(p["margin"] <= budget + EPS, p, f"margin exceeds {budget}")
        if variant:
            require(budget - p["margin"] < p["entry"] * step / 100 + EPS, p, "wrong budget or lot rounding")
        close(p["goal"], max(4., .8 * p["margin"]), p, "active take-profit floor")
        realized = p["q"] * (p["exit"] - p["entry"]) - p["fee"] + p["fund"]
        close(p["net"], realized, p, "net from executed prices")
        if p["reason"] in ("LOCK", "TP"):
            tp += 1
            require(realized + EPS >= p["goal"], p, "active take-profit under floor")
        active.append(p)
    cash += math.fsum(p["net"] for p in active)
    close(cash, 100 + math.fsum(p["net"] for p in rows), rows[0], "ending cash")
    worst = min(pairs) if pairs else None
    return cash, tp, len(pairs), worst, reserved_count, inverted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--detail", action="store_true", help="print non-full and non-base groups too")
    args = parser.parse_args()
    groups = read_rows(args.file)
    tp = pair_count = orders = unmatched = swaps = 0
    for key, rows in sorted(groups.items()):
        cash, n, count, worst, reserved, inverted = validate(key, rows)
        orders += len(rows)
        tp += n
        pair_count += count
        extra = ""
        if "_H_" in key:
            unmatched += reserved - count
            swaps += inverted
            extra = f" reserved={reserved} no_peer_fill={reserved-count} reordered={inverted}"
        if args.detail or key.startswith(("full_", "all_all_")) and key.endswith("_base"):
            pair = (f"{worst[0]:.4f}% net={worst[1]:.6f} entry_ms={worst[2]},{worst[3]}"
                    if worst else "none")
            print(f"{key} rows={len(rows)} end={cash:.6f} active_tp={n} same={count} worst={pair}{extra}")
    print(f"PASS pair audit cases={len(groups)} trades={orders} active_tp={tp} "
          f"same_pairs={pair_count} H_unmatched={unmatched} H_reordered={swaps}")


if __name__ == "__main__":
    main()
