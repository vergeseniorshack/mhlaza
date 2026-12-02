# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""双色球数据源：中彩网官方开奖接口。"""
from typing import Any, Dict, List

from .base import BaseProvider

SSQ_URL = "https://www.cwl.gov.cn/cwl_admin/front/cwlkj/search/kjxx/findDrawNotice"


class SsqProvider(BaseProvider):
    game_type = "ssq"

    def _referer(self) -> str:
        return "https://www.cwl.gov.cn/ygkj/wqkjgg/ssq/"

    def fetch_page(self, page_no: int) -> List[Dict[str, Any]]:
        data = self.get_json(SSQ_URL, {
            "name": "ssq",
            "pageNo": page_no,
            "pageSize": 30,
            "systemType": "PC",
        })
        items: List[Dict[str, Any]] = []
        for row in data.get("result", []) or []:
            try:
                red_text = str(row.get("red") or "")
                if not red_text:
                    continue
                red = [int(x) for x in red_text.replace("，", ",").split(",") if x.strip() != ""]
                if len(red) != 6:
                    continue
                issue = str(row.get("code") or "").strip()
                blue = row.get("blue")
                if not issue or blue is None or str(blue).strip() == "":
                    continue
                date_text = str(row.get("date") or "").strip()
                date = date_text.split("(")[0].split(" ")[0][:10]
                if not date:
                    continue
                items.append({
                    "issue": issue,
                    "date": date,
                    "front": red,
                    "back": [int(blue)],
                    "sales": row.get("sales"),
                    "pool": row.get("poolmoney"),
                })
            except (ValueError, TypeError):
                # 单条脏数据不阻断整体：跳过该条即可
                continue
        return items


class DltProvider(BaseProvider):
    game_type = "dlt"

    def _referer(self) -> str:
        return "https://static.sporttery.cn/"

    def fetch_page(self, page_no: int) -> List[Dict[str, Any]]:
        data = self.get_json(
            "https://webapi.sporttery.cn/gateway/lottery/getHistoryPageListV1.qry",
            {"gameNo": 85, "provinceId": 0, "pageSize": 100, "isVerify": 1, "pageNo": page_no},
        )
        items: List[Dict[str, Any]] = []
        value = data.get("value") or {}
        for row in value.get("list", []) or []:
            try:
                issue = str(row.get("lotteryDrawNum") or "").strip()
                result = str(row.get("lotteryDrawResult") or "").strip()
                parts = [x for x in result.split() if x.strip() != ""]
                if not issue or len(parts) != 7:
                    continue
                nums = [int(x) for x in parts]
                date = str(row.get("lotteryDrawTime") or "").strip()[:10]
                if not date:
                    continue
                items.append({
                    "issue": issue,
                    "date": date,
                    "front": nums[:5],
                    "back": nums[5:],
                    "sales": row.get("totalSaleAmount"),
                    "pool": row.get("poolBalanceAfterdraw"),
                })
            except (ValueError, TypeError):
                continue
        return items


PROVIDERS = {
    "ssq": SsqProvider,
    "dlt": DltProvider,
}