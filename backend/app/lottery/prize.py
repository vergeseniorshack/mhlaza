# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""中奖判定与金额计算。"""
from typing import Dict, Iterable, Optional
from . import combin as C
from .rules import get_game, prize_index


def front_back(game_type: str, front: Iterable[int], back: Iterable[int]):
    """校验一组号码（长度可为复式），返回 (sorted_front, sorted_back)。"""
    game = get_game(game_type)
    front = sorted(set(int(x) for x in front))
    back = sorted(set(int(x) for x in back))
    fmin, fmax = game["front"]["min"], game["front"]["max"]
    bmin, bmax = game["back"]["min"], game["back"]["max"]
    if not (game["front"]["count"] <= len(front) <= fmax) or any(not (fmin <= x <= fmax) for x in front):
        raise ValueError(f"{game['front']['label']}数量或范围非法：需 {game['front']['count']}~{fmax} 个、值 {fmin}-{fmax}")
    if not (game["back"]["count"] <= len(back) <= bmax) or any(not (bmin <= x <= bmax) for x in back):
        raise ValueError(f"{game['back']['label']}数量或范围非法：需 {game['back']['count']}~{bmax} 个、值 {bmin}-{bmax}")
    return front, back


def prize_amount(game_type: str, tier: int, assume_float: bool = False) -> Optional[float]:
    """奖级金额。固定奖直接给；浮动奖在 assume_float 时取假设值，否则 None。"""
    game = get_game(game_type)
    p = prize_index(game_type)[tier]
    if p["type"] == "fixed":
        return float(p["amount"])
    if assume_float:
        from ..config import ASSUME_PRIZE
        key = "first" if tier == 1 else "second"
        return float(ASSUME_PRIZE[game_type][key])
    return None


def settle_one(game_type: str, front: Iterable[int], back: Iterable[int],
               draw_front: Iterable[int], draw_back: Iterable[int]) -> dict:
    """判定单张（可复式）票命中某期：各奖级注数、命中数、注数、固定/浮动奖。"""
    game = get_game(game_type)
    front, back = front_back(game_type, front, back)
    df = set(int(x) for x in draw_front)
    db = set(int(x) for x in draw_back)
    m1 = len(set(front) & df)
    m2 = len(set(back) & db)
    tier_count = C.count_prizes_compound(front, back, df, db, game)
    fixed = 0.0
    float_tiers = []
    for tier, cnt in tier_count.items():
        amt = prize_amount(game_type, tier, assume_float=False)
        if amt is None:
            float_tiers.append(tier)
        else:
            fixed += amt * cnt
    return {
        "tier_count": tier_count,
        "fixed_winnings": fixed,
        "float_tiers": float_tiers,
        "front_hits": m1,
        "back_hits": m2,
        "combos": C.combo_count(front, back, game),
    }


def settle_winnings(game_type: str, settle: dict, assume_float: bool = False) -> float:
    """按是否启用假设浮动奖，计算单票总中奖金额。"""
    total = settle.get("fixed_winnings", 0.0) or 0.0
    if assume_float:
        for tier in settle.get("float_tiers", []):
            total += prize_amount(game_type, tier, assume_float=True) or 0.0
    return total


def aggregate_tier_counts(results: Iterable[dict]) -> Dict[int, int]:
    """把多次 settle_one 的 tier_count 累加。"""
    agg: Dict[int, int] = {}
    for r in results:
        for tier, cnt in (r.get("tier_count") or {}).items():
            agg[tier] = agg.get(tier, 0) + cnt
    return agg


def validate_single_note(game_type: str, front: Iterable[int], back: Iterable[int]):
    """校验一注为“单式”（非复式）——推荐/固定策略用。"""
    game = get_game(game_type)
    front, back = front_back(game_type, front, back)
    if len(front) != game["front"]["count"] or len(back) != game["back"]["count"]:
        raise ValueError(f"{game['name']}单式需 {game['front']['count']}+{game['back']['count']} 个号")
    return front, back