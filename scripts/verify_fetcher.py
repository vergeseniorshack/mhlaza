# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
# -*- coding: utf-8 -*-
"""离线验证数据源响应解析（monkeypatch get_json 注入真实响应结构样例，无需联网）。
用法：python scripts\verify_fetcher.py
"""
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.fetcher.providers import SsqProvider, DltProvider

PASS = 0
FAIL = 0


def check(name, fn):
    global PASS, FAIL
    try:
        fn()
        PASS += 1
        print(f"  ok  {name}")
    except Exception as e:  # noqa: BLE001
        FAIL += 1
        print(f"FAIL  {name}\n      {e}")
        traceback.print_exc()


def test_ssq_parse():
    p = SsqProvider()
    p.get_json = lambda url, params: {
        "state": 0,
        "result": [
            {"code": "2024001", "date": "2024-01-02(二)", "red": "01,06,08,12,17,24",
             "blue": "16", "sales": "1.7亿", "poolmoney": "2.5亿"},
            {"code": "2024002", "date": "2024-01-04(四)", "red": "02,05,07,11,18,30",
             "blue": "03", "sales": "1.8亿", "poolmoney": "2.6亿"},
        ],
    }
    items = p.fetch_page(1)
    assert len(items) == 2
    assert items[0]["issue"] == "2024001"
    assert items[0]["date"] == "2024-01-02"
    assert items[0]["front"] == [1, 6, 8, 12, 17, 24]
    assert items[0]["back"] == [16]
    assert items[0]["pool"] == "2.5亿"
    # 全角逗号兼容
    p2 = SsqProvider()
    p2.get_json = lambda url, params: {"state": 0, "result": [
        {"code": "2024003", "date": "2024-01-07", "red": "01，02，03，04，05，06", "blue": "07"}]}
    it2 = p2.fetch_page(1)
    assert it2[0]["front"] == [1, 2, 3, 4, 5, 6]
    p.close(); p2.close()


def test_ssq_empty():
    p = SsqProvider()
    p.get_json = lambda url, params: {"state": 0, "result": []}
    assert p.fetch_page(1) == []
    p.close()


def test_ssq_bad_rows_skipped():
    p = SsqProvider()
    p.get_json = lambda url, params: {"state": 0, "result": [
        {"code": "", "date": "2024-01-01", "red": "01,02,03,04,05,06", "blue": "01"},       # 无期号
        {"code": "2024004", "date": "2024-01-02", "red": "01,02,03", "blue": "01"},          # 红球数不足
        {"code": "2024005", "date": "2024-01-03", "red": "01,xx,03,04,05,06", "blue": "02"}, # 红球非数字
        {"code": "2024006", "date": "2024-01-04", "red": "01,02,03,04,05,06", "blue": ""},   # 蓝球缺失
        {"code": "2024007", "date": "2024-01-05", "red": "01,02,03,04,05,06", "blue": "02"},
    ]}
    items = p.fetch_page(1)
    assert [x["issue"] for x in items] == ["2024007"], f"got {[x['issue'] for x in items]}"
    p.close()


def test_dlt_parse():
    p = DltProvider()
    p.get_json = lambda url, params: {
        "success": True,
        "value": {"list": [
            {"lotteryDrawNum": "24001", "lotteryDrawResult": "01 05 08 22 29 03 09",
             "lotteryDrawTime": "2024-01-01 21:25:00", "totalSaleAmount": "2.8亿",
             "poolBalanceAfterdraw": "5.2亿"},
        ]},
    }
    items = p.fetch_page(1)
    assert len(items) == 1
    assert items[0]["issue"] == "24001"
    assert items[0]["date"] == "2024-01-01"
    assert items[0]["front"] == [1, 5, 8, 22, 29]
    assert items[0]["back"] == [3, 9]
    assert items[0]["pool"] == "5.2亿"
    p.close()


def test_dlt_empty_and_bad():
    p = DltProvider()
    p.get_json = lambda url, params: {"success": True, "value": {"list": [
        {"lotteryDrawNum": "24002", "lotteryDrawResult": "01 02 03", "lotteryDrawTime": "2024-01-03"},  # 号码不足
        {"lotteryDrawNum": "", "lotteryDrawResult": "01 02 03 04 05 06 07", "lotteryDrawTime": "2024-01-03"},
        {"lotteryDrawNum": "24003", "lotteryDrawResult": "01 02 03 04 xx 06 07", "lotteryDrawTime": "2024-01-05"},  # 非数字
    ]}}
    assert p.fetch_page(1) == []
    p.close()


check("双色球响应解析", test_ssq_parse)
check("双色球空结果", test_ssq_empty)
check("双色球坏数据跳过", test_ssq_bad_rows_skipped)
check("大乐透响应解析", test_dlt_parse)
check("大乐透空/坏数据", test_dlt_empty_and_bad)

print(f"\n结果：{PASS} 通过, {FAIL} 失败")
sys.exit(1 if FAIL else 0)