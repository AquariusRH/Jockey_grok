"""綜合評分（即時與靜態版）。"""

from typing import List, Optional
import re
import numpy as np
import pandas as pd

from data.rankings import fetch_hkjc_jockey_ranking, fetch_hkjc_trainer_ranking


def parse_form_score(last6run_str: str) -> float:
    """將近績字串轉成 0–100 分數。"""
    if not last6run_str or last6run_str == "-":
        return 50.0

    ranks = []
    parts = re.split(r"[/ ]", str(last6run_str))
    for p in parts:
        p = p.strip()
        if p.isdigit():
            ranks.append(int(p))
        elif p in ("UR", "FE", "DISQ"):
            ranks.append(14)

    if not ranks:
        return 50.0

    ranks = ranks[:4]
    weights = [0.4, 0.3, 0.2, 0.1][: len(ranks)]
    weights = [w / sum(weights) for w in weights]
    weighted_rank = sum(r * w for r, w in zip(ranks, weights))

    bonus = 0
    if len(ranks) >= 2 and ranks[0] < ranks[1]:
        bonus += 5
    if ranks and ranks[0] <= 3:
        bonus += 5

    score = 100 - (weighted_rank - 1) * 7.5 + bonus
    return max(0.0, min(100.0, score))


def calculate_jockey_score(
    jockey_name: str, ranking_df: Optional[pd.DataFrame]
) -> float:
    """騎師評分。"""
    if ranking_df is None or ranking_df.empty:
        return 54.0
    target_name = str(jockey_name).strip()
    jockey_row = ranking_df[
        ranking_df["騎師"].str.contains(target_name, na=False, regex=False)
    ]
    if jockey_row.empty:
        return 52.0
    wins = jockey_row["勝"].iloc[0]
    runs = jockey_row["出賽"].iloc[0]
    if runs == 0:
        return 53.0
    win_rate = wins / runs
    bench_df = ranking_df[ranking_df["出賽"] > 10].copy()
    if not bench_df.empty:
        bench_df["wr"] = bench_df["勝"] / bench_df["出賽"]
        max_rate = bench_df["wr"].max()
    else:
        max_rate = 0.20
    max_rate = max(max_rate, 0.01)
    score = (win_rate / max_rate) * 100
    return round(min(max(score, 15), 100), 1)


def calculate_trainer_score(
    trainer_name: str, trainer_df: Optional[pd.DataFrame]
) -> float:
    """練馬師評分。"""
    if trainer_df is None or trainer_df.empty:
        return 54.0
    target_name = str(trainer_name).strip()
    row = trainer_df[
        trainer_df["練馬師"].str.contains(target_name, na=False, regex=False)
    ]
    if row.empty:
        return 52.0
    wins = row["勝"].iloc[0]
    runs = row["出賽"].iloc[0]
    if runs == 0:
        return 53.0
    win_rate = wins / runs
    bench_df = trainer_df[trainer_df["出賽"] > 10].copy()
    if not bench_df.empty:
        bench_df["wr"] = bench_df["勝"] / bench_df["出賽"]
        max_rate = bench_df["wr"].max()
    else:
        max_rate = 0.15
    max_rate = max(max_rate, 0.01)
    score = (win_rate / max_rate) * 100
    return round(min(max(score, 15), 100), 1)


