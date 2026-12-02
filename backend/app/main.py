# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""FastAPI 应用入口：CORS、路由、统一异常、启动建表与调度。"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import HTTPException

from .config import CORS_ORIGINS, FRONTEND_DIST
from .db import init_db
from .api import data, analysis, recommend, strategy, prize, game
from .schedulers import start_scheduler, stop_scheduler

app = FastAPI(title="双色球/大乐透数据分析", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (data.router, analysis.router, recommend.router, strategy.router, prize.router, game.router):
    app.include_router(r)


@app.exception_handler(HTTPException)
async def http_exc_handler(request: Request, exc: HTTPException):
    detail = exc.detail
    if isinstance(detail, dict):
        return JSONResponse(status_code=exc.status_code, content=detail)
    return JSONResponse(status_code=exc.status_code, content={"code": 1, "message": str(detail)})


@app.exception_handler(Exception)
async def generic_exc_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=400, content={"code": 1, "message": f"{type(exc).__name__}: {exc}"})


@app.on_event("startup")
def on_startup():
    init_db()
    start_scheduler()


@app.on_event("shutdown")
def on_shutdown():
    stop_scheduler()


@app.get("/api/health")
def health():
    return {"code": 0, "data": {"status": "ok"}}


# ---- 前端静态托管（仅当 dist 存在时启用；开发模式走 Vite，不受影响）----
if FRONTEND_DIST.is_dir():
    from fastapi.responses import FileResponse
    from fastapi.staticfiles import StaticFiles

    _assets = FRONTEND_DIST / "assets"
    if _assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(_assets)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def _spa_fallback(full_path: str):
        """SPA 回退：非 API 路径一律返回 index.html（history 路由刷新不 404）。"""
        if full_path.startswith("api/"):
            # 未匹配到任何 API 路由的 /api/* 请求：返回 404 JSON，而非吞成 index.html
            return JSONResponse(status_code=404, content={"code": 1, "message": "Not Found"})
        requested = FRONTEND_DIST / full_path
        if full_path and requested.is_file():
            return FileResponse(requested)
        return FileResponse(FRONTEND_DIST / "index.html")