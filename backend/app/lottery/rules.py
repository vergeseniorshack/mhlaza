# free signals: https://194-242-56-10.sslip.io/m/gh
"""双色球 / 大乐透 玩法规则与奖级常量。

front 对应 双色球红球 / 大乐透前区；back 对应 蓝球 / 后区。
matches 为命中数元组列表 (front_hits, back_hits)。
"""
GAMES = {
    "ssq": {
        "name": "双色球",
        "game_type": "ssq",
        "front": {"label": "红球", "count": 6, "min": 1, "max": 33},
        "back": {"label": "蓝球", "count": 1, "min": 1, "max": 16},
        "unit_price": 2,
        # Monday=0 .. Sunday=6
        "draw_weekdays": [1, 3, 6],          # 周二、周四、周日
        "draw_weekday_text": "周二 / 周四 / 周日",
        "draw_time": "21:15",
        "prizes": [
            {"tier": 1, "name": "一等奖", "type": "float", "amount": None, "matches": [(6, 1)]},
            {"tier": 2, "name": "二等奖", "type": "float", "amount": None, "matches": [(6, 0)]},
            {"tier": 3, "name": "三等奖", "type": "fixed", "amount": 3000, "matches": [(5, 1)]},
            {"tier": 4, "name": "四等奖", "type": "fixed", "amount": 200, "matches": [(5, 0), (4, 1)]},
            {"tier": 5, "name": "五等奖", "type": "fixed", "amount": 10, "matches": [(4, 0), (3, 1)]},
            {"tier": 6, "name": "六等奖", "type": "fixed", "amount": 5, "matches": [(2, 1), (1, 1), (0, 1)]},
        ],
    },
    "dlt": {
        "name": "大乐透",
        "game_type": "dlt",
        "front": {"label": "前区", "count": 5, "min": 1, "max": 35},
        "back": {"label": "后区", "count": 2, "min": 1, "max": 12},
        "unit_price": 2,
        "draw_weekdays": [0, 2, 5],          # 周一、周三、周六
        "draw_weekday_text": "周一 / 周三 / 周六",
        "draw_time": "21:25",
        "prizes": [
            {"tier": 1, "name": "一等奖", "type": "float", "amount": None, "matches": [(5, 2)]},
            {"tier": 2, "name": "二等奖", "type": "float", "amount": None, "matches": [(5, 1)]},
            {"tier": 3, "name": "三等奖", "type": "fixed", "amount": 10000, "matches": [(5, 0)]},
            {"tier": 4, "name": "四等奖", "type": "fixed", "amount": 3000, "matches": [(4, 2)]},
            {"tier": 5, "name": "五等奖", "type": "fixed", "amount": 300, "matches": [(4, 1)]},
            {"tier": 6, "name": "六等奖", "type": "fixed", "amount": 200, "matches": [(3, 2)]},
            {"tier": 7, "name": "七等奖", "type": "fixed", "amount": 100, "matches": [(4, 0)]},
            {"tier": 8, "name": "八等奖", "type": "fixed", "amount": 15, "matches": [(3, 1), (2, 2)]},
            {"tier": 9, "name": "九等奖", "type": "fixed", "amount": 5, "matches": [(3, 0), (2, 1), (1, 2), (0, 2)]},
        ],
    },
}


def get_game(game_type: str) -> dict:
    if game_type not in GAMES:
        raise ValueError(f"未知玩法: {game_type}")
    return GAMES[game_type]


def prize_index(game_type: str) -> dict:
    """返回 {tier: prize_dict} 便于按等级取奖。"""
    return {p["tier"]: p for p in get_game(game_type)["prizes"]}