# free signals: https://194-242-56-10.sslip.io/m/gh
"""策略定义与号码生成（无未来信息：只使用传入的历史切片）。"""
import random
from collections import Counter
from typing import Dict, List

from ..lottery.rules import get_game

STRATEGY_KINDS: Dict[str, dict] = {
    "hot": {"label": "热号策略", "desc": "从历史出现频率最高的前 N 个号码中随机选号",
            "defaults": {"tickets": 1, "top_front": 8, "top_back": 4}},
    "cold": {"label": "冷号策略", "desc": "从当前遗漏最久的前 N 个号码中随机选号",
             "defaults": {"tickets": 1, "top_front": 8, "top_back": 4}},
    "fixed": {"label": "守号策略", "desc": "固定一组号码每期不变",
              "defaults": {"front": [], "back": []}},
    "random": {"label": "随机策略", "desc": "均匀随机选号（可设种子复现）",
               "defaults": {"tickets": 1}},
    "composite": {"label": "条件组合", "desc": "按和值/奇偶/大小/区间/连号/杀号/胆码过滤",
                  "defaults": {}},
    "kilkeep": {"label": "胆拖策略", "desc": "胆码固定，拖码按热/冷/随机补足",
                "defaults": {"tickets": 1, "dan_front": [], "dan_back": [], "fill": "random", "top": 8}},
}


def _freq_omission(draws: List[dict], zone: str, lo: int, hi: int):
    freq = Counter()
    last = {n: -1 for n in range(lo, hi + 1)}
    for idx, d in enumerate(draws):
        for n in d[zone]:
            freq[n] += 1
            last[n] = idx
    total = len(draws)
    om = {n: (total - 1 - last[n]) if last[n] >= 0 else total for n in range(lo, hi + 1)}
    return freq, om


def _weighted(candidates: List[int], weights: List[float], k: int, rng: random.Random) -> List[int]:
    pool, w = list(candidates), list(weights)
    out = []
    for _ in range(k):
        if not pool:
            break
        total = sum(w)
        if total <= 0:
            w = [1.0] * len(pool)
            total = float(len(pool))
        r = rng.random() * total
        acc, idx = 0.0, 0
        for i, wt in enumerate(w):
            acc += wt
            if r <= acc:
                idx = i
                break
        out.append(pool[idx])
        pool.pop(idx)
        w.pop(idx)
    return sorted(out)


def _gen_front_back(game: dict, ctx: dict, kind: str, p: dict, rng: random.Random):
    fl, fh = game["front"]["min"], game["front"]["max"]
    bl, bh = game["back"]["min"], game["back"]["max"]
    kf, kb = game["front"]["count"], game["back"]["count"]

    if kind == "fixed":
        front = sorted(set(p.get("front") or []))
        back = sorted(set(p.get("back") or []))
        if len(front) != kf or len(back) != kb:
            raise ValueError("守号策略需配置正确数量的 front/back")
        return front, back

    if kind == "kilkeep":
        dan_f = sorted(set(p.get("dan_front") or []))
        dan_b = sorted(set(p.get("dan_back") or []))
        fill = p.get("fill", "random")
        top = int(p.get("top", 8))
        freq_f, om_f = _freq_omission(ctx["draws"], "front", fl, fh)
        freq_b, om_b = _freq_omission(ctx["draws"], "back", bl, bh)
        return (_fill(dan_f, kf, list(range(fl, fh + 1)), fill, top, freq_f, om_f, rng),
                _fill(dan_b, kb, list(range(bl, bh + 1)), fill, top, freq_b, om_b, rng))

    freq_f, om_f = _freq_omission(ctx["draws"], "front", fl, fh)
    freq_b, om_b = _freq_omission(ctx["draws"], "back", bl, bh)
    front_c = list(range(fl, fh + 1))
    back_c = list(range(bl, bh + 1))

    if kind == "hot":
        tpf, tpb = int(p.get("top_front", 8)), int(p.get("top_back", 4))
        hot_f = [n for n, _ in sorted(freq_f.items(), key=lambda x: -x[1])[:tpf]]
        hot_b = [n for n, _ in sorted(freq_b.items(), key=lambda x: -x[1])[:tpb]]
        return (sorted(rng.sample(hot_f, min(kf, len(hot_f)))) if len(hot_f) >= kf
                else sorted(rng.sample(front_c, kf)),
                sorted(rng.sample(hot_b, min(kb, len(hot_b)))) if len(hot_b) >= kb
                else sorted(rng.sample(back_c, kb)))

    if kind == "cold":
        tpf, tpb = int(p.get("top_front", 8)), int(p.get("top_back", 4))
        cold_f = [n for n, _ in sorted(om_f.items(), key=lambda x: -x[1])[:tpf]]
        cold_b = [n for n, _ in sorted(om_b.items(), key=lambda x: -x[1])[:tpb]]
        return (sorted(rng.sample(cold_f, min(kf, len(cold_f)))) if len(cold_f) >= kf
                else sorted(rng.sample(front_c, kf)),
                sorted(rng.sample(cold_b, min(kb, len(cold_b)))) if len(cold_b) >= kb
                else sorted(rng.sample(back_c, kb)))

    if kind == "random":
        return sorted(rng.sample(front_c, kf)), sorted(rng.sample(back_c, kb))

    if kind == "composite":
        return _composite(game, p, front_c, back_c, kf, kb, rng, freq_b, om_b)

    raise ValueError(f"未知策略类型 {kind}")


