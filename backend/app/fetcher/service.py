"""抓取编排：全量 / 增量、幂等 upsert、状态上报。"""
import threading
from datetime import datetime, date
from typing import Any, Dict, List

from ..config import MAX_FETCH_PAGES
from ..db import SessionLocal
from ..models import SsqDraw, DltDraw
from .providers import PROVIDERS

_lock = threading.Lock()

# 进程内状态上报（供 /data/status 展示“抓取中”）
STATUS: Dict[str, Dict[str, Any]] = {
    "ssq": {"running": False, "message": ""},
    "dlt": {"running": False, "message": ""},
}

_MODELS = {"ssq": SsqDraw, "dlt": DltDraw}


def _known_issues(game_type: str) -> set:
    model = _MODELS[game_type]
    with SessionLocal() as s:
        rows = s.query(model.issue).all()
    return {r[0] for r in rows}


def _latest_issue(game_type: str):
    model = _MODELS[game_type]
    with SessionLocal() as s:
        row = s.query(model.issue).order_by(model.draw_date.desc(), model.id.desc()).first()
    return row[0] if row else None


def _upsert(game_type: str, items: List[Dict[str, Any]]) -> int:
    """仅插入不存在的 issue，返回新增条数。"""
    model = _MODELS[game_type]
    known = _known_issues(game_type)
    added = 0
    with SessionLocal() as s:
        for it in items:
            if it["issue"] in known:
                continue
            row = model(
                issue=it["issue"],
                draw_date=date.fromisoformat(it["date"]),
                **({"red": _json_dumps(it["front"]), "blue": it["back"][0]}
                   if game_type == "ssq"
                   else {"front": _json_dumps(it["front"]), "back": _json_dumps(it["back"])}),
                sales=it.get("sales"),
                pool=it.get("pool"),
            )
            s.add(row)
            known.add(it["issue"])
            added += 1
        s.commit()
    return added


def _json_dumps(lst: List[int]) -> str:
    import json
    return json.dumps([int(x) for x in lst])


def fetch_and_store(game_type: str) -> Dict[str, Any]:
    """抓取并入库一个玩法。返回统计信息；抛异常则由上层转达 UI。"""
    if game_type not in PROVIDERS:
        raise ValueError(f"未知玩法 {game_type}")
    with _lock:
        STATUS[game_type]["running"] = True
        STATUS[game_type]["message"] = "抓取中…"
        try:
            provider = PROVIDERS[game_type]()
            try:
                result = _do_fetch(provider, game_type)
                STATUS[game_type]["message"] = result.get("message", "")
                return result
            finally:
                provider.close()
        except Exception as e:  # noqa: BLE001
            STATUS[game_type]["message"] = f"抓取失败：{e}"
            raise
        finally:
            STATUS[game_type]["running"] = False


def _do_fetch(provider, game_type: str) -> Dict[str, Any]:
    latest = _latest_issue(game_type)
    collected: List[Dict[str, Any]] = []
    seen = set()

    page = 1
    while page <= MAX_FETCH_PAGES:
        items = provider.fetch_page(page)
        if not items:
            break
        stop = False
        for it in items:
            if it["issue"] in seen:
                continue
            if latest is not None and it["issue"] == latest:
                stop = True
                break
            seen.add(it["issue"])
            collected.append(it)
        if stop:
            break
        page += 1

    if collected:
        collected.sort(key=lambda x: (x["date"], x["issue"]))
        added = _upsert(game_type, collected)
    else:
        added = 0

    latest_now = _latest_issue(game_type)
    return {
        "game_type": game_type,
        "added": added,
        "latest_issue": latest_now,
        "message": f"新增 {added} 期，最新 {latest_now}",
    }


def update_all() -> Dict[str, Any]:
    out = {}
    for g in ("ssq", "dlt"):
        try:
            out[g] = fetch_and_store(g)
        except Exception as e:  # noqa: BLE001
            STATUS[g]["message"] = f"抓取失败：{e}"
            out[g] = {"game_type": g, "error": str(e)}
    return out


def data_status() -> Dict[str, Any]:
    status = {}
    for g, model in _MODELS.items():
        with SessionLocal() as s:
            cnt = s.query(model).count()
            latest_date = s.query(model.draw_date).order_by(model.draw_date.desc()).first()
        status[g] = {
            "game_type": g,
            "count": cnt,
            "latest_issue": _latest_issue(g),
            "latest_date": latest_date[0].isoformat() if latest_date and latest_date[0] else None,
            "running": STATUS[g]["running"],
            "message": STATUS[g]["message"],
        }
    status["updated_at"] = datetime.now().isoformat(timespec="seconds")
    return status