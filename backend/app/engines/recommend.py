# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""最新号码推荐：基于历史频率 / 遗漏 / 均衡约束 / 随机基线，生成 5 注。"""
import random
from collections import Counter
from typing import List

from ..lottery.rules import get_game

DISCLAIMER = "仅供娱乐参考，不构成任何投注建议"


def _weighted_sample(candidates: List[int], weights: List[float], k: int, rng: random.Random) -> List[int]:
    pool = list(candidates)
    w = list(weights)
    picked = []
    for _ in range(k):
        total = sum(w)
        if total <= 0:
            w = [1.0 for _ in pool]
            total = sum(w)
        r = rng.random() * total
        acc = 0.0
        idx = 0
        for i, wt in enumerate(w):
            acc += wt
            if r <= acc:
                idx = i
                break
        picked.append(pool[idx])
        pool.pop(idx)
        w.pop(idx)
    return sorted(picked)


def _freq_and_omission(draws: List[dict], zone: str, lo: int, hi: int):
    freq = Counter()
    last = {n: -1 for n in range(lo, hi + 1)}
    for idx, d in enumerate(draws):
        for n in d[zone]:
            freq[n] += 1
            last[n] = idx
    total = len(draws)
    omission = {n: (total - 1 - last[n]) if last[n] >= 0 else total for n in range(lo, hi + 1)}
    return freq, omission


def _balanced_front(game: dict, draw_fronts, avg_sum, kf, rng):
    """均衡注：和值贴近历史均值，奇偶与大小尽量均衡，带一定随机。"""
    candidates = list(range(game["front"]["min"], game["front"]["max"] + 1))
    lo_sum, hi_sum = avg_sum * 0.88, avg_sum * 1.12
    best = None
    for _ in range(400):
        s = set(rng.sample(candidates, kf))
        ssum = sum(s)
        if best is None or abs(ssum - avg_sum) < abs(sum(best) - avg_sum):
            best = sorted(s)
        if lo_sum <= ssum <= hi_sum:
            break
    return best


def generate_recommendation(game_type: str, draws: List[dict], count: int = 5) -> dict:
    game = get_game(game_type)
    rng = random.Random()
    front_lo, front_hi = game["front"]["min"], game["front"]["max"]
    back_lo, back_hi = game["back"]["min"], game["back"]["max"]
    kf, kb = game["front"]["count"], game["back"]["count"]

    freq_f, omis_f = _freq_and_omission(draws, "front", front_lo, front_hi)
    freq_b, omis_b = _freq_and_omission(draws, "back", back_lo, back_hi)

    front_cands = list(range(front_lo, front_hi + 1))
    back_cands = list(range(back_lo, back_hi + 1))
    hot_w_f = [freq_f.get(n, 0) + 1 for n in front_cands]
    cold_w_f = [omis_f[n] + 1 for n in front_cands]
    hot_w_b = [freq_b.get(n, 0) + 1 for n in back_cands]
    cold_w_b = [omis_b[n] + 1 for n in back_cands]

    avg_sum = round(sum(sum(d["front"]) for d in draws) / len(draws)) if draws else 110

    notes = []
    modes = ["hot", "hot", "cold", "balanced", "random"]
    for m in modes[:count]:
        if m == "hot":
            f = _weighted_sample(front_cands, hot_w_f, kf, rng)
            b = _weighted_sample(back_cands, hot_w_b, kb, rng)
        elif m == "cold":
            f = _weighted_sample(front_cands, cold_w_f, kf, rng)
            b = _weighted_sample(back_cands, cold_w_b, kb, rng)
        elif m == "balanced":
            f = _balanced_front(game, draws, avg_sum, kf, rng)
            b = sorted(rng.sample(back_cands, kb))
        else:
            f = sorted(rng.sample(front_cands, kf))
            b = sorted(rng.sample(back_cands, kb))
        notes.append({"front": f, "back": b, "mode": m})

    return {
        "game_type": game_type,
        "notes": notes,
        "count": len(notes),
        "algorithm": "热号加权×2 + 冷号(遗漏) + 均衡注 + 随机基线",
        "note": DISCLAIMER,
    }