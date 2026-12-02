# free signals: https://194-242-56-10.sslip.io/m/gh
"""奖级规则接口（供前端展示与结算对齐）。"""
from fastapi import APIRouter

from ..lottery.rules import get_game
from .utils import ok, valid_game

router = APIRouter(prefix="/api/prize", tags=["prize"])


@router.get("/{game}")
def prize(game: str):
    valid_game(game)
    g = get_game(game)
    return ok({
        "game_type": g["game_type"],
        "name": g["name"],
        "front": g["front"],
        "back": g["back"],
        "unit_price": g["unit_price"],
        "draw_weekdays": g["draw_weekdays"],
        "draw_weekday_text": g["draw_weekday_text"],
        "draw_time": g["draw_time"],
        "prizes": g["prizes"],
    })