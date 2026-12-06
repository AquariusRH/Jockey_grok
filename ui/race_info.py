"""賽事基本資訊與排位表。"""

from typing import Any, Optional
import pandas as pd
import streamlit as st


def render_race_header(
    venue: str,
    race_no: int,
    post_time: Optional[Any],
) -> None:
    """顯示場地、場次、開跑時間。"""
    pt_str = post_time.strftime("%H:%M") if post_time else "--:--"
    st.info(f"📍 {venue} 第 {race_no} 場 | 🕒 開跑: {pt_str}")


def render_race_card_expander(
    race_df: pd.DataFrame,
    race_no: int,
) -> int:
    """顯示排位表，並回傳實際參賽馬數。"""
    raw_count = len(race_df) if race_df is not None else 12
    with st.expander("查看排位表", expanded=False):
        if race_df is not None and not race_df.empty:
            st.dataframe(race_df, width="stretch")
        horse_count = st.number_input(
            "實際參賽馬匹數量",
            min_value=1,
            max_value=30,
            value=int(raw_count),
            step=1,
            key=f"horse_count_input_{race_no}",
        )
    return int(horse_count)
