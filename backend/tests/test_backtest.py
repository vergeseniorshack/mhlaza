# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""回测引擎单元测试。"""
from app.engines.backtest import run_strategy_backtest, run_numbers_backtest


def _draws():
    return [
        {"issue": "001", "date": "2020-01-01", "front": [1, 2, 3, 4, 5, 6], "back": [1]},
        {"issue": "002", "date": "2020-01-02", "front": [1, 2, 3, 4, 5, 10], "back": [1]},
        {"issue": "003", "date": "2020-01-03", "front": [11, 12, 13, 14, 15, 16], "back": [2]},
    ]


def test_strategy_backtest_fixed():
    cfg = {"kind": "fixed", "params": {"front": [1, 2, 3, 4, 5, 6], "back": [1]}}
    r = run_strategy_backtest("ssq", _draws(), cfg, seed=1, assume_float=True)
    assert r["draw_count"] == 3
    assert r["total_cost"] == 6.0
    assert r["total_winnings"] == 5_000_000 + 3000
    assert r["win_draws"] == 2
    assert r["win_count"] == 2
    assert r["tier_counts"] == {"1": 1, "3": 1}


def test_strategy_backtest_no_float_assumption():
    cfg = {"kind": "fixed", "params": {"front": [1, 2, 3, 4, 5, 6], "back": [1]}}
    r = run_strategy_backtest("ssq", _draws(), cfg, seed=1, assume_float=False)
    assert r["total_winnings"] == 3000            # 浮动奖不计金额
    assert r["has_float"] is True
    assert r["tier_counts"] == {"1": 1, "3": 1}


def test_numbers_backtest():
    tickets = [{"front": [1, 2, 3, 4, 5, 6], "back": [1]}]
    r = run_numbers_backtest("ssq", _draws(), tickets, assume_float=True)
    assert r["total_cost"] == 6.0
    assert r["win_count"] == 2
    assert r["tier_counts"] == {"1": 1, "3": 1}


def test_numbers_backtest_compound():
    # 复式：红 1-10、蓝 1-2，对第 1、2 期均覆盖 6+1 与 6+0
    tickets = [{"front": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "back": [1, 2]}]
    r = run_numbers_backtest("ssq", _draws(), tickets, assume_float=True)
    # 每期成本 C(10,6)*C(2,1)*2 = 840
    assert r["total_cost"] == 840 * 3
    assert r["tier_counts"]["1"] == 2
    assert r["tier_counts"]["2"] == 2