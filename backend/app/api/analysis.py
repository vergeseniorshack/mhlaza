"""技术指标分析接口。"""
from typing import Optional

from fastapi import APIRouter, Query

from .. import datalayer
from ..engines.analysis import compute_summary
from .utils import ok, fail, valid_game

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


@router.get("/{game}/summary")
def summary(game: str, last_n: Optional[int] = Query(default=None, alias="lastN")):
    valid_game(game)
    try:
        draws = datalayer.get_draws(game, last_n=last_n) if last_n else datalayer.get_draws(game)
    except Exception as e:  # noqa: BLE001
        raise fail(str(e))
    if not draws:
        raise fail("暂无历史数据，请先更新数据")
    return ok(compute_summary(game, draws))