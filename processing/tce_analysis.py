"""三重彩投注額分析與排名。"""

from typing import Any, Dict, Optional
import numpy as np
import pandas as pd

from core.time_utils import normalize_datetime_index, normalize_timestamp


def normalize_tce_horse_no(value) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    value = str(value).strip()
    try:
        number = float(value)
        if number.is_integer():
            return str(int(number))
    except (ValueError, TypeError):
        pass
    return value


def analyze_tce_investment(
    tce_df: pd.DataFrame,
    race_no: int,
    race_df: Optional[pd.DataFrame] = None,
    win_odds_df: Optional[pd.DataFrame] = None,
) -> Optional[Dict[str, Any]]:
    """分析 TCE 資金變化。"""
    if tce_df is None or tce_df.empty:
        return None
    if not isinstance(tce_df.columns, pd.MultiIndex):
        return None

    df = tce_df.copy()
    df.index = normalize_datetime_index(df.index)
    df = df.loc[~df.index.isna()].sort_index()
    df = df[~df.index.duplicated(keep="last")]
    if df.empty:
        return None

    latest_time = df.index[-1]
    one_min_ago = latest_time - pd.Timedelta(minutes=1)
    three_min_ago = latest_time - pd.Timedelta(minutes=3)

    horse_name_map = {}
    if race_df is not None and not race_df.empty:
        for idx, row in race_df.iterrows():
            hno = normalize_tce_horse_no(row.get("馬號", idx))
            if hno:
                horse_name_map[hno] = str(row.get("馬名", "") or "").strip()

    # WIN odds history (simple latest only for summary)
    odds_map = {}
    if win_odds_df is not None and not win_odds_df.empty:
        latest = win_odds_df.iloc[-1]
        for col, odds in latest.items():
            hno = normalize_tce_horse_no(col)
            try:
                odds_map[hno] = float(odds)
            except (TypeError, ValueError):
                pass

    horse_columns: Dict[str, list] = {}
    for col in df.columns:
        if not isinstance(col, tuple) or len(col) < 1:
            continue
        hno = normalize_tce_horse_no(col[0])
        if hno:
            horse_columns.setdefault(hno, []).append(col)

    results = []
    for horse_no, columns in horse_columns.items():
        horse_df = df[columns].apply(pd.to_numeric, errors="coerce")
        horse_history = (
            horse_df.sum(axis=1, min_count=1).dropna().sort_index()
        )
        if horse_history.empty or latest_time not in horse_history.index:
            continue
        latest_amount = horse_history.loc[latest_time]
        if pd.isna(latest_amount):
            continue

        def amount_at_or_before(hist, t):
            before = hist[hist.index <= t]
            return before.iloc[-1] if not before.empty else np.nan

        one_min_amount = amount_at_or_before(horse_history, one_min_ago)
        three_min_amount = amount_at_or_before(horse_history, three_min_ago)
        one_min_change = (
            latest_amount - one_min_amount
            if pd.notna(one_min_amount)
            else np.nan
        )
        three_min_change = (
            latest_amount - three_min_amount
            if pd.notna(three_min_amount)
            else np.nan
        )

        results.append(
            {
                "馬號": horse_no,
                "馬名": horse_name_map.get(horse_no, ""),
                "當刻獨贏賠率": odds_map.get(horse_no, np.nan),
                "三分鐘前總投注額": three_min_amount,
                "三分鐘資金變化": three_min_change,
                "一分鐘前總投注額": one_min_amount,
                "一分鐘資金變化": one_min_change,
                "最新總投注額": latest_amount,
            }
        )

    if not results:
        return None

    summary_df = pd.DataFrame(results)
    summary_df = summary_df.sort_values(
        by=["一分鐘資金變化", "當刻獨贏賠率"],
        ascending=[False, True],
        na_position="last",
        kind="mergesort",
    ).reset_index(drop=True)

    return {
        "horse_summary": summary_df,
        "latest_total": summary_df["最新總投注額"].sum(min_count=1),
        "one_min_total_change": summary_df["一分鐘資金變化"].sum(min_count=1),
        "three_min_total_change": summary_df["三分鐘資金變化"].sum(min_count=1),
        "latest_time": latest_time,
    }
