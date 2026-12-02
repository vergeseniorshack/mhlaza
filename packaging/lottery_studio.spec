# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：开奖研究所 桌面版。

由 packaging/build.ps1 调用；环境变量：
    LOTTERY_ONEFILE=1   打包为单文件 exe（默认 onedir 文件夹）
    LOTTERY_CONSOLE=1   显示控制台窗口（排查问题用，默认隐藏）
"""
import os

from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_dynamic_libs,
)

ROOT = os.path.abspath(os.path.join(SPECPATH, os.pardir))  # 项目根目录
ONEFILE = os.environ.get("LOTTERY_ONEFILE", "0") == "1"
CONSOLE = os.environ.get("LOTTERY_CONSOLE", "0") == "1"

datas = [(os.path.join(ROOT, "frontend", "dist"), os.path.join("frontend", "dist"))]
binaries = []
hiddenimports = [
    # pywebview Windows 后端（guilib 内动态导入，需显式声明）
    "webview.guilib",
    "webview.util",
    "webview.platforms.winforms",
    "webview.platforms.edgechromium",
    # pythonnet 的 clr 模块（触发其自带 hook 收集 Python.Runtime.dll 及运行时程序集）
    "clr",
]

# webview：仅收集资源文件 + 动态库（lib/*.dll、runtimes/*/native/*.dll、js/*.js）。
# 不走 collect_submodules，避免在分析阶段 import 其它平台后端触发 .NET 加载。
datas += collect_data_files("webview")
binaries += collect_dynamic_libs("webview")

# pythonnet / clr_loader / cffi：完整收集。
# clr_loader 的 ClrLoader.dll 依赖 collect_data_files 保留 ffi/dlls/{arch}/ 相对路径。
for pkg in ("pythonnet", "clr_loader", "cffi"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

hiddenimports += [
    # uvicorn 运行时动态导入的协议 / 事件循环 / 生命周期
    "uvicorn.logging",
    "uvicorn.loops.auto",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan.auto",
    # APScheduler 组件（直接实例化，避免依赖 entry_points 发现）
    "apscheduler.triggers.cron",
    "apscheduler.executors.pool",
    "apscheduler.jobstores.memory",
    "tzlocal",
]

a = Analysis(
    [os.path.join(ROOT, "backend", "desktop.py")],
    pathex=[os.path.join(ROOT, "backend")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "tkinter", "PyQt5", "PySide2", "PySide6", "IPython", "notebook"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe_kwargs = dict(
    name="LotteryStudio",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # 不对 .NET 程序集做 UPX（会损坏 DLL）
    console=CONSOLE,
    disable_windowed_traceback=False,
    argv_emulation=False,
    icon=None,
)

if ONEFILE:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        **exe_kwargs,
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        **exe_kwargs,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="LotteryStudio",
    )