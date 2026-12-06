"""Money Flow 專用表。"""

import numpy as np
import pandas as pd
import streamlit as st


def _format_odds(value) -> str:
    if pd.isna(value):
        return "--"
    try:
        value = float(value)
        if np.isinf(value):
            return "SCR"
        return f"{value:.1f}"
    except (TypeError, ValueError):
        return "--"


def _get_odds_arrow(newer, older) -> str:
    try:
        newer = float(newer)
        older = float(older)
        if not np.isfinite(newer) or not np.isfinite(older):
            return "--"
        if newer < older:
            return "↓"
        if newer > older:
            return "↑"
        return "→"
    except (TypeError, ValueError):
        return "--"


def render_money_table(
    race_no: int,
    money_df: pd.DataFrame,
    title: str = "💰 Money Flow 專用表",
) -> None:
    """顯示近期資金流與賠率變化表格。"""
    if money_df is None or money_df.empty:
        st.warning(f"第 {race_no} 場目前沒有 Money Flow 資料")
        return

    def format_odds_change(row):
        odds_values = [
            row.get("Odds"),
            row.get("OneMinOdds"),
            row.get("TwoMinOdds"),
            row.get("ThreeMinOdds"),
            row.get("FourMinOdds"),
        ]
        if pd.isna(odds_values[0]):
            return "--"
        parts = [_format_odds(odds_values[0])]
        for i in range(1, 5):
            current = odds_values[i]
            if pd.isna(current):
                parts.append("--")
            else:
                arrow = _get_odds_arrow(odds_values[i - 1], current)
                parts.append(f"{_format_odds(current)} {arrow}")
        return " - ".join(parts)

    display = money_df.copy()
    display["賠率變化"] = display.apply(format_odds_change, axis=1)
    cols = ["馬名", "馬齡", "排位", "騎師", "練馬師", "賠率變化", "MoneyFlow"]
    available = [c for c in cols if c in display.columns]
    display = display[available].copy()
    display = display.rename(
        columns={"賠率變化": "當前賠率", "MoneyFlow": "近期資金流"}
    )
    if "近期資金流" in display.columns:
        display["近期資金流"] = display["近期資金流"].apply(
            lambda x: f"{x:.1f}k" if pd.notna(x) else "--"
        )

    st.markdown(f"### {title}")
    st.table(display.style.hide(axis="index"))
