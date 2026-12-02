# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""组合数学：组合数、复式展开、组合计数中奖。

单张复式按 (front 选出 kf 个) × (back 选出 kb 个) 展开。
"""
from itertools import combinations
from math import comb as _comb
from typing import Iterable, List, Tuple


def nCk(n: int, k: int) -> int:
    if k < 0 or k > n:
        return 0
    return _comb(n, k)


def combo_count(front_sel: Iterable[int], back_sel: Iterable[int], game: dict) -> int:
    """复式注数 = C(front 选数, kf) * C(back 选数, kb)。"""
    kf = game["front"]["count"]
    kb = game["back"]["count"]
    return nCk(len(tuple(front_sel)), kf) * nCk(len(tuple(back_sel)), kb)


def expand_ticket(front_sel: Iterable[int], back_sel: Iterable[int], game: dict) -> List[Tuple[frozenset, frozenset]]:
    """逐注展开复式（仅用于小注数校验/展示）。"""
    kf = game["front"]["count"]
    kb = game["back"]["count"]
    fronts = list(combinations(sorted(front_sel), kf))
    backs = list(combinations(sorted(back_sel), kb))
    return [(frozenset(f), frozenset(b)) for f in fronts for b in backs]


def count_prizes_compound(selected_front, selected_back, draw_front, draw_back, game: dict) -> dict:
    """组合计数：返回 {tier: 中奖注数}（不含 0 的等级不出现）。

    中奖命中数 m1=|选中front∩开奖front|，m2=|选中back∩开奖back|。
    落在某奖级某命中组 (p1,p2) 的注数 = C(m1,p1)*C(n1-m1,kf-p1) * C(m2,p2)*C(n2-m2,kb-p2)。
    全部命中组求和即该奖级中奖注数。
    """
    n1 = len(selected_front)
    n2 = len(selected_back)
    kf = game["front"]["count"]
    kb = game["back"]["count"]
    m1 = len(set(selected_front) & set(draw_front))
    m2 = len(set(selected_back) & set(draw_back))

    result: dict = {}
    for p in game["prizes"]:
        cnt = 0
        for (p1, p2) in p["matches"]:
            cnt += nCk(m1, p1) * nCk(n1 - m1, kf - p1) * nCk(m2, p2) * nCk(n2 - m2, kb - p2)
        if cnt > 0:
            result[p["tier"]] = cnt
    return result


def tier_for(front_hits: int, back_hits: int, game: dict):
    """单注 (front_hits, back_hits) → 奖级或 None。"""
    for p in game["prizes"]:
        if (front_hits, back_hits) in p["matches"]:
            return p["tier"]
    return None