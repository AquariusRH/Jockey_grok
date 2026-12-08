"""將新抓到的賠率 / 投注額「追加」寫入歷史 DataFrame（不覆蓋整段歷史）。"""

from datetime import datetime
from typing import Any, Dict, List
import numpy as np
import pandas as pd

from config import MAX_HISTORY_ROWS


def trim_history(df, max_rows=MAX_HISTORY_ROWS):
    if df is None or getattr(df, "empty", True):
        return df if df is not None else __import__("pandas").DataFrame()
    if len(df) > max_rows:
        return df.iloc[-max_rows:].copy()
    return df


def _append_row(
    df: pd.DataFrame,
    time_now: datetime,
    row_values,
    columns,
) -> pd.DataFrame:
    """
    用 concat 追加一列，避免 loc 覆寫或欄位對齊問題。
    同一時間戳若已存在則先移除再寫入（更新該秒資料，不整表重置）。
    """
    new_row = pd.DataFrame([list(row_values)], index=[time_now], columns=list(columns))
    if df is None or df.empty:
        return new_row

    # 欄位對齊：新舊欄位取聯集
    all_cols = list(dict.fromkeys(list(df.columns) + list(new_row.columns)))
    df = df.reindex(columns=all_cols)
    new_row = new_row.reindex(columns=all_cols)

    # 同時間戳更新而非重複
    if time_now in df.index:
        df = df.drop(index=time_now)

    out = pd.concat([df, new_row])
    out = out.sort_index()
    return trim_history(out, MAX_HISTORY_ROWS)


def append_odds(
    time_now: datetime,
    odds: Dict[str, Any],
    methods: List[str],
    odds_dict: Dict[str, pd.DataFrame],
    max_rows: int = MAX_HISTORY_ROWS,
) -> Dict[str, pd.DataFrame]:
    """追加一筆賠率快照到 odds_dict（保留既有歷史）。"""
    for method in methods:
        if method not in odds_dict or odds_dict[method] is None:
            odds_dict[method] = pd.DataFrame()

        if method in ("WIN", "PLA"):
            values = odds.get(method) or []
            if not values:
                continue
            cols = list(np.arange(1, len(values) + 1))
            odds_dict[method] = _append_row(
                odds_dict[method], time_now, values, cols
            )

        elif method in ("QIN", "QPL", "FCT", "TRI", "FF"):
            pairs = odds.get(method) or []
            if not pairs:
                continue
            combination, odds_array = zip(*pairs)
            odds_dict[method] = _append_row(
                odds_dict[method], time_now, odds_array, combination
            )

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
    追加一筆投注量快照。
    investment ≈ total_pool / 1000 / odds
    """
    for method in methods:
        if method not in investment_dict or investment_dict[method] is None:
            investment_dict[method] = pd.DataFrame()

        inv_list = investments.get(method) or []
        if not inv_list:
            continue
        pool_total = inv_list[0]

        if method in ("WIN", "PLA"):
            odd_values = odds.get(method) or []
            if not odd_values:
                continue
            cols = list(np.arange(1, len(odd_values) + 1))
            investment_row = [
                round(pool_total / 1000 / odd, 2)
                if odd and odd != np.inf and odd != 0
                else 0
                for odd in odd_values
            ]
            investment_dict[method] = _append_row(
                investment_dict[method], time_now, investment_row, cols
            )

        elif method in ("QIN", "QPL", "FCT", "TRI", "FF"):
            pairs = odds.get(method) or []
            if not pairs:
                continue
            combination, odds_array = zip(*pairs)
            investment_row = [
                round(pool_total / 1000 / odd, 2)
                if odd and odd != np.inf and odd != 0
                else 0
                for odd in odds_array
            ]
            investment_dict[method] = _append_row(
                investment_dict[method], time_now, investment_row, combination
            )

    return investment_dict


def history_len(odds_dict: Dict[str, pd.DataFrame], method: str = "WIN") -> int:
    """回傳某 method 已累積的歷史筆數。"""
    df = odds_dict.get(method) if odds_dict else None
    if df is None or df.empty:
        return 0
    return len(df)