def calculate_smart_score(
    win_odds_df: pd.DataFrame,
    diff_dict: dict,
    race_df: pd.DataFrame,
    jockey_df: Optional[pd.DataFrame],
    trainer_df: Optional[pd.DataFrame],
    methods: List[str],
) -> pd.DataFrame:
    """即時綜合評分（含資金流）。"""
    if win_odds_df is None or win_odds_df.empty:
        return pd.DataFrame()

    latest_odds = win_odds_df.tail(1).T
    latest_odds.columns = ["Odds"]

    total_money_flow = pd.DataFrame(
        0.0, index=latest_odds.index, columns=["MoneyFlow"]
    )
    total_overall_flow = pd.DataFrame(
        0.0, index=latest_odds.index, columns=["OverallMoneyFlow"]
    )
    for method in methods:
        if method in diff_dict and not diff_dict[method].empty:
            current_sum = diff_dict[method].tail(10).sum()
            all_sum = diff_dict[method].sum()
            total_money_flow["MoneyFlow"] = total_money_flow["MoneyFlow"].add(
                current_sum, fill_value=0
            )
            total_overall_flow["OverallMoneyFlow"] = total_overall_flow[
                "OverallMoneyFlow"
            ].add(all_sum, fill_value=0)

    df = pd.concat([latest_odds, total_money_flow, total_overall_flow], axis=1)
    if race_df is None or race_df.empty:
        return pd.DataFrame()

    static_df = race_df.copy()
    if static_df.index.name != "馬號":
        static_df = static_df.reset_index().set_index("馬號")

    try:
        df.index = df.index.astype(str)
        static_df.index = static_df.index.astype(str)
    except Exception:
        return pd.DataFrame()

    for col in ("近績", "評分", "排位"):
        if col not in static_df.columns:
            static_df[col] = 0

    static_df["FormScore"] = static_df["近績"].apply(parse_form_score)
    static_df["JockeyScore"] = static_df["騎師"].apply(
        lambda x: calculate_jockey_score(str(x).strip(), jockey_df)
    )
    static_df["TrainerScore"] = static_df["練馬師"].apply(
        lambda x: calculate_trainer_score(str(x).strip(), trainer_df)
    )
    static_df["排位_int"] = pd.to_numeric(
        static_df["排位"], errors="coerce"
    ).fillna(99)
    static_df["DrawScore"] = 100 - (static_df["排位_int"] - 1) * (100 / 13)
    static_df["Rating_int"] = pd.to_numeric(
        static_df["評分"], errors="coerce"
    ).fillna(0)
    max_rating = static_df["Rating_int"].replace(0, np.nan).max()
    if pd.isna(max_rating):
        static_df["RatingDiffScore"] = 50
    else:
        static_df["RatingDiffScore"] = (
            static_df["Rating_int"] / max_rating
        ) * 100

    static_df["TotalFormScore"] = (
        static_df["FormScore"] * 0.4
        + static_df["JockeyScore"] * 0.15
        + static_df["TrainerScore"] * 0.15
        + static_df["DrawScore"] * 0.2
        + static_df["RatingDiffScore"] * 0.1
    )

    keep_cols = [
        "馬名",
        "馬齡",
        "騎師",
        "排位",
        "練馬師",
        "TotalFormScore",
        "FormScore",
        "JockeyScore",
        "TrainerScore",
        "DrawScore",
        "RatingDiffScore",
    ]
    available = [c for c in keep_cols if c in static_df.columns]
    df = df.join(static_df[available], how="left")
    df["顯示名稱"] = df.index.astype(str) + ". " + df.get(
        "馬名", pd.Series("未知", index=df.index)
    ).fillna("未知")
    df["TotalFormScore"] = df["TotalFormScore"].fillna(50)

    min_flow = df["MoneyFlow"].min()
    max_flow = df["MoneyFlow"].max()
    if max_flow != min_flow:
        df["MoneyScore"] = (
            (df["MoneyFlow"] - min_flow) / (max_flow - min_flow) * 100
        )
    else:
        df["MoneyScore"] = 50

    df["ValueScore"] = np.where(
        df["Odds"].replace(0, np.nan).isna(), 0, (1 / df["Odds"]) * 100
    )
    df["TotalScore"] = (
        df["TotalFormScore"] * 0.3
        + df["MoneyScore"] * 0.5
        + df["ValueScore"] * 0.2
    )
    df.loc[np.isinf(df["Odds"]), "TotalScore"] = 0
    return df.sort_values("TotalScore", ascending=False)


