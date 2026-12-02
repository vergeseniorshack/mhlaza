# free signals: https://194-242-56-10.sslip.io/m/gh
# -*- coding: utf-8 -*-
"""离线核心逻辑自检（仅依赖标准库，无需安装第三方包）。
用法：venv\\Scripts\\python.exe scripts\\verify_core.py
"""
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

PASS = 0
FAIL = 0


def check(name, fn):
    global PASS, FAIL
    try:
        fn()
        PASS += 1
        print(f"  ok  {name}")
    except Exception as e:  # noqa: BLE001
        FAIL += 1
        print(f"FAIL  {name}\n      {e}")
        traceback.print_exc()


def eq(a, b, msg=""):
    assert a == b, f"{msg} 实际 {a!r} != 期望 {b!r}"


print("== 奖级判定（双色球 6 奖级 / 大乐透 9 奖级）==")
from app.lottery.prize import settle_one, settle_winnings, settle_one  # noqa
from app.lottery.prize import front_back


def ssq_cases():
    D = ([1, 2, 3, 4, 5, 6], [1])
    cases = [
        ([1, 2, 3, 4, 5, 6], [1], 1),
        ([1, 2, 3, 4, 5, 6], [2], 2),
        ([1, 2, 3, 4, 5, 10], [1], 3),
        ([1, 2, 3, 4, 5, 10], [2], 4),
        ([1, 2, 3, 4, 11, 12], [1], 4),
        ([1, 2, 3, 4, 11, 12], [2], 5),
        ([1, 2, 3, 11, 12, 13], [1], 5),
        ([1, 2, 11, 12, 13, 14], [1], 6),
        ([1, 11, 12, 13, 14, 15], [1], 6),
        ([11, 12, 13, 14, 15, 16], [1], 6),
    ]
    amounts = {3: 3000, 4: 200, 5: 10, 6: 5}
    for f, b, tier in cases:
        s = settle_one("ssq", f, b, D[0], D[1])
        eq(s["tier_count"], {tier: 1}, f"ssq {f}+{b}")
        if tier in amounts:
            eq(s["fixed_winnings"], amounts[tier], f"ssq固定奖 {tier}")
    # 未中奖
    s = settle_one("ssq", [11, 12, 13, 14, 15, 16], [2], D[0], D[1])
    eq(s["tier_count"], {}, "ssq 未中奖")


def dlt_cases():
    D = ([1, 2, 3, 4, 5], [1, 2])
    cases = [
        ([1, 2, 3, 4, 5], [1, 2], 1),
        ([1, 2, 3, 4, 5], [1, 3], 2),
        ([1, 2, 3, 4, 5], [3, 4], 3),
        ([1, 2, 3, 4, 6], [1, 2], 4),
        ([1, 2, 3, 4, 6], [1, 3], 5),
        ([1, 2, 3, 6, 7], [1, 2], 6),
        ([1, 2, 3, 4, 6], [3, 4], 7),
        ([1, 2, 3, 6, 7], [1, 3], 8),
        ([1, 2, 6, 7, 8], [1, 2], 8),
        ([1, 2, 3, 6, 7], [3, 4], 9),
        ([1, 2, 6, 7, 8], [1, 3], 9),
        ([1, 6, 7, 8, 9], [1, 2], 9),
        ([6, 7, 8, 9, 10], [1, 2], 9),
    ]
    amounts = {3: 10000, 4: 3000, 5: 300, 6: 200, 7: 100, 8: 15, 9: 5}
    for f, b, tier in cases:
        s = settle_one("dlt", f, b, D[0], D[1])
        eq(s["tier_count"], {tier: 1}, f"dlt {f}+{b}")
        if tier in amounts:
            eq(s["fixed_winnings"], amounts[tier], f"dlt固定奖 {tier}")


