# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""统一响应与校验辅助。"""
from typing import Any

from fastapi import HTTPException


def ok(data: Any = None, message: str = "ok") -> dict:
    return {"code": 0, "data": data, "message": message}


def fail(message: str, status_code: int = 400) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": 1, "message": message})


def valid_game(game_type: str) -> str:
    if game_type not in ("ssq", "dlt"):
        raise fail(f"未知玩法 {game_type}")
    return game_type