# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""模拟投注小游戏接口。"""
import json
import random
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from ..db import SessionLocal
from ..models import Game, GameBet
from ..lottery.rules import get_game
from ..lottery.prize import front_back, settle_one, settle_winnings
from ..lottery.combin import combo_count
from ..engines.game import build_sequence
from .utils import ok, fail

router = APIRouter(prefix="/api/game", tags=["game"])

MODES = ("ssq", "dlt", "both")


class CreateBody(BaseModel):
    name: str
    game_mode: str
    initial_balance: float = 1000.0


class BetBody(BaseModel):
    front: List[int]
    back: List[int]


def _seq_len(mode: str) -> int:
    return len(build_sequence(mode))


@router.get("/list")
def list_games():
    with SessionLocal() as s:
        rows = s.query(Game).order_by(Game.id.desc()).all()
        data = [_game_brief(r) for r in rows]
    return ok(data)


@router.post("/create")
def create(body: CreateBody):
    if body.game_mode not in MODES:
        raise fail("game_mode 需为 ssq / dlt / both")
    seq = build_sequence(body.game_mode)
    if len(seq) < 3:
        raise fail("历史数据不足，请先更新数据后再开始游戏")
    rng = random.Random()
    start = rng.randint(0, len(seq) - 2)
    seed = rng.randint(0, 2 ** 31 - 1)
    initial = max(2.0, float(body.initial_balance))
    with SessionLocal() as s:
        g = Game(name=body.name, game_mode=body.game_mode, initial_balance=initial,
                 balance=initial, next_index=start, status="active", seed=seed)
        s.add(g)
        s.commit()
        s.refresh(g)
        return ok(_game_brief(g))


@router.get("/{gid}/state")
def state(gid: int):
    g = _get_game(gid)
    seq = build_sequence(g.game_mode)
    next_draw = seq[g.next_index] if g.status == "active" and g.next_index < len(seq) else None
    with SessionLocal() as s:
        pend_row = s.query(GameBet).filter(GameBet.game_id == gid, GameBet.matched.is_(None)).order_by(GameBet.id.desc()).first()
        pending = {
            "id": pend_row.id, "ticket": json.loads(pend_row.ticket), "cost": pend_row.cost,
            "game_type": pend_row.game_type,
        } if pend_row else None
    info = _game_brief(g)
    info["total_draws"] = len(seq)
    info["next_draw"] = {k: next_draw[k] for k in ("game_type", "issue", "date")} if next_draw else None
    info["pending_bet"] = pending
    info["logs"] = _bet_logs(gid)
    return ok(info)


@router.post("/{gid}/bet")
def bet(gid: int, body: BetBody):
    g = _get_game(gid)
    if g.status != "active":
        raise fail("游戏已结束")
    seq = build_sequence(g.game_mode)
    if g.next_index >= len(seq):
        raise fail("已无后续开奖数据")
    with SessionLocal() as s:
        pend = s.query(GameBet).filter(GameBet.game_id == gid, GameBet.matched.is_(None)).first()
        if pend:
            raise fail("本期已投注，请先开奖")
    draw = seq[g.next_index]
    game = get_game(draw["game_type"])
    front, back = front_back(draw["game_type"], body.front, body.back)
    combos = combo_count(front, back, game)
    cost = combos * game["unit_price"]
    if cost > g.balance:
        raise fail(f"余额不足：需 {cost:.0f} 元，当前余额 {g.balance:.0f} 元")
    with SessionLocal() as s:
        s.query(Game).filter(Game.id == gid).update({"balance": g.balance - cost, "updated_at": datetime.utcnow()})
        bet_row = GameBet(game_id=gid, draw_id=draw["id"], game_type=draw["game_type"],
                          ticket=json.dumps({"front": front, "back": back}), cost=cost)
        s.add(bet_row)
        s.commit()
    return ok({"cost": cost, "combos": combos, "balance": g.balance - cost},
              f"已投注，成本 {cost:.0f} 元")


@router.post("/{gid}/reveal")
def reveal(gid: int):
    g = _get_game(gid)
    if g.status != "active":
        raise fail("游戏已结束")
    seq = build_sequence(g.game_mode)
    with SessionLocal() as s:
        pend = s.query(GameBet).filter(GameBet.game_id == gid, GameBet.matched.is_(None)).order_by(GameBet.id.desc()).first()
        if not pend:
            raise fail("请先投注")
        if g.next_index >= len(seq):
            raise fail("已无后续开奖数据")
        draw = seq[g.next_index]
        game_type = pend.game_type
        ticket = json.loads(pend.ticket)
        settle = settle_one(game_type, ticket["front"], ticket["back"], draw["front"], draw["back"])
        winnings = settle_winnings(game_type, settle, assume_float=True)
        tier = None
        if settle["tier_count"]:
            tier = max(int(k) for k in settle["tier_count"].keys())
        new_balance = g.balance + winnings
        next_index = g.next_index + 1
        status = "active"
        if next_index >= len(seq) or new_balance < game_min_unit(g.game_mode):
            status = "finished"
        matched = {"front_hits": settle["front_hits"], "back_hits": settle["back_hits"],
                   "tier_count": settle["tier_count"]}
        s.query(GameBet).filter(GameBet.id == pend.id).update({
            "matched": json.dumps(matched), "tier": tier, "winnings": winnings,
            "reveal_date": draw["date"], "reveal_issue": draw["issue"],
        })
        s.query(Game).filter(Game.id == gid).update({
            "balance": new_balance, "next_index": next_index, "status": status,
            "updated_at": datetime.utcnow(),
        })
        s.commit()

    tier_names = {p["tier"]: p["name"] for p in get_game(game_type)["prizes"]}
    return ok({
        "draw": {"game_type": draw["game_type"], "issue": draw["issue"], "date": draw["date"],
                 "front": draw["front"], "back": draw["back"]},
        "matched": matched,
        "tier": tier,
        "tier_name": tier_names.get(tier) if tier else None,
        "tier_names": tier_names,
        "winnings": winnings,
        "balance": new_balance,
        "status": status,
    })


@router.delete("/{gid}")
def delete_game(gid: int):
    with SessionLocal() as s:
        g = s.get(Game, gid)
        if not g:
            raise fail("存档不存在", 404)
        s.query(GameBet).filter(GameBet.game_id == gid).delete()
        s.delete(g)
        s.commit()
    return ok(None, "已删除")


def game_min_unit(mode: str) -> float:
    return 2.0


def _get_game(gid: int) -> Game:
    with SessionLocal() as s:
        g = s.get(Game, gid)
        if not g:
            raise fail("存档不存在", 404)
        return g


def _game_brief(g: Game) -> dict:
    return {
        "id": g.id, "name": g.name, "game_mode": g.game_mode,
        "initial_balance": g.initial_balance, "balance": round(g.balance, 2),
        "next_index": g.next_index, "status": g.status,
        "started_at": g.started_at.isoformat() if g.started_at else None,
        "updated_at": g.updated_at.isoformat() if g.updated_at else None,
    }


def _bet_logs(gid: int, limit: int = 200) -> list:
    with SessionLocal() as s:
        rows = s.query(GameBet).filter(GameBet.game_id == gid, GameBet.matched.isnot(None)).order_by(GameBet.id.asc()).limit(limit).all()
        out = []
        for r in rows:
            out.append({
                "id": r.id, "game_type": r.game_type, "cost": r.cost,
                "ticket": json.loads(r.ticket), "matched": json.loads(r.matched) if r.matched else None,
                "tier": r.tier, "winnings": r.winnings,
                "reveal_date": r.reveal_date, "reveal_issue": r.reveal_issue,
            })
    return out