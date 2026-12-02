# free signals: https://194-242-56-10.sslip.io/m/gh
"""模拟投注小游戏：按真实开奖日期构建时序，支持 ssq / dlt / both 三种模式。"""
from typing import List, Optional

from ..db import SessionLocal
from ..models import SsqDraw, DltDraw
from ..lottery.prize import settle_one, settle_winnings


def build_sequence(mode: str) -> List[dict]:
    """按 (date, game_type, issue) 升序，返回合并后的开奖时序。

    每条：{game_type, id, issue, date, front, back}
    真实日期(含休市/加奖)天然被尊重。
    """
    rows = []
    with SessionLocal() as s:
        if mode in ("ssq", "both"):
            for r in s.query(SsqDraw).all():
                import json
                rows.append({
                    "game_type": "ssq", "id": r.id, "issue": r.issue,
                    "date": r.draw_date.isoformat(),
                    "front": json.loads(r.red), "back": [int(r.blue)],
                })
        if mode in ("dlt", "both"):
            for r in s.query(DltDraw).all():
                import json
                rows.append({
                    "game_type": "dlt", "id": r.id, "issue": r.issue,
                    "date": r.draw_date.isoformat(),
                    "front": json.loads(r.front), "back": json.loads(r.back),
                })
    rows.sort(key=lambda x: (x["date"], x["game_type"], x["issue"]))
    return rows


def settle_game_bet(game_type: str, ticket: dict, draw: dict, assume_float: bool = True) -> dict:
    settle = settle_one(game_type, ticket["front"], ticket["back"], draw["front"], draw["back"])
    winnings = settle_winnings(game_type, settle, assume_float)
    return {
        "settle": settle,
        "winnings": winnings,
        "matched": {"front_hits": settle["front_hits"], "back_hits": settle["back_hits"]},
    }