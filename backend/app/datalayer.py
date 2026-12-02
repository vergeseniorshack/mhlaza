"""统一的数据读取层：把 ORM 行转成引擎所需的结构。"""
import json
from typing import List, Optional

from .db import SessionLocal
from .models import SsqDraw, DltDraw


def _parse_front_back(game_type: str, row) -> "tuple[list[int], list[int]]":
    if game_type == "ssq":
        return json.loads(row.red), [int(row.blue)]
    return json.loads(row.front), json.loads(row.back)


def get_draws(game_type: str, start: Optional[str] = None, end: Optional[str] = None,
              last_n: Optional[int] = None, asc: bool = True) -> List[dict]:
    """返回 [{issue, date(iso), front:[], back:[]}]。last_n 取“最近 last_n 期”，默认升序。"""
    model = SsqDraw if game_type == "ssq" else DltDraw
    with SessionLocal() as s:
        q = s.query(model)
        if start:
            q = q.filter(model.draw_date >= start)
        if end:
            q = q.filter(model.draw_date <= end)
        if last_n:
            rows = q.order_by(model.draw_date.desc(), model.id.desc()).limit(last_n).all()
            rows = list(reversed(rows))
        else:
            order = (model.draw_date.asc(), model.id.asc()) if asc else (model.draw_date.desc(), model.id.desc())
            rows = q.order_by(*order).all()
        out = []
        for r in rows:
            front, back = _parse_front_back(game_type, r)
            out.append({"issue": r.issue, "date": r.draw_date.isoformat(), "front": front, "back": back})
    return out


def get_draw_count(game_type: str) -> int:
    model = SsqDraw if game_type == "ssq" else DltDraw
    with SessionLocal() as s:
        return s.query(model).count()