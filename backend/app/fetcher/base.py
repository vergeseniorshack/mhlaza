"""抓取 Provider 基类：HTTP 请求 + 重试 + 规范化接口。"""
import abc
import time
from typing import Any, Dict, List

import httpx

from ..config import HTTP_TIMEOUT, FETCH_RETRIES, RATE_LIMIT_SLEEP


class FetchError(RuntimeError):
    pass


class BaseProvider(abc.ABC):
    game_type: str = ""

    def __init__(self) -> None:
        self._client = httpx.Client(
            timeout=HTTP_TIMEOUT,
            follow_redirects=True,
            headers=self._headers(),
        )

    def _headers(self) -> Dict[str, str]:
        return {
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/124.0 Safari/537.36"),
            "Accept": "application/json, text/plain, */*",
            "Referer": self._referer(),
        }

    @abc.abstractmethod
    def _referer(self) -> str:
        ...

    @abc.abstractmethod
    def fetch_page(self, page_no: int) -> List[Dict[str, Any]]:
        """抓取一页并返回规范化 items：
        {issue, date(YYYY-MM-DD), front:[int...], back:[int...], sales, pool}
        """
        ...

    def get_json(self, url: str, params: Dict[str, Any]) -> Any:
        last_err: Exception | None = None
        for attempt in range(FETCH_RETRIES):
            try:
                resp = self._client.get(url, params=params)
                resp.raise_for_status()
                return resp.json()
            except Exception as e:  # noqa: BLE001
                last_err = e
                time.sleep(RATE_LIMIT_SLEEP * (attempt + 1))
        raise FetchError(f"{self.game_type} 抓取失败: {url} -> {last_err}")

    def close(self) -> None:
        try:
            self._client.close()
        except Exception:  # noqa: BLE001
            pass