def calculate_smart_score_static(
    race_df: pd.DataFrame,
    jockey_df: Optional[pd.DataFrame] = None,
    trainer_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """賽前靜態評分。"""
    if race_df is None or race_df.empty:
        return pd.DataFrame()

    static_df = race_df.copy()
    if static_df.index.name != "馬號":
        static_df = static_df.reset_index().set_index("馬號")

    if jockey_df is None:
        jockey_df, _ = fetch_hkjc_jockey_ranking()
    if trainer_df is None:
        trainer_df, _ = fetch_hkjc_trainer_ranking()

    for col in ("近績", "評分", "排位", "騎師", "練馬師"):
        if col not in static_df.columns:
            static_df[col] = 0

    static_df["FormScore"] = static_df["近績"].apply(parse_form_score)
    static_df["JockeyScore"] = static_df["騎師"].apply(
        lambda x: calculate_jockey_score(str(x).strip(), jockey_df)
    )
    static_df["TrainerScore"] = static_df["練馬師"].apply(
        lambda x: calculate_trainer_score(str(x).strip(), trainer_df)
    )
    static_df["排位_int"] = pd.to_numeric(
        static_df["排位"], errors="coerce"
    ).fillna(99)
    static_df["DrawScore"] = 100 - (static_df["排位_int"] - 1) * (100 / 13)
    static_df["Rating_int"] = (
        pd.to_numeric(static_df["評分"], errors="coerce").fillna(0).astype(float)
    )
    max_rating = static_df["Rating_int"].max()
    if max_rating > 0:
        static_df["RatingDiffScore"] = (
            static_df["Rating_int"] / max_rating
        ) * 100
    else:
        static_df["RatingDiffScore"] = 0.0
    static_df["RatingDiffScore"] = (
        static_df["RatingDiffScore"]
        .replace([np.inf, -np.inf], 0)
        .fillna(0)
        .astype(int)
    )

    static_df["TotalScore"] = (
        static_df["FormScore"] * 0.40
        + static_df["JockeyScore"] * 0.15
        + static_df["TrainerScore"] * 0.15
        + static_df["DrawScore"] * 0.20
        + static_df["RatingDiffScore"] * 0.10
    )

    output_cols = [
        "馬名",
        "馬齡",
        "騎師",
        "排位",
        "練馬師",
        "FormScore",
        "JockeyScore",
        "TrainerScore",
        "DrawScore",
        "RatingDiffScore",
        "TotalScore",
    ]
    final_cols = [c for c in output_cols if c in static_df.columns]
    return static_df[final_cols].sort_values("TotalScore", ascending=False)


def calculate_money_flow_only(
    win_odds_df: pd.DataFrame,
    diff_dict: dict,
    race_df: pd.DataFrame,
    methods: List[str],
) -> pd.DataFrame:
    """只計算 MoneyFlow + 五階段賠率。"""
    if win_odds_df is None or win_odds_df.empty:
        return pd.DataFrame()

    odds_df = win_odds_df.copy().sort_index()
    latest_odds = odds_df.iloc[-1].rename("Odds")

    odds_columns = {
        "Odds": 0,
        "OneMinOdds": 4,
        "TwoMinOdds": 8,
        "ThreeMinOdds": 12,
        "FourMinOdds": 16,
    }
    odds_series = {}
    for column, rows_back in odds_columns.items():
        row_position = len(odds_df) - 1 - rows_back
        if row_position >= 0:
            odds_series[column] = odds_df.iloc[row_position].rename(column)
        else:
            odds_series[column] = pd.Series(
                np.nan, index=latest_odds.index, name=column
            )

    total_money_flow = pd.DataFrame(
        0.0, index=latest_odds.index, columns=["MoneyFlow"]
    )
    for method in methods:
        if method in diff_dict and not diff_dict[method].empty:
            current_sum = diff_dict[method].tail(10).sum()
            total_money_flow["MoneyFlow"] = total_money_flow["MoneyFlow"].add(
                current_sum, fill_value=0
            )

    df = pd.concat(
        [
            odds_series["Odds"],
            odds_series["OneMinOdds"],
            odds_series["TwoMinOdds"],
            odds_series["ThreeMinOdds"],
            odds_series["FourMinOdds"],
            total_money_flow,
        ],
        axis=1,
    )
    df = df[~df["Odds"].isin([np.inf, -np.inf])]
    df = df[pd.notna(df["Odds"])]
    if df.empty:
        return pd.DataFrame()

    if race_df is None or race_df.empty:
        return pd.DataFrame()

    static_df = race_df.copy()
    try:
        df.index = df.index.astype(str)
        if "馬號" in static_df.columns:
            static_df = static_df.set_index("馬號")
        elif static_df.index.name != "馬號":
            static_df = static_df.reset_index().set_index("馬號")
        static_df.index = static_df.index.astype(str)
    except Exception:
        return pd.DataFrame()

    basic_cols = ["馬名", "馬齡", "排位", "騎師", "練馬師"]
    available = [c for c in basic_cols if c in static_df.columns]
    df = df.join(static_df[available], how="left")

    if (df["MoneyFlow"] == 0).all():
        df = df.sort_values("Odds", ascending=True)
    else:
        df = df.sort_values("MoneyFlow", ascending=False)
    return df
