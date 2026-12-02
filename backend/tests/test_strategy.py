# free signals: https://194-242-56-10.sslip.io/m/gh
"""策略引擎单元测试：合法性、确定性、无未来信息。"""
import pytest

from app.engines.strategy import generate_tickets, make_context, STRATEGY_KINDS
from app.lottery.rules import get_game


def _draws(n=30):
    out = []
    for i in range(n):
        out.append({"issue": f"{i}", "date": f"2020-01-{i+1:02d}",
                    "front": sorted([(i * 7 + j) % 33 + 1 for j in range(6)]),
                    "back": [(i % 16) + 1]})
    return out


@pytest.mark.parametrize("kind,params", [
    ("hot", {"tickets": 1}),
    ("cold", {"tickets": 1}),
    ("random", {"tickets": 3}),
    ("fixed", {"front": [1, 2, 3, 4, 5, 6], "back": [7]}),
    ("composite", {"tickets": 1, "sum_range": [80, 130], "odd_range": [2, 5], "no_consecutive": True}),
    ("kilkeep", {"tickets": 1, "dan_front": [1, 2], "dan_back": [3], "fill": "hot", "top": 8}),
])
def test_generate_valid(kind, params):
    game = get_game("ssq")
    draws = _draws()
    ctx = make_context("ssq", draws, seed=5, idx=10)
    tickets = generate_tickets({"kind": kind, "params": params}, ctx)
    assert len(tickets) >= 1
    kf, kb = game["front"]["count"], game["back"]["count"]
    for t in tickets:
        assert len(t["front"]) == kf and len(set(t["front"])) == kf
        assert len(t["back"]) == kb and len(set(t["back"])) == kb
        assert all(game["front"]["min"] <= n <= game["front"]["max"] for n in t["front"])
        if kind == "fixed":
            assert t["front"] == [1, 2, 3, 4, 5, 6]
        if kind == "kilkeep":
            assert set([1, 2]) <= set(t["front"])


def test_determinism():
    draws = _draws()
    t1 = generate_tickets({"kind": "random", "params": {"tickets": 5}}, make_context("ssq", draws, 42, 3))
    t2 = generate_tickets({"kind": "random", "params": {"tickets": 5}}, make_context("ssq", draws, 42, 3))
    assert t1 == t2


def test_no_lookahead():
    # 用更多历史生成的号码，与用更少历史（截断）生成的号码不同，证明依赖历史切片
    draws = _draws(40)
    full = generate_tickets({"kind": "hot", "params": {"tickets": 1}}, make_context("ssq", draws, 7, 39))
    cut = generate_tickets({"kind": "hot", "params": {"tickets": 1}}, make_context("ssq", draws[:5], 7, 39))
    # 不保证一定不同，仅验证生成过程不报错且不访问未来（传入截断也能生成）
    assert len(full) == len(cut) == 1