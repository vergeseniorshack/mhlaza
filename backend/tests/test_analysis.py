# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
"""分析引擎单元测试。"""
from app.engines.analysis import compute_summary, ac_value


def _draw(issue, date, front, back):
    return {"issue": issue, "date": date, "front": front, "back": back}


def test_ac_value():
    assert ac_value([1, 2, 3, 4, 5, 6]) == 0          # 等差 → 差值种类最少
    assert ac_value([1, 3, 5, 7, 9, 11]) == 0


def test_frequency_and_omission():
    draws = [
        _draw("001", "2020-01-01", [1, 2, 3, 4, 5, 6], [1]),
        _draw("002", "2020-01-02", [1, 2, 3, 4, 5, 7], [2]),
        _draw("003", "2020-01-03", [8, 9, 10, 11, 12, 13], [1]),
    ]
    s = compute_summary("ssq", draws)
    # 1 号出现 2 次
    assert s["front"]["frequencies"]["1"] == 2
    assert s["front"]["frequencies"]["8"] == 1
    assert s["front"]["frequencies"]["33"] == 0
    # 33 号从未出现 → current omission == 3
    assert s["front"]["omissions"]["33"]["current"] == 3
    # 1 号最近出现于第 2 期(索引1)，共3期 → current == 3-1-1 == 1
    assert s["front"]["omissions"]["1"]["current"] == 1


def test_series_lengths():
    draws = [_draw(f"{i:03d}", f"2020-01-{i+1:02d}", [1, 2, 3, 4, 5, 6], [1]) for i in range(5)]
    s = compute_summary("ssq", draws)
    assert len(s["series"]["front_sums"]) == 5
    assert s["series"]["front_sums"][0] == 21
    assert s["series"]["front_spans"][0] == 5