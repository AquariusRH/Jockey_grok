"""連贏 (QIN) Henery Model 計算。"""

from typing import Optional
import itertools
import re
import numpy as np
import pandas as pd


def compute_henery_qin(
    win_df: pd.DataFrame,
    qin_df: pd.DataFrame,
    gamma: float = 1.18,
    qin_rank_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """計算所有組合的理論 Q、Value 與排名資訊。"""
    if win_df is None or qin_df is None or win_df.empty or qin_df.empty:
        return pd.DataFrame()

    latest_win = win_df.iloc[-1]
    win_probs = {}
    inv_sum = 0.0
    for col, odds in latest_win.items():
        try:
            h_num = int(float(str(col).strip()))
            val = pd.to_numeric(odds, errors="coerce")
            if pd.notna(val) and val > 0 and np.isfinite(val):
                win_probs[h_num] = 1.0 / val
                inv_sum += 1.0 / val
        except (ValueError, TypeError):
            continue

    if inv_sum == 0:
        return pd.DataFrame()
    for h in win_probs:
        win_probs[h] /= inv_sum

    latest_qin = qin_df.iloc[-1]
    actual_qin = {}
    for comb_col, odds in latest_qin.items():
        val = pd.to_numeric(odds, errors="coerce")
        if pd.notna(val) and val > 0 and np.isfinite(val):
            nums = re.findall(r"\d+", str(comb_col))
            if len(nums) == 2:
                n1, n2 = int(nums[0]), int(nums[1])
                key = tuple(sorted([n1, n2]))
                actual_qin[key] = float(val)

    results = []
    horses = sorted(win_probs.keys())
    for h1, h2 in itertools.combinations(horses, 2):
        p1, p2 = win_probs[h1], win_probs[h2]
        denom1 = sum(win_probs[h] ** gamma for h in horses if h != h1)
        denom2 = sum(win_probs[h] ** gamma for h in horses if h != h2)
        if denom1 <= 0 or denom2 <= 0:
            continue
        p_qin = p1 * (p2 ** gamma / denom1) + p2 * (p1 ** gamma / denom2)
        if p_qin <= 0:
            continue
        theo_odds = 1.0 / p_qin
        actual_odds = actual_qin.get((h1, h2))
        if actual_odds is not None:
            results.append(
                {
                    "組合": f"{h1}-{h2}",
                    "實時Q": actual_odds,
                    "理論Q": round(theo_odds, 1),
                    "Value": round(actual_odds / theo_odds, 2),
                }
            )

    full_df = pd.DataFrame(
        results, columns=["組合", "實時Q", "理論Q", "Value"]
    )
    if full_df.empty:
        return full_df

    if (
        qin_rank_df is not None
        and not qin_rank_df.empty
        and "組合" in qin_rank_df.columns
    ):
        rank_cols = ["組合", "排名", "最初排名", "上一次排名"]
        available = [c for c in rank_cols if c in qin_rank_df.columns]
        plus_clean = qin_rank_df[available].copy()

        def normalize_comb(comb_str):
            nums = re.findall(r"\d+", str(comb_str))
            if len(nums) == 2:
                n1, n2 = sorted([int(nums[0]), int(nums[1])])
                return f"{n1}-{n2}"
            return comb_str

        plus_clean["組合"] = plus_clean["組合"].apply(normalize_comb)
        full_df = pd.merge(full_df, plus_clean, on="組合", how="left")

    for col in ["排名", "最初排名", "上一次排名"]:
        if col not in full_df.columns:
            full_df[col] = ""

    full_df = full_df[
        [
            "組合",
            "排名",
            "最初排名",
            "上一次排名",
            "實時Q",
            "理論Q",
            "Value",
        ]
    ]
    full_df = full_df[
        pd.to_numeric(full_df["實時Q"], errors="coerce") < 100
    ]
    return full_df


def filter_overheated(
    df: pd.DataFrame, threshold: float = 0.9
) -> pd.DataFrame:
    """篩選 Value < threshold 的過熱組合。"""
    if df is None or df.empty:
        return pd.DataFrame()
    return df[
        pd.to_numeric(df["Value"], errors="coerce") < threshold
    ].copy()
