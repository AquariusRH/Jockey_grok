"""單T (TRI) Henery Model 計算。"""

from typing import Optional
import itertools
import re
import numpy as np
import pandas as pd


def compute_henery_tri(
    win_df: pd.DataFrame,
    tri_df: pd.DataFrame,
    gamma: float = 1.18,
    tri_rank_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """計算所有三人組合的理論 TRI、Value。"""
    if win_df is None or tri_df is None or win_df.empty or tri_df.empty:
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

    horses = sorted(win_probs.keys())

    latest_tri = tri_df.iloc[-1]
    actual_tri = {}
    for comb_col, odds in latest_tri.items():
        val = pd.to_numeric(odds, errors="coerce")
        if pd.notna(val) and val > 0 and np.isfinite(val):
            nums = re.findall(r"\d+", str(comb_col))
            if len(nums) == 3:
                n1, n2, n3 = sorted(
                    [int(nums[0]), int(nums[1]), int(nums[2])]
                )
                actual_tri[(n1, n2, n3)] = float(val)

    if not actual_tri:
        return pd.DataFrame()

    def ordered_prob(a, b, c):
        p_a = win_probs[a]
        remaining_after_a = [h for h in horses if h != a]
        denom_b = sum(win_probs[h] ** gamma for h in remaining_after_a)
        if denom_b <= 0:
            return 0.0
        p_b_given_a = (win_probs[b] ** gamma) / denom_b
        remaining_after_ab = [h for h in remaining_after_a if h != b]
        denom_c = sum(win_probs[h] ** gamma for h in remaining_after_ab)
        if denom_c <= 0:
            return 0.0
        p_c_given_ab = (win_probs[c] ** gamma) / denom_c
        return p_a * p_b_given_a * p_c_given_ab

    results = []
    for h1, h2, h3 in itertools.combinations(horses, 3):
        p_tri = 0.0
        for perm in itertools.permutations([h1, h2, h3]):
            p_tri += ordered_prob(perm[0], perm[1], perm[2])
        if p_tri <= 0:
            continue
        theo_odds = 1.0 / p_tri
        key = tuple(sorted([h1, h2, h3]))
        actual_odds = actual_tri.get(key)
        if actual_odds is not None:
            results.append(
                {
                    "組合": f"{h1}-{h2}-{h3}",
                    "實時TRI": actual_odds,
                    "理論TRI": round(theo_odds, 1),
                    "Value": round(actual_odds / theo_odds, 2),
                }
            )

    full_df = pd.DataFrame(
        results, columns=["組合", "實時TRI", "理論TRI", "Value"]
    )
    if full_df.empty:
        return full_df

    if (
        tri_rank_df is not None
        and not tri_rank_df.empty
        and "組合" in tri_rank_df.columns
    ):
        rank_cols = ["組合", "排名", "最初排名", "上一次排名"]
        available = [c for c in rank_cols if c in tri_rank_df.columns]
        plus_clean = tri_rank_df[available].copy()

        def normalize_tri(comb_str):
            nums = re.findall(r"\d+", str(comb_str))
            if len(nums) == 3:
                n1, n2, n3 = sorted(
                    [int(nums[0]), int(nums[1]), int(nums[2])]
                )
                return f"{n1}-{n2}-{n3}"
            return comb_str

        plus_clean["組合"] = plus_clean["組合"].apply(normalize_tri)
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
            "實時TRI",
            "理論TRI",
            "Value",
        ]
    ]
    full_df = full_df[
        pd.to_numeric(full_df["實時TRI"], errors="coerce") < 500
    ]
    return full_df
