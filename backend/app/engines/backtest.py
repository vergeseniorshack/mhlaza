"""回测编排：策略回测 与 固定号码回测。"""
from typing import Dict, List

from ..lottery.rules import get_game
from ..lottery.prize import settle_one, settle_winnings
from .strategy import generate_tickets, make_context


def _tier_names(game_type: str) -> Dict[int, str]:
    return {p["tier"]: p["name"] for p in get_game(game_type)["prizes"]}


def _run(game_type: str, draws: List[dict], tickets_per_draw, assume_float: bool) -> Dict:
    """通用回测核心。tickets_per_draw(draw_index, past_draws) -> list[tickets]。"""
    game = get_game(game_type)
    price = game["unit_price"]
    total_cost = 0.0
    total_winnings = 0.0
    win_count = 0        # 中奖注数
    win_draws = 0        # 中奖期数
    tier_agg: Dict[int, int] = {}
    has_float = False
    series = []
    win_details = []

    for i, d in enumerate(draws):
        past = draws[:i]
        tickets = tickets_per_draw(i, past)
        cost = 0.0
        winnings = 0.0
        draw_tier: Dict[int, int] = {}
        draw_hits = 0
        for t in tickets:
            settle = settle_one(game_type, t["front"], t["back"], d["front"], d["back"])
            cost += settle["combos"] * price
            winnings += settle_winnings(game_type, settle, assume_float)
            if settle["float_tiers"]:
                has_float = True
            for tier, cnt in settle["tier_count"].items():
                draw_tier[tier] = draw_tier.get(tier, 0) + cnt
                tier_agg[tier] = tier_agg.get(tier, 0) + cnt
                win_count += cnt
            draw_hits += sum(settle["tier_count"].values())
        total_cost += cost
        total_winnings += winnings
        if draw_hits > 0:
            win_draws += 1
        series.append({
            "index": i, "date": d["date"], "issue": d["issue"],
            "cost": round(cost, 2), "winnings": round(winnings, 2),
            "cum_cost": round(total_cost, 2), "cum_winnings": round(total_winnings, 2),
        })
        if draw_hits > 0 and len(win_details) < 500:
            win_details.append({
                "date": d["date"], "issue": d["issue"], "tiers": draw_tier,
                "winnings": round(winnings, 2), "cost": round(cost, 2),
                "front": d["front"], "back": d["back"],
            })

    profit = total_winnings - total_cost
    return {
        "game_type": game_type,
        "draw_count": len(draws),
        "total_cost": round(total_cost, 2),
        "total_winnings": round(total_winnings, 2),
        "profit": round(profit, 2),
        "roi": round(profit / total_cost, 4) if total_cost else 0.0,
        "win_draws": win_draws,
        "win_count": win_count,
        "tier_counts": {str(k): v for k, v in sorted(tier_agg.items())},
        "tier_names": {str(k): v for k, v in _tier_names(game_type).items()},
        "has_float": has_float,
        "assume_float": assume_float,
        "series": series,
        "win_details": win_details,
    }


def run_strategy_backtest(game_type: str, draws: List[dict], strategy_cfg: dict,
                          seed: int = 20240101, assume_float: bool = True) -> Dict:
    """按策略逐期生成并回测。"""
    def tickets_per_draw(i, past):
        ctx = make_context(game_type, past, seed, i)
        return generate_tickets(strategy_cfg, ctx)

    result = _run(game_type, draws, tickets_per_draw, assume_float)
    result["strategy"] = {"kind": strategy_cfg["kind"], "params": strategy_cfg.get("params", {})}
    return result


def run_numbers_backtest(game_type: str, draws: List[dict], tickets: List[dict],
                         assume_float: bool = True) -> Dict:
    """固定号码集合（≤5 注，可复式）对全部历史逐期回测。"""
    for t in tickets:
        t["front"] = [int(x) for x in t["front"]]
        t["back"] = [int(x) for x in t["back"]]

    def tickets_per_draw(i, past):
        return tickets

    result = _run(game_type, draws, tickets_per_draw, assume_float)
    result["tickets"] = tickets
    return result