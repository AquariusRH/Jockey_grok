"""
Streamlit 入口。
只負責：初始化 → 側邊欄 → 載入靜態資料 → 監控迴圈或賽前模式。
"""

import sys
from pathlib import Path

# 確保套件根目錄在 path 中（Streamlit Cloud / 本機皆可用）
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import time
import streamlit as st

from config import DEFAULT_METHOD_LIST, TIME_DELAY
from core.state import init_session_state, ensure_method_frames
from data.race_card import fetch_race_card, fetch_race_card_oversea
from data.post_times import fetch_post_times
from data.rankings import fetch_hkjc_jockey_ranking, fetch_hkjc_trainer_ranking
from services.monitor import run_one_monitor_cycle
from ui.sidebar import render_sidebar
from ui.race_info import render_race_header, render_race_card_expander
from ui.layout import render_main_content
from processing.smart_score import calculate_smart_score_static


def main() -> None:
    st.set_page_config(page_title="Jockey Race", layout="wide")
    st.title("🏇 Jockey Race 賽馬預測")

    init_session_state()
    settings = render_sidebar()

    date_str = str(settings["date"])
    venue = settings["venue"]
    race_no = settings["race_no"]
    methods = list(DEFAULT_METHOD_LIST)

    ensure_method_frames(methods)

    # ---- 靜態資料載入（只做一次）----
    if not st.session_state.api_called:
        with st.spinner("載入賽事資料中..."):
            if venue in ("ST", "HV"):
                race_card_data = fetch_race_card(date_str, venue)
            else:
                race_card_data = fetch_race_card_oversea(
                    settings["date"], venue, race_no
                )
            post_time_dict = fetch_post_times(date_str, venue)

            if race_card_data:
                st.session_state.race_dataframes = {
                    k: v["df"] for k, v in race_card_data.items()
                }
                st.session_state.post_time_dict = {
                    k: post_time_dict.get(k) or v.get("post_time")
                    for k, v in race_card_data.items()
                }
            else:
                st.session_state.post_time_dict = post_time_dict

            # 預載騎師 / 練馬師排名
            j_df, _ = fetch_hkjc_jockey_ranking()
            t_df, _ = fetch_hkjc_trainer_ranking()
            if j_df is not None:
                st.session_state.jockey_ranking_df = j_df
            if t_df is not None:
                st.session_state.trainer_ranking_df = t_df

            st.session_state.api_called = True

    # ---- 顯示賽事資訊 ----
    race_df = st.session_state.race_dataframes.get(race_no)
    post_time = st.session_state.post_time_dict.get(race_no)

    if race_df is not None:
        render_race_header(venue, race_no, post_time)
        horse_count = render_race_card_expander(race_df, race_no)
    else:
        st.warning("找不到此場次資料，請確認日期與場地。")
        horse_count = 12

    if horse_count < 7:
        print_list = ["WIN&QIN", "PLA"]
        top_list = ["QIN"]
    else:
        print_list = ["WIN&QIN", "PLA&QPL"]
        top_list = ["QIN", "QPL"]

    placeholder = st.empty()

    if settings["monitoring_on"]:
        # 即時監控：抓一次 → 顯示 → 等待 → rerun（可被 toggle 中斷）
        success = run_one_monitor_cycle(
            date=date_str,
            venue=venue,
            race_no=race_no,
            methods=methods,
            state=st.session_state,
            show_tce=settings.get("show_tce", False),
            save_db=settings.get("save_db", False),
        )

        with placeholder.container():
            if not success:
                st.warning("暫無法取得最新賠率，稍後重試...")
            render_main_content(
                settings=settings,
                state=st.session_state,
                race_no=race_no,
                methods=methods,
                print_list=print_list,
                top_list=top_list,
            )

        time.sleep(TIME_DELAY)
        st.rerun()
    else:
        # 賽前靜態模式
        st.markdown("### 🔍 賽前靜態預測分析")
        st.info(
            "由於缺乏實時賠率和資金流數據，本分析完全基於馬匹、騎師和場地等靜態資訊。"
        )
        if race_df is not None and not race_df.empty:
            static_df = calculate_smart_score_static(
                race_df,
                st.session_state.get("jockey_ranking_df"),
                st.session_state.get("trainer_ranking_df"),
            )
            if not static_df.empty:
                display = static_df.copy()
                rename_map = {
                    "FormScore": "近績狀態分",
                    "JockeyScore": "騎師分",
                    "TrainerScore": "練馬師分",
                    "DrawScore": "檔位優勢分",
                    "RatingDiffScore": "評分負擔分",
                    "TotalScore": "🏆 靜態預測分",
                }
                display = display.rename(columns=rename_map)
                for col in [
                    "近績狀態分",
                    "騎師分",
                    "練馬師分",
                    "檔位優勢分",
                    "評分負擔分",
                ]:
                    if col in display.columns:
                        display[col] = display[col].astype(int)
                if "🏆 靜態預測分" in display.columns:
                    display["🏆 靜態預測分"] = display["🏆 靜態預測分"].apply(
                        lambda x: f"{x:.1f}"
                    )
                st.dataframe(display, width="stretch")
            else:
                st.warning("無法計算靜態評分。")
        else:
            st.warning("請先選擇有效的日期與場次。")


if __name__ == "__main__":
    main()
