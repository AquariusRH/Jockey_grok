"""資金流差異、綜合投注量計算。"""

from datetime import datetime
from typing import Any, Dict, List
import numpy as np
import pandas as pd

from config import MAX_HISTORY_ROWS
from core.state import trim_history


def investment_combined(time_now: datetime, df: pd.DataFrame) -> pd.DataFrame:
    """將 QIN/QPL 組合投注量拆回各馬加總。"""
    sums: Dict[int, float] = {}
    for col in df.columns:
        parts = str(col).split(",")
        if len(parts) != 2:
            continue
        try:
            num1, num2 = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        col_sum = float(df[col].sum())
        sums[num1] = sums.get(num1, 0.0) + col_sum
        sums[num2] = sums.get(num2, 0.0) + col_sum
    sums_df = pd.DataFrame([sums], index=[time_now]) / 2
    return sums_df


def compute_diff(
    time_now: datetime,
    investments: Dict[str, Any],
    methods: List[str],
    investment_dict: Dict[str, pd.DataFrame],
    odds_dict: Dict[str, pd.DataFrame],
    diff_dict: Dict[str, pd.DataFrame],
) -> Dict[str, pd.DataFrame]:
    """
    計算實際投注量與「依前次賠率期望」的差異。
    需要至少 2 筆歷史資料。
    """
    for method in methods:
        inv_df = investment_dict.get(method)
        odds_df = odds_dict.get(method)
        if inv_df is None or inv_df.empty or len(inv_df) < 2:
            continue
        if odds_df is None or odds_df.empty or len(odds_df) < 2:
            continue

        inv_list = investments.get(method) or []
        if not inv_list:
            continue
        pool_total = inv_list[0]

        latest_investment = inv_df.tail(1).values
        last_time_odds = odds_df.tail(2).head(1).values

        try:
            expected = pool_total / 1000 / last_time_odds
            expected = np.where(
                np.isinf(last_time_odds) | (last_time_odds == 0), 0, expected
            )
            diff = np.round(latest_investment - expected, 0)
            diff_df = pd.DataFrame(
                diff, columns=inv_df.columns, index=[time_now]
            )

            if method in ("WIN", "PLA"):
                if method not in diff_dict or diff_dict[method].empty:
                    diff_dict[method] = diff_df
                else:
                    diff_dict[method] = pd.concat(
                        [diff_dict[method], diff_df]
                    )
                diff_dict[method] = trim_history(diff_dict[method])
            elif method in ("QIN", "QPL"):
                combined = investment_combined(time_now, diff_df)
                if method not in diff_dict or diff_dict[method].empty:
                    diff_dict[method] = combined
                else:
                    diff_dict[method] = pd.concat(
                        [diff_dict[method], combined]
                    )
                diff_dict[method] = trim_history(diff_dict[method])
        except Exception:
            continue

    return diff_dict


def update_overall_investment(
    time_now: datetime,
    methods: List[str],
    investment_dict: Dict[str, pd.DataFrame],
    overall_dict: Dict[str, pd.DataFrame],
) -> Dict[str, pd.DataFrame]:
    """更新 overall_investment_dict（含 overall）。"""
    win_df = investment_dict.get("WIN")
    if win_df is None or win_df.empty:
        return overall_dict

    no_of_horse = len(win_df.columns)

    for method in methods:
        if method in ("WIN", "PLA"):
            src = investment_dict.get(method)
            if src is None or src.empty:
                continue
            new_data = src.tail(1)
            if method not in overall_dict or overall_dict[method].empty:
                overall_dict[method] = new_data.copy()
            else:
                overall_dict[method] = pd.concat(
                    [overall_dict[method], new_data]
                )
            overall_dict[method] = trim_history(overall_dict[method])

        elif method in ("QIN", "QPL"):
            src = investment_dict.get(method)
            if src is None or src.empty:
                continue
            new_data = investment_combined(time_now, src.tail(1))
            if method not in overall_dict or overall_dict[method].empty:
                overall_dict[method] = new_data.copy()
            else:
                overall_dict[method] = pd.concat(
                    [overall_dict[method], new_data]
                )
            overall_dict[method] = trim_history(overall_dict[method])

    total_row = pd.DataFrame(
        index=[time_now], columns=np.arange(1, no_of_horse + 1), dtype=float
    )
    for horse in range(1, no_of_horse + 1):
        total = 0.0
        for method in methods:
            odf = overall_dict.get(method)
            if odf is None or odf.empty:
                continue
            if horse not in odf.columns:
                continue
            try:
                total += float(odf[horse].values[-1])
            except Exception:
                continue
        total_row[horse] = total

    if "overall" not in overall_dict or overall_dict["overall"].empty:
        overall_dict["overall"] = total_row
    else:
        overall_dict["overall"] = pd.concat(
            [overall_dict["overall"], total_row]
        )
    overall_dict["overall"] = trim_history(overall_dict["overall"])
    return overall_dict


def update_overall_diff(
    time_now: datetime,
    methods: List[str],
    diff_dict: Dict[str, pd.DataFrame],
) -> Dict[str, pd.DataFrame]:
    """將各 method 的 diff 加總成 overall。"""
    total = None
    for method in methods:
        df = diff_dict.get(method)
        if df is None or df.empty:
            continue
        row_sum = df.sum(axis=0)
        if total is None:
            total = row_sum
        else:
            total = total.add(row_sum, fill_value=0)

    if total is None:
        return diff_dict

    total_df = pd.DataFrame([total], index=[time_now])
    if "overall" not in diff_dict or diff_dict["overall"].empty:
        diff_dict["overall"] = total_df
    else:
        diff_dict["overall"] = pd.concat([diff_dict["overall"], total_df])
    diff_dict["overall"] = trim_history(diff_dict["overall"])
    return diff_dict
