"""賠率排名表。"""

from typing import Any, Dict, List
import pandas as pd
import streamlit as st

from core.time_utils import format_countdown, format_last_update


def highlight_change(val):
    color = "limegreen" if "+" in str(val) else "crimson" if "-" in str(val) else ""
    return f"color: {color}"


def compute_top_table(
    method_odds_df: pd.DataFrame,
    method_investment_df: pd.DataFrame,
    method: str,
    time_delay: int = 10,
) -> Dict[str, Any]:
    """計算排名表。"""
    result = {
        "main_table": None,
        "plus_table": None,
        "plus_df": None,
        "notice_table": None,
    }
    if (
        method_odds_df is None
        or method_odds_df.empty
        or method_investment_df is None
        or method_investment_df.empty
    ):
        return result

    one_min_no = int(60 / time_delay + 1)
    third_min_no = int((one_min_no - 1) * 3 + 1)

    first_row_odds = method_odds_df.iloc[0]
    last_row_odds = method_odds_df.iloc[-1]
    second_idx = max(-len(method_odds_df), -one_min_no)
    second_row_odds = method_odds_df.iloc[second_idx]

    last_df = last_row_odds.to_frame(name="Odds").reset_index()
    last_df.columns = ["Combination", "Odds"]
    first_df = first_row_odds.to_frame(name="Odds").reset_index()
    first_df.columns = ["Combination", "Odds"]
    second_df = second_row_odds.to_frame(name="Odds").reset_index()
    second_df.columns = ["Combination", "Odds"]

    first_df["Initial_Rank"] = first_df["Odds"].rank(method="min").astype(int)
    last_df["Current_Rank"] = last_df["Odds"].rank(method="min").astype(int)
    last_df["Initial_Rank"] = first_df["Initial_Rank"].values
    last_df["Initial_Odds"] = first_df["Odds"].values
    second_df["Previous_Rank"] = second_df["Odds"].rank(method="min").astype(int)
    last_df["Previous_Rank"] = second_df["Previous_Rank"].values

    last_df["Change_of_Rank"] = last_df["Initial_Rank"] - last_df["Current_Rank"]
    last_df["Change_of_Rank"] = last_df["Change_of_Rank"].apply(
        lambda x: f"+{x}" if x > 0 else (str(x) if x < 0 else "0")
    )
    last_df["Initial_Rank"] = last_df.apply(
        lambda row: f"{row['Initial_Rank']}({row['Change_of_Rank']})", axis=1
    )
    last_df["Change_of_Previous_Rank"] = (
        last_df["Previous_Rank"] - last_df["Current_Rank"]
    )
    last_df["Change_of_Previous_Rank"] = last_df["Change_of_Previous_Rank"].apply(
        lambda x: f"+{x}" if x > 0 else (str(x) if x < 0 else "0")
    )
    last_df["Previous_Rank"] = last_df.apply(
        lambda row: f"{row['Previous_Rank']}({row['Change_of_Previous_Rank']})",
        axis=1,
    )

    final_df = last_df[
        [
            "Combination",
            "Odds",
            "Initial_Odds",
            "Current_Rank",
            "Initial_Rank",
            "Previous_Rank",
        ]
    ].copy()
    final_df.loc[:, "Odds"] = final_df["Odds"].round(1)
    final_df.loc[:, "Initial_Odds"] = final_df["Initial_Odds"].round(1)

    first_inv = method_investment_df.iloc[0].to_frame(name="Investment").reset_index()
    first_inv.columns = ["Combination", "Investment"]
    last_inv = method_investment_df.iloc[-1].to_frame(name="Investment").reset_index()
    last_inv.columns = ["Combination", "Investment"]
    second_inv_idx = max(-len(method_investment_df), -one_min_no)
    second_inv = (
        method_investment_df.iloc[second_inv_idx]
        .to_frame(name="Investment")
        .reset_index()
    )
    second_inv.columns = ["Combination", "Investment"]
    third_inv_idx = max(-len(method_investment_df), -third_min_no)
    third_inv = (
        method_investment_df.iloc[third_inv_idx]
        .to_frame(name="Investment")
        .reset_index()
    )
    third_inv.columns = ["Combination", "Investment"]

    last_inv["Investment_Change"] = (
        last_inv["Investment"] - first_inv["Investment"].values
    )
    last_inv["Investment_Change"] = last_inv["Investment_Change"].apply(
        lambda x: x if x > 0 else 0
    )
    second_inv["Previous_Investment_Change"] = (
        last_inv["Investment"] - second_inv["Investment"].values
    )
    second_inv["Previous_Investment_Change"] = second_inv[
        "Previous_Investment_Change"
    ].apply(lambda x: x if x > 0 else 0)
    third_inv["Previous_Investment_Change"] = (
        last_inv["Investment"] - third_inv["Investment"].values
    )
    third_inv["Previous_Investment_Change"] = third_inv[
        "Previous_Investment_Change"
    ].apply(lambda x: x if x > 0 else 0)

    final_df = final_df.sort_values(by="Odds")
    final_df = final_df.merge(
        last_inv[["Combination", "Investment_Change", "Investment"]],
        on="Combination",
        how="left",
    )
    final_df = final_df.merge(
        second_inv[["Combination", "Previous_Investment_Change"]],
        on="Combination",
        how="left",
    )
    final_df = final_df.merge(
        third_inv[["Combination", "Previous_Investment_Change"]],
        on="Combination",
        how="left",
        suffixes=("", "_3"),
    )
    # 統一欄位名
    if "Previous_Investment_Change_3" in final_df.columns:
        final_df = final_df.rename(
            columns={
                "Previous_Investment_Change": "一分鐘投注",
                "Previous_Investment_Change_3": "三分鐘投注",
            }
        )
    else:
        final_df = final_df.rename(
            columns={"Previous_Investment_Change": "一分鐘投注"}
        )
        final_df["三分鐘投注"] = 0

    if method in ("WIN", "PLA"):
        final_df.columns = [
            "馬匹",
            "賠率",
            "最初賠率",
            "排名",
            "最初排名",
            "上一次排名",
            "投注變化",
            "投注",
            "一分鐘投注",
            "三分鐘投注",
        ]
        target_df = final_df
        rows_with_plus = target_df[
            target_df["最初排名"].astype(str).str.contains(r"\+")
            | target_df["上一次排名"].astype(str).str.contains(r"\+")
        ][["馬匹", "賠率", "最初排名", "上一次排名"]]
        styled = (
            final_df.style.format(
                {
                    "賠率": "{:.1f}",
                    "最初賠率": "{:.1f}",
                    "投注變化": "{:.2f}k",
                    "投注": "{:.2f}k",
                    "一分鐘投注": "{:.2f}k",
                    "三分鐘投注": "{:.2f}k",
                }
            )
            .map(highlight_change, subset=["最初排名", "上一次排名"])
            .bar(
                subset=["投注變化", "一分鐘投注", "三分鐘投注"],
                color="rgba(173, 216, 230, 0.5)",
            )
            .hide(axis="index")
        )
        result["main_table"] = styled
        result["plus_table"] = (
            rows_with_plus.style.format({"賠率": "{:.1f}"})
            .map(highlight_change, subset=["最初排名", "上一次排名"])
            .hide(axis="index")
        )
        result["plus_df"] = target_df
    else:
        final_df.columns = [
            "組合",
            "賠率",
            "最初賠率",
            "排名",
            "最初排名",
            "上一次排名",
            "投注變化",
            "投注",
            "一分鐘投注",
            "三分鐘投注",
        ]
        target_df = final_df.head(15)
        target_special = final_df.head(50)
        rows_with_plus = target_special[
            target_special["最初排名"].astype(str).str.contains(r"\+")
            | target_special["上一次排名"].astype(str).str.contains(r"\+")
        ][["組合", "賠率", "最初排名", "上一次排名", "一分鐘投注", "三分鐘投注"]]

        styled = (
            target_df.style.format(
                {
                    "賠率": "{:.1f}",
                    "最初賠率": "{:.1f}",
                    "投注變化": "{:.2f}k",
                    "投注": "{:.2f}k",
                    "一分鐘投注": "{:.2f}k",
                    "三分鐘投注": "{:.2f}k",
                }
            )
            .map(highlight_change, subset=["最初排名", "上一次排名"])
            .bar(
                subset=["投注變化", "一分鐘投注", "三分鐘投注"],
                color="rgba(173, 216, 230, 0.5)",
            )
            .hide(axis="index")
        )
        result["main_table"] = styled
        result["plus_table"] = (
            rows_with_plus.style.format(
                {
                    "賠率": "{:.1f}",
                    "一分鐘投注": "{:.2f}k",
                    "三分鐘投注": "{:.2f}k",
                }
            )
            .bar(
                subset=["一分鐘投注", "三分鐘投注"],
                color="rgba(173, 216, 230, 0.5)",
            )
            .map(highlight_change, subset=["最初排名", "上一次排名"])
            .hide(axis="index")
        )
        result["plus_df"] = final_df

        notice_df = None
        if method == "QIN":
            notice_df = final_df[
                (final_df["一分鐘投注"] >= 100) | (final_df["三分鐘投注"] >= 300)
            ][["組合", "賠率", "一分鐘投注", "三分鐘投注"]]
        elif method == "QPL":
            notice_df = final_df[
                (final_df["一分鐘投注"] >= 200) | (final_df["三分鐘投注"] >= 600)
            ][["組合", "賠率", "一分鐘投注", "三分鐘投注"]]
        elif method == "FCT":
            notice_df = final_df[
                (final_df["一分鐘投注"] >= 10) | (final_df["三分鐘投注"] >= 30)
            ][["組合", "賠率", "一分鐘投注", "三分鐘投注"]]
        elif method in ("TRI", "FF"):
            notice_df = final_df[
                (final_df["一分鐘投注"] >= 5) | (final_df["三分鐘投注"] >= 15)
            ][["組合", "賠率", "一分鐘投注", "三分鐘投注"]]

        if notice_df is not None and not notice_df.empty:
            result["notice_table"] = (
                notice_df.style.format(
                    {
                        "賠率": "{:.1f}",
                        "一分鐘投注": "{:.2f}k",
                        "三分鐘投注": "{:.2f}k",
                    }
                )
                .bar(
                    subset=["一分鐘投注", "三分鐘投注"],
                    color="rgba(173, 216, 230, 0.5)",
                )
                .hide(axis="index")
            )

    return result


