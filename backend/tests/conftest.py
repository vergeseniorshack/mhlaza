# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""pytest 配置。

两件事：

1. 确保 ``backend`` 目录可导入 ``app`` 包；
2. 把数据目录隔离到一个全新的临时目录，使测试**不依赖本机已抓取的历史数据**。

第 2 点必须在 ``app.config`` 被导入之前完成（``app.config`` 在导入时就会
读取 ``LOTTERY_DATA_DIR`` 并固定 ``DB_PATH``），所以只能在 ``conftest``
模块顶层设置环境变量——pytest 会先加载 ``conftest``，再导入测试模块。
"""
import os
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

# 隔离数据目录：每次测试会话使用一个空的临时库，
# 这样「无数据时分析接口应报错」这类断言才是确定性的。
os.environ["LOTTERY_DATA_DIR"] = tempfile.mkdtemp(prefix="lottery-test-")