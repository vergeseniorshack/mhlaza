# 一键启动：安装依赖并同时启动后端(:26001) 与 前端(:26002)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

# 1. 后端依赖
$py = Join-Path $root "venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Host "创建虚拟环境..." -ForegroundColor Cyan
    python -m venv venv
}
& $py -m pip install -q -r backend\requirements.txt
if ($LASTEXITCODE -ne 0) { throw "后端依赖安装失败" }
Write-Host "后端依赖就绪" -ForegroundColor Green

# 2. 前端依赖
if (-not (Test-Path "frontend\node_modules")) {
    Write-Host "安装前端依赖..." -ForegroundColor Cyan
    pnpm install --dir frontend
    if ($LASTEXITCODE -ne 0) { throw "前端依赖安装失败" }
    Write-Host "前端依赖就绪" -ForegroundColor Green
}

# 3. 启动后端
Write-Host "启动后端 http://127.0.0.1:26001 ..." -ForegroundColor Cyan
$backend = Start-Process -PassThru -FilePath $py -ArgumentList "backend\run.py"

# 4. 启动前端
Write-Host "启动前端 http://127.0.0.1:26002 ..." -ForegroundColor Cyan
$frontend = Start-Process -PassThru -FilePath "pnpm" -ArgumentList "--dir","frontend","dev"

Write-Host ""
Write-Host "已启动：" -ForegroundColor Green
Write-Host "  后端   http://127.0.0.1:26001  (PID $($backend.Id))"
Write-Host "  前端   http://127.0.0.1:26002  (PID $($frontend.Id))"
Write-Host "关闭时请结束上述两个进程，或 Ctrl+C 各自的窗口。"