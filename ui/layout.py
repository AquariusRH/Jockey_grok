"""主畫面區塊編排。"""

from typing import Any, Dict, List
import streamlit as st

from config import DEFAULT_METHOD_LIST, TIME_DELAY, HENERY_GAMMA
from core.time_utils import (
    format_countdown,
    format_last_update,
    seconds_until_post,
    get_hk_now,
)
from processing.smart_score import (
    calculate_smart_score,
    calculate_money_flow_only,
)
from processing.henery_qin import compute_henery_qin
from processing.henery_tri import compute_henery_tri
from processing.tce_analysis import analyze_tce_investment
from charts.bubble import render_bubble
from charts.move_bar import render_move_bar
from charts.money_table import render_money_table
from charts.top_tables import render_top_tables, compute_top_table
from charts.henery_display import render_henery_qin, render_henery_tri
from charts.tce_display import render_tce_analysis
from services.prediction import (
    update_high_moneyflow_alerts,
    build_prediction_display,
)


def render_main_content(
    settings: Dict[str, Any],
    state: Dict[str, Any],
    race_no: int,
    methods: List[str],
    print_list: List[str],
    top_list: List[str],
) -> None:
    """根據 toggle 依序顯示各區塊。"""
    post_time = state.get("post_time_dict", {}).get(race_no)
    last_update = state.get("last_update")
    race_df = state.get("race_dataframes", {}).get(race_no)

    time_str = format_countdown(post_time)
    last_upd = format_last_update(last_update)
    secs = seconds_until_post(post_time)
    minutes = int(secs // 60) if secs is not None else -1
    status_icon = "🏁" if "已開跑" in time_str else "⏳"

    st.markdown(
        f"### {status_icon} {time_str} ｜ ⏱️ 最後同步時間：`{last_upd}`"
    )

    # 氣泡圖
    if settings.get("show_bubble"):
        render_bubble(
            race_no,
            print_list,
            state.get("overall_investment_dict", {}),
            state.get("diff_dict", {}),
            post_time,
        )

    # 移動長條圖（預設常開）
    if settings.get("show_move_bar"):
        render_move_bar(
            race_no,
            print_list,
            state.get("overall_investment_dict", {}),
            state.get("diff_dict", {}),
            state.get("odds_dict", {}),
            race_df,
            post_time,
        )

    # 資金異常警示
    if settings.get("show_moneyflow_alerts"):
        win_df = state.get("odds_dict", {}).get("WIN")
        if win_df is not None and not win_df.empty and race_df is not None:
            pred = calculate_smart_score(
                win_df,
                state.get("diff_dict", {}),
                race_df,
                state.get("jockey_ranking_df"),
                state.get("trainer_ranking_df"),
                methods,
            )
            if not pred.empty:
                state["high_moneyflow_alerts"] = update_high_moneyflow_alerts(
                    pred,
                    minutes,
                    time_str,
                    state.get(
                        "high_moneyflow_alerts",
                        __import__("pandas").DataFrame(
                            columns=[
                                "分鐘",
                                "時間",
                                "馬號",
                                "當刻賠率",
                                "moneyflow",
                            ]
                        ),
                    ),
                )
        with st.expander("🚨 異常大額資金流紀錄 (MoneyFlow > 500)", expanded=False):
            alerts = state.get("high_moneyflow_alerts")
            if alerts is None or alerts.empty:
                st.info("目前尚無大於 500 的資金流紀錄。")
            else:
                display = alerts.sort_values(by="分鐘", ascending=True).copy()
                display["moneyflow"] = display["moneyflow"].apply(
                    lambda x: f"{x:.1f}"
                )
                st.table(
                    display[["時間", "馬號", "當刻賠率", "moneyflow"]].style.hide(
                        axis="index"
                    )
                )

    # 綜合評分表
    if settings.get("show_prediction_table"):
        win_df = state.get("odds_dict", {}).get("WIN")
        if win_df is not None and not win_df.empty and race_df is not None:
            pred = calculate_smart_score(
                win_df,
                state.get("diff_dict", {}),
                race_df,
                state.get("jockey_ranking_df"),
                state.get("trainer_ranking_df"),
                methods,
            )
            display = build_prediction_display(pred)
            if not display.empty:
                st.markdown("### 🎯實時資金流綜合預測排名")
                st.table(display.style.hide(axis="index"))

    # Money Flow 表
    if settings.get("show_money_table"):
        win_df = state.get("odds_dict", {}).get("WIN")
        if win_df is not None and not win_df.empty and race_df is not None:
            money_df = calculate_money_flow_only(
                win_df,
                state.get("diff_dict", {}),
                race_df,
                methods,
            )
            render_money_table(race_no, money_df)

    # TCE
    if settings.get("show_tce"):
        tce_df = state.get("tce_investment_df")
        win_df = state.get("odds_dict", {}).get("WIN")
        result = analyze_tce_investment(
            tce_df, race_no, race_df=race_df, win_odds_df=win_df
        )
        st.markdown("### 三重彩 (TCE) 投注分析")
        render_tce_analysis(result, race_no)

    # 排名表
    if settings.get("show_top"):
        render_top_tables(
            top_list,
            state.get("odds_dict", {}),
            state.get("investment_dict", {}),
            TIME_DELAY,
            race_no,
            post_time,
            last_update,
        )

    # 單T 排名
    if settings.get("show_tri"):
        tri_odds = state.get("odds_dict", {}).get("TRI")
        tri_inv = state.get("investment_dict", {}).get("TRI")
        if tri_odds is not None and not tri_odds.empty:
            st.markdown("### 三重彩 (單T) 賠率排名")
            tables = compute_top_table(tri_odds, tri_inv, "TRI", TIME_DELAY)
            if tables["main_table"] is not None:
                st.write(
                    tables["main_table"].to_html(), unsafe_allow_html=True
                )
            if tables.get("notice_table") is not None:
                st.write(
                    tables["notice_table"].to_html(), unsafe_allow_html=True
                )

    # Henery QIN
    if settings.get("show_henery"):
        win_df = state.get("odds_dict", {}).get("WIN")
        qin_df = state.get("odds_dict", {}).get("QIN")
        qin_inv = state.get("investment_dict", {}).get("QIN")
        rank_df = None
        if (
            qin_df is not None
            and not qin_df.empty
            and qin_inv is not None
            and not qin_inv.empty
        ):
            tables = compute_top_table(qin_df, qin_inv, "QIN", TIME_DELAY)
            rank_df = tables.get("plus_df")
        result = compute_henery_qin(
            win_df, qin_df, gamma=HENERY_GAMMA, qin_rank_df=rank_df
        )
        hist = state.get("horse_count_history", {})
        render_henery_qin(
            result, race_no, win_df, post_time, last_update, hist
        )
        state["horse_count_history"] = hist

    # Henery TRI
    if settings.get("show_henery_tri"):
        win_df = state.get("odds_dict", {}).get("WIN")
        tri_df = state.get("odds_dict", {}).get("TRI")
        result = compute_henery_tri(win_df, tri_df, gamma=HENERY_GAMMA)
        render_henery_tri(result, post_time, last_update)
