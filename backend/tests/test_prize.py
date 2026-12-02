# free signals: https://194-242-56-10.sslip.io/m/gh
"""中奖判定单元测试：覆盖双色球 6 奖级、大乐透 9 奖级的每种命中组合。"""
import pytest

from app.lottery.prize import settle_one


SSQ_DRAW_FRONT = [1, 2, 3, 4, 5, 6]
SSQ_DRAW_BACK = [1]


@pytest.mark.parametrize("front,back,tier,amount", [
    ([1, 2, 3, 4, 5, 6], [1], 1, None),       # 6+1 一等(浮动)
    ([1, 2, 3, 4, 5, 6], [2], 2, None),       # 6+0 二等(浮动)
    ([1, 2, 3, 4, 5, 10], [1], 3, 3000),      # 5+1 三等
    ([1, 2, 3, 4, 5, 10], [2], 4, 200),       # 5+0 四等
    ([1, 2, 3, 4, 11, 12], [1], 4, 200),      # 4+1 四等
    ([1, 2, 3, 4, 11, 12], [2], 5, 10),       # 4+0 五等
    ([1, 2, 3, 11, 12, 13], [1], 5, 10),      # 3+1 五等
    ([1, 2, 11, 12, 13, 14], [1], 6, 5),      # 2+1 六等
    ([1, 11, 12, 13, 14, 15], [1], 6, 5),     # 1+1 六等
    ([11, 12, 13, 14, 15, 16], [1], 6, 5),    # 0+1 六等
])
def test_ssq_single(front, back, tier, amount):
    s = settle_one("ssq", front, back, SSQ_DRAW_FRONT, SSQ_DRAW_BACK)
    assert s["tier_count"] == {tier: 1}
    if amount is None:
        assert tier in s["float_tiers"]
    else:
        assert s["fixed_winnings"] == amount


def test_ssq_no_prize():
    s = settle_one("ssq", [11, 12, 13, 14, 15, 16], [2], SSQ_DRAW_FRONT, SSQ_DRAW_BACK)
    assert s["tier_count"] == {}
    assert s["fixed_winnings"] == 0


DLT_DRAW_FRONT = [1, 2, 3, 4, 5]
DLT_DRAW_BACK = [1, 2]


@pytest.mark.parametrize("front,back,tier,amount", [
    ([1, 2, 3, 4, 5], [1, 2], 1, None),       # 5+2 一等
    ([1, 2, 3, 4, 5], [1, 3], 2, None),       # 5+1 二等
    ([1, 2, 3, 4, 5], [3, 4], 3, 10000),      # 5+0 三等
    ([1, 2, 3, 4, 6], [1, 2], 4, 3000),       # 4+2 四等
    ([1, 2, 3, 4, 6], [1, 3], 5, 300),        # 4+1 五等
    ([1, 2, 3, 6, 7], [1, 2], 6, 200),        # 3+2 六等
    ([1, 2, 3, 4, 6], [3, 4], 7, 100),        # 4+0 七等
    ([1, 2, 3, 6, 7], [1, 3], 8, 15),         # 3+1 八等
    ([1, 2, 6, 7, 8], [1, 2], 8, 15),         # 2+2 八等
    ([1, 2, 3, 6, 7], [3, 4], 9, 5),          # 3+0 九等
    ([1, 2, 6, 7, 8], [1, 3], 9, 5),          # 2+1 九等
    ([1, 6, 7, 8, 9], [1, 2], 9, 5),          # 1+2 九等
    ([6, 7, 8, 9, 10], [1, 2], 9, 5),         # 0+2 九等
])
def test_dlt_single(front, back, tier, amount):
    s = settle_one("dlt", front, back, DLT_DRAW_FRONT, DLT_DRAW_BACK)
    assert s["tier_count"] == {tier: 1}
    if amount is None:
        assert tier in s["float_tiers"]
    else:
        assert s["fixed_winnings"] == amount


def test_compound_matches_expansion():
    """组合计数中奖 == 逐注展开中奖（双色球 + 大乐透）。"""
    from app.lottery.combin import expand_ticket, count_prizes_compound, tier_for
    from app.lottery.rules import get_game

    cases = [
        ("ssq", [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [1, 2], [1, 2, 3, 4, 5, 6], [1]),
        ("dlt", [1, 2, 3, 4, 5, 6, 7, 8], [1, 2, 3], [1, 2, 3, 4, 5], [1, 2]),
    ]
    for game_type, fsel, bsel, df, db in cases:
        game = get_game(game_type)
        compound = count_prizes_compound(fsel, bsel, df, db, game)
        brute = {}
        for f, b in expand_ticket(fsel, bsel, game):
            t = tier_for(len(f & set(df)), len(b & set(db)), game)
            if t is not None:
                brute[t] = brute.get(t, 0) + 1
        assert compound == brute, f"{game_type}: {compound} != {brute}"