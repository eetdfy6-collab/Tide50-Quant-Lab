"""Check the public Tide50 round 8 trade examples. Python 3.10+ standard library."""
from pathlib import Path
from datetime import datetime
from collections import Counter
import csv
import json
import math

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / "parameters.json").read_text("utf-8-sig"))
A, X, C = P["account"], P["exits"], P["cost"]
F, S = C["fee_per_leg"], C["adverse_slip_per_leg"]


def rounded(value, tick, up):
    units = (math.ceil if up else math.floor)(value / tick)
    return float(format(units * tick, ".13g"))


def close(value, expected, label):
    if not math.isclose(value, expected, abs_tol=1e-7, rel_tol=1e-10):
        raise ValueError(f"{label} {value} != {expected}")


def check(row):
    def f(col):
        return float(row[col])

    coin = row["币种"]
    inst = P["instruments"][coin]
    tick, step = inst["tick"], inst["lot_coin"]
    start = datetime.fromisoformat(row["确认时刻"])
    entry = datetime.fromisoformat(row["入场"])
    end = datetime.fromisoformat(row["平仓"])
    minutes = (entry - start).total_seconds() / 60
    assert 0 < (end-entry).total_seconds() <= X["max_hold_min"] * 60
    assert minutes == f("入场延迟分钟")
    assert f("原始量比") >= P["inputs"]["short_volume_ratio_min"] - 1e-8
    assert f("原始小时位置百分比") < 35 + 1e-6
    gate = P["execution"]
    ref = f("止损参考价")
    quote_ref = ref
    if coin == "BTC":
        assert row["下单分支"] == "wait"
        assert gate["btc"]["first_check_min"] <= minutes < gate["btc"]["expiry_exclusive_min"]
        quote_ref = f("确认收盘") * (1 + gate["btc"]["bounce_ratio"])
        close(quote_ref, f("BTC反弹线"), "bounce")
        assert f("前一分钟标记高") >= quote_ref - 1e-7
        close(ref, f("确认收盘"), "BTC ATR reference")
    elif row["下单分支"] == "retest":
        assert minutes in gate["eth"]["retest_checks_min"]
    else:
        assert minutes in gate["offer_delays_min"]
    assert abs(f("入场标记开") / quote_ref - 1) <= gate["max_abs_mark_deviation"] + 1e-9
    e = f("入场交易开") * (1 - S)
    x = f("平仓交易开") * (1 + S)
    close(e, f("入场成交价"), "entry")
    close(x, f("平仓成交价"), "exit")
    budget = A["per_entry_margin_fraction"] * f("开仓权益U") * A["leverage"]
    qty = math.floor(budget / (e * step) + 1e-10) * step
    assert inst["min_coin"] - 1e-10 <= qty <= inst["max_coin"] + 1e-10
    close(qty, f("数量币"), "size")
    margin = e * qty / A["leverage"]
    close(margin, f("保证金U"), "margin")
    r = min(X["stop_ratio_max"], max(X["stop_ratio_min"], X["atr_multiplier"] * f("确认ATR") / ref))
    close(r, f("止损比例"), "distance")
    stop = rounded(e * (1 + r), tick, False)
    protect = rounded(e * (1 - X["protection_move_once"]), tick, False)
    close(stop, f("初始止损"), "stop")
    close(protect, f("预设保护价"), "protected stop")
    close(e * (1 - X["protect_trigger_R"][coin] * r), f("保护启动价"), "arm")
    if row["保护启动时间"]:
        armed = datetime.fromisoformat(row["保护启动时间"])
        assert entry < armed <= end and armed.minute % 15 == 0
    close(protect if row["保护启动时间"] else stop, f("最终止损"), "last stop")
    close(rounded(e * (1 - X["take_R"] * r), tick, True), f("止盈目标"), "target")
    goal = max(X["minimum_net_usdt"], margin * X["minimum_net_fraction_of_margin"])
    close(goal, f("最低净利U"), "goal")
    fees = qty * (e + x) * F
    gross = qty * (f("入场交易开") - f("平仓交易开"))
    close(gross, f("毛盈亏U"), "gross")
    close(gross - qty * (e-x), f("滑点U"), "slippage")
    close(fees, f("手续费U"), "fee")
    net = qty * (e - x) - fees + f("资金费净U")
    close(net, f("净盈亏U"), "net")
    if row["退出原因"] == "主动止盈":
        assert net >= goal - 1e-7
    if row["退出原因"] == "移动保护":
        assert row["保护启动时间"]
    return net


def main():
    with (ROOT / "fills.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == P["sample"]["base_fills"]
    assert [int(r["序号"]) for r in rows] == list(range(1, len(rows)+1))
    total = A["initial_usdt"] + math.fsum(check(r) for r in rows)
    close(total, P["sample"]["ending_usdt"], "balance")
    print(f"PASS {len(rows)} fills, ending equity {total:.8f} USDT")
    print(dict(Counter(r["退出原因"] for r in rows)))


if __name__ == "__main__":
    main()
