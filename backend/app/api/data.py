# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""数据抓取与查询接口。"""
import threading
from typing import Optional

from fastapi import APIRouter, Query

from .. import datalayer
from ..fetcher import service
from .utils import ok, fail, valid_game

router = APIRouter(prefix="/api/data", tags=["data"])


@router.get("/status")
def status():
    return ok(service.data_status())


def _run_update(game_types):
    if game_types in ("ssq", "dlt"):
        service.fetch_and_store(game_types)
    else:
        service.update_all()


@router.post("/update")
def update(body: dict):
    game_types = (body or {}).get("game_type", "both")
    if game_types not in ("ssq", "dlt", "both"):
        raise fail("game_type 需为 ssq / dlt / both")
    targets = ["ssq", "dlt"] if game_types == "both" else [game_types]
    for g in targets:
        if service.STATUS[g]["running"]:
            raise fail(f"{g} 正在抓取中，请稍后再试")
    threading.Thread(target=_run_update, args=(game_types,), daemon=True).start()
    return ok({"started": True, "game_type": game_types}, "已开始抓取")


@router.get("/{game}/draws")
def draws(game: str, start: Optional[str] = None, end: Optional[str] = None, last_n: Optional[int] = Query(default=None, alias="lastN")):
    valid_game(game)
    return ok(datalayer.get_draws(game, start, end, last_n))


@router.get("/{game}/latest")
def latest(game: str):
    valid_game(game)
    rows = datalayer.get_draws(game, last_n=1)
    return ok(rows[0] if rows else None)


@router.get("/{game}/count")
def count(game: str):
    valid_game(game)
    return ok(datalayer.get_draw_count(game))