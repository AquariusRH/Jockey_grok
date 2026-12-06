"""Streamlit session_state 集中管理。"""

from typing import Any, Dict, List
import pandas as pd
import streamlit as st

from config import DEFAULT_METHOD_LIST, MAX_HISTORY_ROWS


DEFAULTS: Dict[str, Any] = {
    "monitoring": False,
    "api_called": False,
    "odds_dict": {},
    "investment_dict": {},
    "overall_investment_dict": {},
    "diff_dict": {},
    "race_dataframes": {},
    "post_time_dict": {},
    "last_update": None,
    "last_db_save": 0.0,
    "high_moneyflow_alerts": pd.DataFrame(
        columns=["分鐘", "時間", "馬號", "當刻賠率", "moneyflow"]
    ),
    "tce_investment_df": pd.DataFrame(),
    "horse_count_history": {},
    "jockey_ranking_df": pd.DataFrame(),
    "trainer_ranking_df": pd.DataFrame(),
}


def init_session_state() -> None:
    """初始化所有預設 session_state 鍵值。"""
    for key, value in DEFAULTS.items():
        if key not in st.session_state:
            if isinstance(value, dict):
                st.session_state[key] = value.copy()
            elif isinstance(value, pd.DataFrame):
                st.session_state[key] = value.copy()
            else:
                st.session_state[key] = value


def ensure_method_frames(methods=None) -> None:
    """確保每個 method 在各 dict 都有對應 DataFrame。"""
    if methods is None:
        methods = DEFAULT_METHOD_LIST
    for method in methods:
        for store in (
            "odds_dict",
            "investment_dict",
            "overall_investment_dict",
            "diff_dict",
        ):
            st.session_state[store].setdefault(method, pd.DataFrame())
    st.session_state.overall_investment_dict.setdefault("overall", pd.DataFrame())
    st.session_state.diff_dict.setdefault("overall", pd.DataFrame())


def trim_history(df: pd.DataFrame, max_rows: int = MAX_HISTORY_ROWS) -> pd.DataFrame:
    """裁切 DataFrame 只保留最近 max_rows 筆。"""
    if df is None or df.empty:
        return df if df is not None else pd.DataFrame()
    if len(df) > max_rows:
        return df.iloc[-max_rows:].copy()
    return df


def reset_race_data(keep_keys=None) -> None:
    """重置與單場監控相關的狀態（保留 UI toggle）。"""
    if keep_keys is None:
        keep_keys = [
            "show_bubble",
            "show_bar",
            "show_move_bar",
            "show_top",
            "show_henery",
            "show_money_table",
            "show_moneyflow_alerts",
            "show_prediction_table",
            "show_tri",
            "show_tce",
            "show_henery_tri",
            "show_qin_overall_heat_table",
            "save_db",
        ]
    for key in list(st.session_state.keys()):
        if key not in keep_keys:
            del st.session_state[key]
    init_session_state()
    ensure_method_frames()
