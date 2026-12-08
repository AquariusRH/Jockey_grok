"""
Streamlit 入口。
- 靜態區（sidebar / 排位表）不重跑
- 監控區用 st.fragment(run_every=...) 局部自動取數、追加歷史、重繪
- 只有「換日期/場地/場次」或按重置時才清空時序資料
"""

import sys
from pathlib import Path
from datetime import timedelta

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from config import DEFAULT_METHOD_LIST, TIME_DELAY
from core.state import (
    init_session_state,
    ensure_method_frames,
    clear_time_series_data,
)
from data.race_card import fetch_race_card, fetch_race_card_oversea
from data.post_times import fetch_post_times
from data.rankings import fetch_hkjc_jockey_ranking, fetch_hkjc_trainer_ranking
from services.monitor import run_one_monitor_cycle
from processing.odds_store import history_len
from ui.sidebar import render_sidebar
from ui.race_info import render_race_header, render_race_card_expander
from ui.layout import render_main_content
from processing.smart_score import calculate_smart_score_static


def _load_static_data(date_str: str, venue: str, race_no: int, date_val) -> None:
    """載入排位表、開跑時間、騎師/練馬師排名（不動時序歷史）。"""
    if venue in ("ST", "HV"):
        race_card_data = fetch_race_card(date_str, venue)
    else:
        race_card_data = fetch_race_card_oversea(date_val, venue, race_no)

    post_time_dict = fetch_post_times(date_str, venue)

    if race_card_data:
        st.session_state.race_dataframes = {
            k: v["df"] for k, v in race_card_data.items()
        }
        merged = {}
        for k, v in race_card_data.items():
            merged[k] = post_time_dict.get(k) or v.get("post_time")
        for k, v in post_time_dict.items():
            if k not in merged:
                merged[k] = v
        st.session_state.post_time_dict = merged
    else:
        st.session_state.race_dataframes = {}
        st.session_state.post_time_dict = post_time_dict

    j_df, _ = fetch_hkjc_jockey_ranking()
    t_df, _ = fetch_hkjc_trainer_ranking()
    if j_df is not None:
        st.session_state.jockey_ranking_df = j_df
    if t_df is not None:
        st.session_state.trainer_ranking_df = t_df


@st.fragment(run_every=timedelta(seconds=TIME_DELAY))
def monitoring_fragment(
    date_str: str,
    venue: str,
    race_no: int,
    methods: list,
    settings: dict,
    print_list: list,
    top_list: list,
) -> None:
    """
    只重跑這個 fragment：取數 → 追加歷史 → 顯示。
    不會清空 odds_dict / investment_dict。
    """
    success = run_one_monitor_cycle(
        date=date_str,
        venue=venue,
        race_no=race_no,
        methods=methods,
        state=st.session_state,
        show_tce=settings.get("show_tce", False),
        save_db=settings.get("save_db", False),
    )

    n = history_len(st.session_state.get("odds_dict", {}), "WIN")
    last = st.session_state.get("last_update")
    last_str = last.strftime("%H:%M:%S") if last is not None else "—"

    if success:
        st.caption(
            f"🟢 已累積 **{n}** 筆歷史｜最後更新 `{last_str}`"
            f"｜每 {TIME_DELAY} 秒追加一筆（不會重置）"
        )
    else:
        st.warning(
            f"暫無法取得最新賠率（目前歷史仍有 {n} 筆，不會被清空），下一輪重試..."
        )

    render_main_content(
        settings=settings,
        state=st.session_state,
        race_no=race_no,
        methods=methods,
        print_list=print_list,
        top_list=top_list,
    )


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

    # ---- 靜態資料：只在日期/場地變時重載 ----
    static_key = f"{date_str}_{venue}"
    if st.session_state.get("_static_key") != static_key:
        st.session_state.api_called = False
        st.session_state._static_key = static_key

    if not st.session_state.api_called:
        with st.spinner("載入賽事資料中..."):
            _load_static_data(date_str, venue, race_no, settings["date"])
            st.session_state.api_called = True

    # ---- 時序資料：只有換「日期+場地+場次」才清空 ----
    # 自動 refresh / fragment 重跑「不會」走這裡重置
    monitor_key = f"{date_str}_{venue}_{race_no}"
    if st.session_state.get("_monitor_key") != monitor_key:
        clear_time_series_data(methods)
        ensure_method_frames(methods)
        st.session_state._monitor_key = monitor_key

    race_df = st.session_state.race_dataframes.get(race_no)
    post_time = st.session_state.post_time_dict.get(race_no)

    if race_df is not None:
        render_race_header(venue, race_no, post_time)
        horse_count = render_race_card_expander(race_df, race_no)
    else:
        st.warning("找不到此場次資料，請確認日期與場地。")
        if post_time:
            render_race_header(venue, race_no, post_time)
        horse_count = 12

    if horse_count < 7:
        print_list = ["WIN&QIN", "PLA"]
    else:
        print_list = ["WIN&QIN", "PLA&QPL"]
    # 只顯示連贏(QIN)排名，不顯示位置Q(QPL)
    top_list = ["QIN"]

    if settings["monitoring_on"]:
        monitoring_fragment(
            date_str=date_str,
            venue=venue,
            race_no=race_no,
            methods=methods,
            settings=settings,
            print_list=print_list,
            top_list=top_list,
        )
    else:
        n = history_len(st.session_state.get("odds_dict", {}), "WIN")
        if n > 0:
            st.info(f"監控已停止。目前 session 仍保留 {n} 筆歷史（按「重置所有數據」才會清空）。")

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
