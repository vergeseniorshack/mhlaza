"""桌面版启动入口：后台线程跑 uvicorn，pywebview 弹出独立窗口。

用法（开发模式直接跑，效果等同打包后）：
    .\\venv\\Scripts\\python.exe backend\\desktop.py

打包后由 PyInstaller 以本文件为入口，双击 exe 即启动。
"""
import sys
import threading
import traceback
import webbrowser

import uvicorn

from app.config import BACKEND_HOST, BACKEND_PORT, DATA_DIR
from app.main import app

WINDOW_TITLE = "开奖研究所 · 双色球 & 大乐透"
SERVER_URL = f"http://127.0.0.1:{BACKEND_PORT}/"

# 后端线程的崩溃信息（仅由后端线程写入，主线程读取）
_server_error: list = []


def _log(message: str, clear: bool = False) -> None:
    """写启动日志到数据目录 desktop.log，便于无控制台时排查。"""
    try:
        with open(DATA_DIR / "desktop.log", "w" if clear else "a", encoding="utf-8") as f:
            f.write(message + "\n")
    except Exception:
        pass


def _alert(message: str) -> None:
    """弹窗提示（无控制台时也能让用户看到错误原因）。"""
    try:
        import ctypes

        ctypes.windll.user32.MessageBoxW(0, message, WINDOW_TITLE, 0x10)
    except Exception:
        print(message)


def _port_in_use(port: int) -> bool:
    """检测端口是否已被占用（含其它程序 / 已运行的实例）。

    注意：必须试绑 uvicorn 实际监听的地址（0.0.0.0）。Windows 上
    绑 127.0.0.1 与已存在的 0.0.0.0 监听可能互不冲突，会误判为空闲。
    """
    import socket

    for host in (BACKEND_HOST, "127.0.0.1"):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind((host, port))
        except OSError:
            return True
        finally:
            s.close()
    return False


def _start_server() -> threading.Thread:
    """在守护线程中启动 uvicorn，主线程留给窗口消息循环。"""

    def run() -> None:
        try:
            uvicorn.run(
                app,
                host=BACKEND_HOST,
                port=BACKEND_PORT,
                log_level="warning",
                access_log=False,
            )
        except BaseException as e:  # 含 uvicorn 监听失败时抛出的 SystemExit
            _server_error.append(e)
            _log("后端线程异常：\n" + traceback.format_exc())

    t = threading.Thread(target=run, name="lottery-server", daemon=True)
    t.start()
    return t


def _wait_server(timeout: float = 60.0) -> bool:
    """轮询健康检查，等待后端就绪；后端线程若已崩溃则立即失败。"""
    import time

    from httpx import Client

    with Client(timeout=1.0) as c:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if _server_error:
                return False
            try:
                if c.get(f"{SERVER_URL}api/health").status_code == 200:
                    return True
            except Exception:
                pass
            time.sleep(0.25)
    return False


_mutex_handle = None


def _acquire_single_instance() -> bool:
    """Windows 命名互斥体：同一时间只允许一个桌面实例。"""
    global _mutex_handle
    if sys.platform != "win32":
        return True
    try:
        import ctypes

        _mutex_handle = ctypes.windll.kernel32.CreateMutexW(
            None, False, "Local\\LotteryStudioDesktop"
        )
        if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            return False
        return True
    except Exception:
        return True


def _open_window(url: str) -> None:
    """弹出独立窗口；缺少 pywebview 时兜底打开系统浏览器。"""
    try:
        import webview
    except ImportError:
        _alert("未安装 pywebview，正在改为打开系统浏览器。")
        webbrowser.open(url)
        return

    webview.create_window(
        WINDOW_TITLE, url, width=1280, height=800, min_size=(960, 640)
    )
    webview.start()  # 阻塞，直到窗口关闭


def main() -> int:
    # 无控制台窗口（console=False）时 PyInstaller 会把 stdout/stderr 置为 None，
    # 而 uvicorn 配置日志时会调用 sys.stdout.isatty()，需先补上有效流。
    import os

    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    _log(f"启动：数据目录={DATA_DIR}，服务地址={SERVER_URL}", clear=True)

    if not _acquire_single_instance():
        _alert("程序已在运行中。")
        return 0

    if _port_in_use(BACKEND_PORT):
        _alert(f"端口 {BACKEND_PORT} 已被占用，请关闭占用该端口的程序后重试。")
        return 1

    _start_server()
    if not _wait_server():
        if _server_error:
            err = _server_error[0]
            _log(f"启动失败：{err!r}")
            text = str(err)
            if "in use" in text.lower() or "10048" in text:
                _alert(f"端口 {BACKEND_PORT} 已被占用，请关闭占用该端口的程序后重试。")
            else:
                _alert(f"服务启动失败：{err}")
        else:
            _log("启动失败：等待后端就绪超时（60 秒）。")
            _alert("服务启动失败（等待超时），请查看 data\\desktop.log 后重试。")
        return 1

    _open_window(SERVER_URL)
    return 0


if __name__ == "__main__":
    sys.exit(main())