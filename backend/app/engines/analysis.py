"""技术指标分析：频率、遗漏、和值、跨度、奇偶、大小、区间、连号、重号、邻号、AC、质合、尾数。"""
from collections import Counter
from typing import Dict, List

from ..lottery.rules import get_game

PRIMES_35 = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31}
PRIMES_16 = {2, 3, 5, 7, 11, 13}


def _is_prime(n: int, pool: set) -> bool:
    return n in pool


def _zone_bounds(game_type: str):
    """三区划分：[(s1,e1),(s2,e2),(s3,e3)]（用于前区/红球）。"""
    if game_type == "ssq":
        return [(1, 11), (12, 22), (23, 33)]
    return [(1, 12), (13, 24), (25, 35)]


def _big_threshold(lo: int, hi: int) -> int:
    return (lo + hi + 1) // 2


def ac_value(nums: List[int]) -> int:
    """AC 值 = 两两差值不同个数 − (号码个数 − 1)。"""
    nums = sorted(set(nums))
    k = len(nums)
    if k < 2:
        return 0
    diffs = set()
    for i in range(k):
        for j in range(i + 1, k):
            diffs.add(nums[j] - nums[i])
    return len(diffs) - (k - 1)


def _freq_and_missing(draws: List[dict], zone: str, lo: int, hi: int) -> Dict:
    """返回某区（front/back）的频率、遗漏、冷热。

    current 当前遗漏（距上次出现已隔期数）；max 历史最大遗漏；
    avg 平均遗漏（每次开出前的遗漏期数均值）。
    """
    seq = [d[zone] for d in draws]
    total = len(seq)
    freq: Counter = Counter()
    for nums in seq:
        for n in nums:
            freq[n] += 1

    omissions = {}
    for n in range(lo, hi + 1):
        last = -1
        gaps = []
        for idx, nums in enumerate(seq):
            if n in nums:
                gaps.append(idx - last - 1)
                last = idx
        current = total - 1 - last
        max_gap = max(gaps + [current])
        avg = round(sum(gaps) / len(gaps), 2) if gaps else float(total)
        omissions[str(n)] = {"current": current, "max": max_gap, "avg": avg}

    hot = sorted(freq.items(), key=lambda x: (-x[1], x[0]))
    cold = sorted(freq.items(), key=lambda x: (x[1], x[0]))
    return {
        "frequencies": {str(n): freq.get(n, 0) for n in range(lo, hi + 1)},
        "omissions": omissions,
        "hot": [[n, c] for n, c in hot],
        "cold": [[n, c] for n, c in cold],
        "avg_frequency": round(total / (hi - lo + 1), 3) if total else 0.0,
    }


def compute_summary(game_type: str, draws: List[dict]) -> Dict:
    """对给定升序开奖序列做全指标分析。"""
    game = get_game(game_type)
    front_lo, front_hi = game["front"]["min"], game["front"]["max"]
    back_lo, back_hi = game["back"]["min"], game["back"]["max"]

    # 给每条记录打上 game_type 便于内部（这里直接用入参）
    front_stats = _freq_and_missing(draws, "front", front_lo, front_hi)
    back_stats = _freq_and_missing(draws, "back", back_lo, back_hi)

    big_front = _big_threshold(front_lo, front_hi)
    big_back = _big_threshold(back_lo, back_hi)
    zb = _zone_bounds(game_type)
    prime_front = PRIMES_35 if front_hi >= 33 else PRIMES_16
    prime_back = PRIMES_16

    series = {
        "issues": [], "dates": [],
        "front_sums": [], "front_spans": [],
        "front_odd": [], "front_big": [],
        "front_prime": [], "front_consecutive_max": [],
        "front_repeat": [], "front_ac": [],
        "front_zones": [],
        "back_odd": [], "back_big": [],
    }
    tail_counter: Counter = Counter()
    prev_front = None
    for d in draws:
        front = sorted(d["front"])
        back = sorted(d["back"])
        series["issues"].append(d["issue"])
        series["dates"].append(d["date"])
        series["front_sums"].append(sum(front))
        series["front_spans"].append(max(front) - min(front))
        series["front_odd"].append(sum(1 for n in front if n % 2 == 1))
        series["front_big"].append(sum(1 for n in front if n >= big_front))
        series["front_prime"].append(sum(1 for n in front if _is_prime(n, prime_front)))
        series["front_ac"].append(ac_value(front))
        # 区间计数
        zc = [0, 0, 0]
        for n in front:
            for i, (s, e) in enumerate(zb):
                if s <= n <= e:
                    zc[i] += 1
                    break
        series["front_zones"].append(zc)
        # 连号：最长连续 run
        run = max_run = 1
        for i in range(1, len(front)):
            if front[i] == front[i - 1] + 1:
                run += 1
                max_run = max(max_run, run)
            else:
                run = 1
        series["front_consecutive_max"].append(max_run if len(front) > 1 else 0)
        # 重号
        if prev_front is not None:
            series["front_repeat"].append(len(set(front) & set(prev_front)))
        else:
            series["front_repeat"].append(0)
        prev_front = front
        # 后区
        series["back_odd"].append(sum(1 for n in back if n % 2 == 1))
        series["back_big"].append(sum(1 for n in back if n >= big_back))
        for n in front:
            tail_counter[n % 10] += 1

    repeats = series["front_repeat"]
    return {
        "game_type": game_type,
        "game_name": game["name"],
        "count": len(draws),
        "front": {"range": [front_lo, front_hi], **front_stats},
        "back": {"range": [back_lo, back_hi], **back_stats},
        "series": series,
        "adjacent": {
            "avg_sum": round(sum(series["front_sums"]) / len(series["front_sums"] or [1]), 2),
            "avg_span": round(sum(series["front_spans"]) / len(series["front_spans"] or [1]), 2),
            "avg_ac": round(sum(series["front_ac"]) / len(series["front_ac"] or [1]), 2),
            "repeat_ratio": round(sum(repeats) / len(repeats or [1]), 3),
        },
        "tail_distribution": {str(k): tail_counter.get(k, 0) for k in range(10)},
        "zone_bounds": zb,
    }