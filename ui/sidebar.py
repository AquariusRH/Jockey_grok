"""側邊欄設定面板。"""

from typing import Any, Dict
from datetime import datetime, timezone, timedelta
import streamlit as st
import numpy as np

from core.state import reset_race_data
from core.time_utils import HK_TZ


def render_sidebar() -> Dict[str, Any]:
    """繪製 sidebar，回傳所有設定值。"""
    with st.sidebar:
        st.header("設定")
        date_val = st.date_input(
            "日期:",
            value=datetime.now(HK_TZ).date(),
        )
        venue = st.selectbox(
            "場地:", ["ST", "HV", "S1", "S2", "S3", "S4", "S5"]
        )
        race_no = st.selectbox("場次:", np.arange(1, 12))

        st.markdown("---")
        st.subheader("監控選項")
        monitoring_on = st.toggle("啟動即時監控", value=False)

        if st.button("重置所有數據"):
            reset_race_data()
            st.rerun()

        show_bubble = st.toggle("📍 顯示氣泡圖", key="show_bubble", value=False)
        show_bar = st.toggle("📊 顯示長條圖", key="show_bar", value=False)
        show_move_bar = st.toggle(
            "📊 顯示移動長條圖", key="show_move_bar", value=True
        )
        show_money_table = st.toggle(
            "💰顯示資金表格", key="show_money_table", value=True
        )
        show_moneyflow_alerts = st.toggle(
            "🚨顯示資金異常表格", key="show_moneyflow_alerts", value=True
        )
        show_prediction_table = st.toggle(
            "🎯顯示綜合評分表格", key="show_prediction_table", value=False
        )
        show_top = st.toggle(
            "🏆 顯示連贏(QIN)賠率排名", key="show_top", value=True
        )
        show_henery = st.toggle(
            "🚀 顯示Henery Model 預測", key="show_henery", value=True
        )
        save_db = st.toggle("📜儲存database", key="save_db", value=False)
        show_qin_heat = st.toggle(
            "🎯顯示連贏熱力圖", key="show_qin_overall_heat_table", value=False
        )
        show_tri = st.toggle(
            "🎯 顯示單T (TRI) 排名", key="show_tri", value=False
        )
        show_tce = st.toggle(
            "🎯 顯示三重彩 (TCE) 排名", key="show_tce", value=False
        )
        show_henery_tri = st.toggle(
            "🚀 顯示單T Henery Model", key="show_henery_tri", value=False
        )

    return {
        "date": date_val,
        "venue": venue,
        "race_no": int(race_no),
        "monitoring_on": monitoring_on,
        "show_bubble": show_bubble,
        "show_bar": show_bar,
        "show_move_bar": show_move_bar,
        "show_money_table": show_money_table,
        "show_moneyflow_alerts": show_moneyflow_alerts,
        "show_prediction_table": show_prediction_table,
        "show_top": show_top,
        "show_henery": show_henery,
        "save_db": save_db,
        "show_qin_overall_heat_table": show_qin_heat,
        "show_tri": show_tri,
        "show_tce": show_tce,
        "show_henery_tri": show_henery_tri,
    }