def compound():
    from app.lottery.combin import expand_ticket, count_prizes_compound, tier_for
    from app.lottery.rules import get_game
    cases = [
        ("ssq", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [1, 2], [1, 2, 3, 4, 5, 6], [1]),
        ("dlt", [1, 2, 3, 4, 5, 6, 7, 8], [1, 2, 3], [1, 2, 3, 4, 5], [1, 2]),
    ]
    for gt, fs, bs, df, db in cases:
        compound_map = count_prizes_compound(fs, bs, df, db, get_game(gt))
        brute = {}
        for f, b in expand_ticket(fs, bs, get_game(gt)):
            t = tier_for(len(f & set(df)), len(b & set(db)), get_game(gt))
            if t is not None:
                brute[t] = brute.get(t, 0) + 1
        eq(compound_map, brute, f"{gt} 组合计数 vs 展开")


check("双色球奖级覆盖", ssq_cases)
check("大乐透奖级覆盖", dlt_cases)
check("复式组合计数 == 逐注展开", compound)

print("== 分析指标 ==")
from app.engines.analysis import compute_summary, ac_value


def ac():
    eq(ac_value([1, 2, 3, 4, 5, 6]), 0)
    eq(ac_value([1, 3, 5, 7, 9, 11]), 0)


def freq_miss():
    D = [
        {"issue": "001", "date": "2020-01-01", "front": [1, 2, 3, 4, 5, 6], "back": [1]},
        {"issue": "002", "date": "2020-01-02", "front": [1, 2, 3, 4, 5, 7], "back": [2]},
        {"issue": "003", "date": "2020-01-03", "front": [8, 9, 10, 11, 12, 13], "back": [1]},
    ]
    s = compute_summary("ssq", D)
    eq(s["front"]["frequencies"]["1"], 2)
    eq(s["front"]["frequencies"]["33"], 0)
    eq(s["front"]["omissions"]["33"]["current"], 3)
    eq(s["front"]["omissions"]["1"]["current"], 1)


check("AC 值", ac)
check("频率与遗漏", freq_miss)

print("== 策略生成 ==")
from app.engines.strategy import generate_tickets, make_context
from app.lottery.rules import get_game


def strat_valid():
    dr = []
    for i in range(30):
        dr.append({"issue": str(i), "date": f"2020-01-{i+1:02d}",
                   "front": sorted([(i * 7 + j) % 33 + 1 for j in range(6)]), "back": [(i % 16) + 1]})
    for kind, params in [
        ("hot", {"tickets": 1}), ("cold", {"tickets": 1}), ("random", {"tickets": 3}),
        ("fixed", {"front": [1, 2, 3, 4, 5, 6], "back": [7]}),
        ("composite", {"tickets": 1, "sum_range": [80, 130], "odd_range": [2, 5], "no_consecutive": True}),
        ("kilkeep", {"tickets": 1, "dan_front": [1, 2], "dan_back": [3], "fill": "hot", "top": 8}),
    ]:
        g = get_game("ssq")
        tks = generate_tickets({"kind": kind, "params": params}, make_context("ssq", dr, 5, 10))
        assert len(tks) >= 1
        for t in tks:
            eq(len(t["front"]), g["front"]["count"], f"{kind} 前区数量")
            eq(len(t["back"]), g["back"]["count"], f"{kind} 后区数量")
            assert all(g["front"]["min"] <= n <= g["front"]["max"] for n in t["front"])
        if kind == "fixed":
            eq(tks[0]["front"], [1, 2, 3, 4, 5, 6])


def strat_determinism():
    dr = [{"issue": str(i), "date": "2020-01-01", "front": [1, 2, 3, 4, 5, 6], "back": [1]} for i in range(10)]
    a = generate_tickets({"kind": "random", "params": {"tickets": 5}}, make_context("ssq", dr, 42, 3))
    b = generate_tickets({"kind": "random", "params": {"tickets": 5}}, make_context("ssq", dr, 42, 3))
    eq(a, b, "随机策略确定性")


