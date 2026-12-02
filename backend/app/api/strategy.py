# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""策略 CRUD 与回测接口。"""
import json
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from .. import datalayer
from ..db import SessionLocal
from ..models import Strategy
from ..lottery.rules import get_game
from ..lottery.prize import front_back
from ..lottery.combin import combo_count
from ..config import MAX_COMBOS_PER_TICKET, MAX_TEST_TICKETS
from ..engines.strategy import STRATEGY_KINDS
from ..engines.backtest import run_strategy_backtest, run_numbers_backtest
from .utils import ok, fail, valid_game

router = APIRouter(prefix="/api", tags=["strategy", "backtest"])


# ---------------- 策略 CRUD ----------------

class StrategyBody(BaseModel):
    name: str
    game_type: str
    kind: str
    params: dict = {}


@router.get("/strategy/kinds")
def kinds():
    return ok(STRATEGY_KINDS)


@router.get("/strategy")
def list_strategies():
    with SessionLocal() as s:
        rows = s.query(Strategy).order_by(Strategy.id.desc()).all()
        data = [_serialize(r) for r in rows]
    return ok(data)


@router.post("/strategy")
def create_strategy(body: StrategyBody):
    valid_game(body.game_type)
    if body.kind not in STRATEGY_KINDS:
        raise fail(f"未知策略类型 {body.kind}")
    with SessionLocal() as s:
        st = Strategy(name=body.name, game_type=body.game_type, kind=body.kind,
                      params=json.dumps(body.params, ensure_ascii=False))
        s.add(st)
        s.commit()
        s.refresh(st)
        return ok(_serialize(st))


@router.put("/strategy/{sid}")
def update_strategy(sid: int, body: StrategyBody):
    valid_game(body.game_type)
    if body.kind not in STRATEGY_KINDS:
        raise fail(f"未知策略类型 {body.kind}")
    with SessionLocal() as s:
        st = s.get(Strategy, sid)
        if not st:
            raise fail("策略不存在", 404)
        st.name, st.game_type, st.kind = body.name, body.game_type, body.kind
        st.params = json.dumps(body.params, ensure_ascii=False)
        st.updated_at = datetime.utcnow()
        s.commit()
        s.refresh(st)
        return ok(_serialize(st))


@router.delete("/strategy/{sid}")
def delete_strategy(sid: int):
    with SessionLocal() as s:
        st = s.get(Strategy, sid)
        if not st:
            raise fail("策略不存在", 404)
        s.delete(st)
        s.commit()
    return ok(None, "已删除")


def _serialize(r: Strategy) -> dict:
    return {
        "id": r.id, "name": r.name, "game_type": r.game_type, "kind": r.kind,
        "params": json.loads(r.params) if r.params else {},
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "updated_at": r.updated_at.isoformat() if r.updated_at else None,
    }


# ---------------- 回测 ----------------

class StrategyBacktestBody(BaseModel):
    game_type: str
    kind: str
    params: dict = {}
    strategy_id: Optional[int] = None
    start: Optional[str] = None
    end: Optional[str] = None
    seed: int = 20240101
    assume_float: bool = True


@router.post("/backtest/strategy")
def backtest_strategy(body: StrategyBacktestBody):
    valid_game(body.game_type)
    if body.strategy_id:
        with SessionLocal() as s:
            st = s.get(Strategy, body.strategy_id)
        if not st:
            raise fail("策略不存在", 404)
        kind, params = st.kind, json.loads(st.params or "{}")
    else:
        kind, params = body.kind, body.params
    if kind not in STRATEGY_KINDS:
        raise fail(f"未知策略类型 {kind}")
    draws = datalayer.get_draws(body.game_type, body.start, body.end)
    if len(draws) < 2:
        raise fail("回测区间内数据不足")
    result = run_strategy_backtest(body.game_type, draws,
                                   {"kind": kind, "params": params}, body.seed, body.assume_float)
    return ok(result)


class Ticket(BaseModel):
    front: List[int]
    back: List[int]


class NumbersBacktestBody(BaseModel):
    game_type: str
    tickets: List[Ticket]
    start: Optional[str] = None
    end: Optional[str] = None
    assume_float: bool = True


@router.post("/backtest/numbers")
def backtest_numbers(body: NumbersBacktestBody):
    valid_game(body.game_type)
    game = get_game(body.game_type)
    if not body.tickets:
        raise fail("请至少输入 1 注号码")
    if len(body.tickets) > MAX_TEST_TICKETS:
        raise fail(f"最多支持 {MAX_TEST_TICKETS} 注")
    tickets = []
    for t in body.tickets:
        f, b = front_back(body.game_type, t.front, t.back)
        combos = combo_count(f, b, game)
        if combos > MAX_COMBOS_PER_TICKET:
            raise fail(f"单注复式最多 {MAX_COMBOS_PER_TICKET} 注（当前 {combos} 注，请减少选号）")
        tickets.append({"front": f, "back": b})
    draws = datalayer.get_draws(body.game_type, body.start, body.end)
    if not draws:
        raise fail("回测区间内数据不足")
    result = run_numbers_backtest(body.game_type, draws, tickets, body.assume_float)
    return ok(result)