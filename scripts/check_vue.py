# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
# -*- coding: utf-8 -*-
"""静态检查 .vue/.js 文件：SFC 标签闭合 + 常见 '引用了却没导入' 错误。
用法：python scripts\check_vue.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FRONT = ROOT / "frontend" / "src"

# 名称 -> (来源模块关键词, 是否只需“出现即为已提供”)
VUE_APIS = {"ref", "computed", "watch", "onMounted", "onBeforeUnmount", "reactive", "nextTick"}
COMPONENTS = {"BallNumber": "BallNumber", "NumberGrid": "NumberGrid", "EChart": "EChart"}

errors = []


def check_file(path: Path):
    text = path.read_text(encoding="utf-8")
    # 1. SFC 标签闭合
    for tag in ("template", "script", "style"):
        opens = len(re.findall(rf"<{tag}[ >]", text)) + len(re.findall(rf"<{tag}$", text, re.M))
        closes = len(re.findall(rf"</{tag}>", text))
        if opens != closes and path.suffix == ".vue":
            errors.append(f"{path.name}: <{tag}> 开 {opens} / 闭 {closes} 不匹配")
    if path.suffix != ".vue":
        return
    script = ""
    m = re.search(r"<script setup>(.*?)</script>", text, re.S)
    if m:
        script = m.group(1)

    def used(name):
        return re.search(rf"\b{name}\b", script) is not None or re.search(rf"\b{name}\b", text.split("</script>")[0] if "</script>" in text else "") is not None

    # 2. vue api 导入
    import_line = re.search(r"import\s*\{([^}]*)\}\s*from\s*['\"]vue['\"]", script)
    imported_vue = set()
    if import_line:
        imported_vue = {x.strip() for x in import_line.group(1).split(",") if x.strip()}
    for api in VUE_APIS:
        if re.search(rf"\b{api}\s*\(", script) and api not in imported_vue:
            errors.append(f"{path.name}: 使用了 {api}() 但未从 'vue' 导入")

    # 3. 组件导入
    for comp, _ in COMPONENTS.items():
        if f"<{comp}" in text and f"{comp} from" not in script and f"import {comp}" not in script:
            errors.append(f"{path.name}: 模板用了 <{comp}> 但未导入 {comp}")

    # 4. 工具函数
    for util, mod in [("toastError", "api/client"), ("api", "api/client"), ("GAMES", "gameMeta"),
                      ("comboCount", "gameMeta"), ("pad", "gameMeta"), ("range", "gameMeta"), ("fmtMoney", "gameMeta")]:
        need = re.search(rf"\b{util}\b", script)
        if need and f"from '../{mod}'" not in script and f"from './{mod}'" not in script and f"from \"../{mod}\"" not in script:
            errors.append(f"{path.name}: 使用了 {util} 但未从 {mod} 导入")


for f in sorted(FRONT.rglob("*")):
    if f.suffix in (".vue", ".js"):
        check_file(f)

if errors:
    print("发现问题：")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print("静态检查通过：所有 .vue/.js 标签闭合、导入无缺失")