"""將新抓到的賠率 / 投注額寫入歷史 DataFrame。"""

from datetime import datetime
from typing import Any, Dict, List
import numpy as np
import pandas as pd

from config import MAX_HISTORY_ROWS
from core.state import trim_history


def append_odds(
    time_now: datetime,
    odds: Dict[str, Any],
    methods: List[str],
    odds_dict: Dict[str, pd.DataFrame],
    max_rows: int = MAX_HISTORY_ROWS,
) -> Dict[str, pd.DataFrame]:
    """更新 odds_dict，回傳更新後的字典。"""
    for method in methods:
        if method in ("WIN", "PLA"):
            values = odds.get(method) or []
            if not values:
                continue
            if odds_dict[method].empty:
                odds_dict[method] = pd.DataFrame(
                    columns=np.arange(1, len(values) + 1)
                )
            odds_dict[method].loc[time_now] = values
            odds_dict[method] = trim_history(odds_dict[method], max_rows)

        elif method in ("QIN", "QPL", "FCT", "TRI", "FF"):
            pairs = odds.get(method) or []
            if not pairs:
                continue
            combination, odds_array = zip(*pairs)
            if odds_dict[method].empty:
                odds_dict[method] = pd.DataFrame(columns=combination)
            odds_dict[method].loc[time_now] = odds_array
            odds_dict[method] = trim_history(odds_dict[method], max_rows)

    return odds_dict


def append_investment(
    time_now: datetime,
    investments: Dict[str, Any],
    odds: Dict[str, Any],
    methods: List[str],
    investment_dict: Dict[str, pd.DataFrame],
    max_rows: int = MAX_HISTORY_ROWS,
) -> Dict[str, pd.DataFrame]:
    """
    將總投注額轉換成「每馬 / 每組合」投注量後寫入。
    investment ≈ total_pool / 1000 / odds
    """
    for method in methods:
        inv_list = investments.get(method) or []
        if not inv_list:
            continue
        pool_total = inv_list[0]

        if method in ("WIN", "PLA"):
            odd_values = odds.get(method) or []
            if not odd_values:
                continue
            if investment_dict[method].empty:
                investment_dict[method] = pd.DataFrame(
                    columns=np.arange(1, len(odd_values) + 1)
                )
            investment_row = [
                round(pool_total / 1000 / odd, 2) if odd and odd != np.inf else 0
                for odd in odd_values
            ]
            investment_dict[method].loc[time_now] = investment_row
            investment_dict[method] = trim_history(
                investment_dict[method], max_rows
            )

        elif method in ("QIN", "QPL", "FCT", "TRI", "FF"):
            pairs = odds.get(method) or []
            if not pairs:
                continue
            combination, odds_array = zip(*pairs)
            if investment_dict[method].empty:
                investment_dict[method] = pd.DataFrame(columns=combination)
            investment_row = [
                round(pool_total / 1000 / odd, 2) if odd and odd != np.inf else 0
                for odd in odds_array
            ]
            investment_dict[method].loc[time_now] = investment_row
            investment_dict[method] = trim_history(
                investment_dict[method], max_rows
            )

    return investment_dict