def render_top_tables(
    methods: List[str],
    odds_dict: dict,
    investment_dict: dict,
    time_delay: int,
    race_no: int,
    post_time,
    last_update,
) -> None:
    """顯示連贏 / 位置Q 等排名區塊。"""
    for method in methods:
        if method == "QIN":
            st.markdown("### 連贏賠率排名")
        elif method == "QPL":
            st.markdown("### 位置Q賠率排名")
        elif method == "TRI":
            st.markdown("### 單T 賠率排名")
        else:
            st.markdown(f"### {method} 賠率排名")

        time_str = format_countdown(post_time)
        last_upd = format_last_update(last_update)
        st.markdown(f"#### {time_str} ｜ 📟 數據最後同步: `{last_upd}`")

        odds_df = odds_dict.get(method)
        inv_df = investment_dict.get(method)
        tables = compute_top_table(odds_df, inv_df, method, time_delay)
        if tables["main_table"] is not None:
            st.write(tables["main_table"].to_html(), unsafe_allow_html=True)
        if tables["plus_table"] is not None or tables["notice_table"] is not None:
            col1, col2 = st.columns(2)
            with col1:
                if tables["plus_table"] is not None:
                    st.write(
                        tables["plus_table"].to_html(), unsafe_allow_html=True
                    )
            with col2:
                if tables["notice_table"] is not None:
                    st.write(
                        tables["notice_table"].to_html(), unsafe_allow_html=True
                    )
