# 一键打包桌面版 exe
# 用法（项目根目录）：
#   .\packaging\build.ps1              # onedir 文件夹（含 exe + 依赖，推荐用于分发）
#   .\packaging\build.ps1 -OneFile     # 打包为单文件 exe
#   .\packaging\build.ps1 -Console     # 带控制台窗口（排查问题时使用）
param(
    [switch]$OneFile,
    [switch]$Console
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "未找到 venv，请先按 README 创建虚拟环境" }

# 1. 桌面依赖（在 requirements.txt 之上叠加 pywebview + pyinstaller）
Write-Host "[1/3] 安装后端与桌面依赖..." -ForegroundColor Cyan
& $py -m pip install -q -r (Join-Path $root "backend\requirements-desktop.txt")
if ($LASTEXITCODE -ne 0) { throw "依赖安装失败" }

# 2. 前端构建
Write-Host "[2/3] 构建前端 dist..." -ForegroundColor Cyan
& pnpm --dir (Join-Path $root "frontend") build | Out-Null
if ($LASTEXITCODE -ne 0) { throw "前端构建失败" }

# 3. PyInstaller 打包
Write-Host "[3/3] PyInstaller 打包..." -ForegroundColor Cyan
$env:LOTTERY_ONEFILE = if ($OneFile) { "1" } else { "0" }
$env:LOTTERY_CONSOLE = if ($Console) { "1" } else { "0" }
Push-Location (Join-Path $root "packaging")
try {
    & $py -m PyInstaller --noconfirm --clean lottery_studio.spec
    if ($LASTEXITCODE -ne 0) { throw "打包失败" }
} finally {
    Pop-Location
}

$out = Join-Path $root "packaging\dist\LotteryStudio"
if (Test-Path "$out.exe") { $out = "$out.exe" }
Write-Host ("打包完成：" + $out) -ForegroundColor Green