def _fill(dan: List[int], k: int, all_cands: List[int], fill: str, top: int,
          freq, om, rng: random.Random) -> List[int]:
    dan = [n for n in dan if n in all_cands]
    if len(dan) > k:
        raise ValueError("胆码数量超过该类选号数")
    need = k - len(dan)
    rest = [n for n in all_cands if n not in dan]
    if fill == "hot":
        ranked = sorted(rest, key=lambda n: -freq.get(n, 0))[:top]
    elif fill == "cold":
        ranked = sorted(rest, key=lambda n: -om.get(n, 0))[:top]
    else:
        ranked = rest
    if len(ranked) < need:
        ranked = rest
    pick = rng.sample(ranked, need) if len(ranked) >= need else rng.sample(rest, need)
    return sorted(dan + pick)


def _composite(game, p, front_c, back_c, kf, kb, rng, freq_b, om_b):
    dan = sorted(set(p.get("dan_front") or []))
    kill = sorted(set(p.get("kill_front") or []))
    sr = p.get("sum_range")
    odds = p.get("odd_range")
    bigs = p.get("big_range")
    zones = p.get("zone_ranges")
    no_con = bool(p.get("no_consecutive", False))
    fl, fh = game["front"]["min"], game["front"]["max"]
    big_th = (fl + fh + 1) // 2
    zb = [(1, 11), (12, 22), (23, 33)] if game["game_type"] == "ssq" else [(1, 12), (13, 24), (25, 35)]

    dan = [n for n in dan if fl <= n <= fh]
    if len(dan) > kf:
        raise ValueError("胆码数量超过红球/前区选号数")
    pool = [n for n in front_c if n not in dan and n not in kill]
    need = kf - len(dan)
    if len(pool) < need:
        raise ValueError("候选号码不足（杀号+胆码冲突）")

    def ok(s: List[int]):
        ssum = sum(s)
        if sr and not (sr[0] <= ssum <= sr[1]):
            return False
        odd = sum(1 for n in s if n % 2 == 1)
        if odds and not (odds[0] <= odd <= odds[1]):
            return False
        bigc = sum(1 for n in s if n >= big_th)
        if bigs and not (bigs[0] <= bigc <= bigs[1]):
            return False
        if zones:
            zc = [0, 0, 0]
            for n in s:
                for i, (a, b) in enumerate(zb):
                    if a <= n <= b:
                        zc[i] += 1
                        break
            for i, (a, b) in enumerate(zones):
                if not (a <= zc[i] <= b):
                    return False
        if no_con:
            ss = sorted(s)
            if any(ss[i] == ss[i - 1] + 1 for i in range(1, len(ss))):
                return False
        return True

    front = None
    for _ in range(800):
        cand = sorted(dan + rng.sample(pool, need))
        if ok(cand):
            front = cand
            break
    if front is None:
        front = sorted(dan + rng.sample(pool, need))

    # 后区
    bl, bh = game["back"]["min"], game["back"]["max"]
    dan_b = sorted(set(n for n in (p.get("dan_back") or []) if bl <= n <= bh))
    kill_b = sorted(set(n for n in (p.get("kill_back") or []) if bl <= n <= bh))
    back_pool = [n for n in back_c if n not in dan_b and n not in kill_b]
    back_kind = p.get("back_kind", "random")
    if back_kind == "hot":
        ranked = sorted(back_pool, key=lambda n: -freq_b.get(n, 0))[:max(kb, 4)]
    elif back_kind == "cold":
        ranked = sorted(back_pool, key=lambda n: -om_b.get(n, 0))[:max(kb, 4)]
    else:
        ranked = back_pool
    need_b = kb - len([n for n in dan_b if n in back_c])
    pick_b = rng.sample(ranked, need_b) if len(ranked) >= need_b else rng.sample(back_pool, need_b)
    back = sorted(dan_b + pick_b)

    return front, back[:kb]


def generate_tickets(strategy_cfg: dict, ctx: dict) -> List[dict]:
    """按策略配置生成本期投注票（ctx 内含 game/draws/rng，draws 仅为历史切片）。"""
    kind = strategy_cfg["kind"]
    p = strategy_cfg.get("params") or {}
    game = ctx["game"]
    rng = ctx["rng"]
    tickets = int(p.get("tickets", 1) or 1)
    tickets = max(1, min(tickets, 50))
    out = []
    for _ in range(tickets):
        front, back = _gen_front_back(game, ctx, kind, p, rng)
        out.append({"front": sorted(set(front)), "back": sorted(set(back))})
    return out


def make_context(game_type: str, draws: List[dict], seed: int, idx: int) -> dict:
    return {
        "game": get_game(game_type),
        "draws": draws,
        "rng": random.Random(seed * 1_000_003 + idx * 97),
    }