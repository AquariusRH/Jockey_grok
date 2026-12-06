"""三重彩分析結果顯示。"""

from typing import Any, Dict, Optional
import numpy as np
import pandas as pd
import streamlit as st


def _fmt_amount(amount) -> str:
    if pd.isna(amount):
        return "-"
    return f"{float(amount) / 1000:,.2f}K"


def _fmt_diff(diff) -> str:
    if pd.isna(diff):
        return "-"
    return f"{float(diff) / 1000:+,.2f}K"


def _fmt_odds(odds) -> str:
    if pd.isna(odds):
        return "-"
    if np.isinf(odds):
        return "SCR"
    return f"{float(odds):.1f}"


def render_tce_analysis(
    analysis_result: Optional[Dict[str, Any]],
    race_no: int,
) -> None:
    """顯示 TCE 資金變化摘要表。"""
    if not analysis_result:
        st.warning("暫時沒有 TCE 投注資料。")
        return

    summary = analysis_result["horse_summary"]
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("最新總投注", _fmt_amount(analysis_result["latest_total"]))
    with col2:
        st.metric(
            "三分鐘資金變化",
            _fmt_diff(analysis_result["three_min_total_change"]),
        )
    with col3:
        st.metric(
            "一分鐘資金變化",
            _fmt_diff(analysis_result["one_min_total_change"]),
        )

    display = pd.DataFrame(
        {
            "馬號": summary["馬號"],
            "馬名": summary["馬名"],
            "獨贏賠率": summary["當刻獨贏賠率"].apply(_fmt_odds),
            "三分鐘前": summary["三分鐘資金變化"].apply(_fmt_diff),
            "一分鐘前": summary["一分鐘資金變化"].apply(_fmt_diff),
            "最新總投注": summary["最新總投注額"].apply(_fmt_amount),
        }
    )
    st.table(display)