def strat_composite_filter():
    dr = []
    for i in range(30):
        dr.append({"issue": str(i), "date": f"2020-01-{i+1:02d}",
                   "front": sorted([(i * 7 + j) % 33 + 1 for j in range(6)]), "back": [(i % 16) + 1]})
    tks = generate_tickets(
        {"kind": "composite", "params": {"tickets": 15, "sum_range": [80, 130],
                                         "odd_range": [2, 5], "no_consecutive": True}},
        make_context("ssq", dr, 7, 20),
    )
    assert len(tks) == 15
    for t in tks:
        s = sorted(t["front"])
        assert 80 <= sum(s) <= 130, f"和值越界 {sum(s)}"
        odd = sum(1 for n in s if n % 2 == 1)
        assert 2 <= odd <= 5, f"奇数个数越界 {odd}"
        assert not any(s[i] == s[i - 1] + 1 for i in range(1, len(s))), f"存在连号 {s}"


check("策略生成合法性", strat_valid)
check("策略确定性", strat_determinism)
check("条件组合过滤生效", strat_composite_filter)

print("== 回测 ==")
from app.engines.backtest import run_strategy_backtest, run_numbers_backtest


def bt_fixed():
    dr = [
        {"issue": "001", "date": "2020-01-01", "front": [1, 2, 3, 4, 5, 6], "back": [1]},
        {"issue": "002", "date": "2020-01-02", "front": [1, 2, 3, 4, 5, 10], "back": [1]},
        {"issue": "003", "date": "2020-01-03", "front": [11, 12, 13, 14, 15, 16], "back": [2]},
    ]
    cfg = {"kind": "fixed", "params": {"front": [1, 2, 3, 4, 5, 6], "back": [1]}}
    r = run_strategy_backtest("ssq", dr, cfg, seed=1, assume_float=True)
    eq(r["total_cost"], 6.0, "总投入")
    eq(r["total_winnings"], 5_000_000 + 3000, "总中奖(假设浮动)")
    eq(r["win_draws"], 2)
    eq(r["tier_counts"], {"1": 1, "3": 1})


def bt_compound():
    dr = [
        {"issue": "001", "date": "2020-01-01", "front": [1, 2, 3, 4, 5, 6], "back": [1]},
        {"issue": "002", "date": "2020-01-02", "front": [1, 2, 3, 4, 5, 10], "back": [1]},
        {"issue": "003", "date": "2020-01-03", "front": [11, 12, 13, 14, 15, 16], "back": [2]},
    ]
    tks = [{"front": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "back": [1, 2]}]
    r = run_numbers_backtest("ssq", dr, tks, assume_float=True)
    eq(r["total_cost"], 840 * 3, "复式总成本")
    # 第1、2期开奖号码均在复式范围内 → 各命中 6+1（一等）与 6+0（二等）
    eq(r["tier_counts"]["1"], 2)
    eq(r["tier_counts"]["2"], 2)


check("策略回测(守号)", bt_fixed)
check("号码回测(复式)", bt_compound)

print("== 推荐 ==")
from app.engines.recommend import generate_recommendation


def rec():
    dr = [
        {"issue": str(i), "date": f"2020-01-{i+1:02d}",
         "front": sorted([(i * 7 + j) % 33 + 1 for j in range(6)]), "back": [(i % 16) + 1]}
        for i in range(50)
    ]
    r = generate_recommendation("ssq", dr, 5)
    eq(len(r["notes"]), 5)
    for n in r["notes"]:
        eq(len(n["front"]), 6)
        eq(len(n["back"]), 1)
        assert all(1 <= x <= 33 for x in n["front"])
    r2 = generate_recommendation("dlt", dr, 5)
    for n in r2["notes"]:
        eq(len(n["front"]), 5)
        eq(len(n["back"]), 2)


check("推荐五注", rec)

print(f"\n结果：{PASS} 通过, {FAIL} 失败")
sys.exit(1 if FAIL else 0)