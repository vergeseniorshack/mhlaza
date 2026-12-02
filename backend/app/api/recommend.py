# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""号码推荐接口。"""
import json
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from .. import datalayer
from ..db import SessionLocal
from ..models import Recommendation
from ..engines.recommend import generate_recommendation
from .utils import ok, fail, valid_game

router = APIRouter(prefix="/api/recommend", tags=["recommend"])


class GenBody(BaseModel):
    game_type: str
    count: int = 5


@router.post("/generate")
def generate(body: GenBody):
    valid_game(body.game_type)
    draws = datalayer.get_draws(body.game_type)
    if not draws:
        raise fail("暂无历史数据，请先更新数据")
    result = generate_recommendation(body.game_type, draws, max(1, min(body.count, 10)))
    with SessionLocal() as s:
        rec = Recommendation(
            game_type=body.game_type,
            numbers=json.dumps(result["notes"]),
            algorithm=result["algorithm"],
            note=result["note"],
        )
        s.add(rec)
        rec_id = None
        s.commit()
        rec_id = rec.id
    result["id"] = rec_id
    result["generated_at"] = datetime.now().isoformat(timespec="seconds")
    return ok(result)


@router.get("/history")
def history(game_type: str = None, limit: int = 20):
    with SessionLocal() as s:
        q = s.query(Recommendation)
        if game_type:
            q = q.filter(Recommendation.game_type == game_type)
        rows = q.order_by(Recommendation.id.desc()).limit(limit).all()
        data = [{
            "id": r.id, "game_type": r.game_type,
            "generated_at": r.generated_at.isoformat() if r.generated_at else None,
            "numbers": json.loads(r.numbers), "algorithm": r.algorithm, "note": r.note,
        } for r in rows]
    return ok(data)