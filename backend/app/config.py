"""全局配置。"""
import os
import sys
from pathlib import Path


def _is_frozen() -> bool:
    """是否处于 PyInstaller 打包后的运行环境。"""
    return bool(getattr(sys, "frozen", False))


def _project_root() -> Path:
    """只读资源根目录：打包后为解压目录 _MEIPASS，开发模式为项目根目录。"""
    if _is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent.parent   # 项目根目录


def _data_dir() -> Path:
    """用户数据目录：打包后为 exe 同目录 data/，开发模式为 backend/data/。"""
    env = os.environ.get("LOTTERY_DATA_DIR")
    if env:
        return Path(env)
    if _is_frozen():
        return Path(sys.executable).resolve().parent / "data"
    return Path(__file__).resolve().parent.parent / "data"  # backend/data


BASE_DIR = Path(__file__).resolve().parent.parent          # backend/（保留兼容）
PROJECT_ROOT = _project_root()
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"          # 打包后位于 _MEIPASS/frontend/dist
DATA_DIR = _data_dir()
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "lottery.db"
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

BACKEND_HOST = "0.0.0.0"
BACKEND_PORT = int(os.environ.get("LOTTERY_BACKEND_PORT", "26001"))
FRONTEND_PORT = 26002
CORS_ORIGINS = [
    f"http://localhost:{FRONTEND_PORT}",
    f"http://127.0.0.1:{FRONTEND_PORT}",
]

# 抓取参数
HTTP_TIMEOUT = 25.0
FETCH_RETRIES = 3
RATE_LIMIT_SLEEP = 0.6
MAX_FETCH_PAGES = 400          # 双色球 3000+ 期 / 30 ≈ 100 页；大乐透 /100 ≈ 25 页

# 复式上限
MAX_COMBOS_PER_TICKET = 2000   # 单张复式展开注数上限
MAX_TEST_TICKETS = 5           # 号码测试最多注数

# 浮动奖“假设金额”（仅用于回测 ROI / 小游戏余额结算，界面显著标注为假设值）
ASSUME_PRIZE = {
    "ssq": {"first": 5_000_000, "second": 150_000},
    "dlt": {"first": 10_000_000, "second": 200_000},
}

# 调度：每日开奖后增量刷新（双色球 21:15、大乐透 21:25）
SCHEDULE_HOUR = 21
SCHEDULE_MINUTE = 45