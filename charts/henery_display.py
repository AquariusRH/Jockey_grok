"""Henery Model 結果顯示。"""

import re
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from core.time_utils import format_countdown, format_last_update, get_hk_now, HK_TZ
from processing.henery_qin import filter_overheated


def highlight_change(val):
    color = "limegreen" if "+" in str(val) else "crimson" if "-" in str(val) else ""
    return f"color: {color}"


def _table_html(df: pd.DataFrame, cmap_name: str, value_cols: dict) -> str:
    return (
        df.style.background_gradient(subset=["Value"], cmap=cmap_name)
        .format(value_cols)
        .hide(axis="index")
        .map(highlight_change, subset=["最初排名", "上一次排名"])
        .set_table_attributes(
            'style="width:100%; border-collapse:collapse; white-space:nowrap;"'
        )
        .to_html()
    )


def render_henery_qin(
    result_df: pd.DataFrame,
    race_no: int,
    win_df: pd.DataFrame,
    post_time,
    last_update,
    horse_count_history: dict,
) -> pd.DataFrame:
    """顯示過熱組合與歷史熱度 Heatmap。"""
    time_str = format_countdown(post_time)
    last_upd = format_last_update(last_update)
    st.markdown(f"#### {time_str} ｜ 📟 數據最後同步: `{last_upd}`")

    if result_df is None or result_df.empty:
        st.info("目前無 Henery 計算結果")
        return pd.DataFrame()

    st.error("🔥 **過熱組合 (Value < 0.9)**")
    ov_df = filter_overheated(result_df, 0.9)

    if not ov_df.empty:
        overheated = ov_df.copy()
        overheated["_排名排序"] = pd.to_numeric(
            overheated["排名"], errors="coerce"
        )
        overheated = (
            overheated.sort_values(
                ["_排名排序", "實時Q"], ascending=[True, True], na_position="last"
            )
            .head(25)
            .drop(columns="_排名排序")
        )
        st.markdown(
            _table_html(
                overheated,
                "Reds_r",
                {"實時Q": "{:.1f}", "理論Q": "{:.1f}", "Value": "{:.2f}"},
            ),
            unsafe_allow_html=True,
        )
    else:
        st.info("目前無過熱組合")

    # ---- 歷史熱度 ----
    st.markdown("---")
    st.subheader("🔥 歷史熱度掃描 (Heatmap)")
    st.markdown(f"#### {time_str} ｜ 📟 數據最後同步: `{last_upd}`")

    if win_df is None or win_df.empty:
        return result_df

    latest_win = win_df.iloc[-1]
    all_horses = []
    for col in latest_win.index:
        try:
            all_horses.append(int(float(str(col).strip())))
        except (ValueError, TypeError):
            continue
    all_horses = sorted(set(all_horses))

    current_counts = {str(h): 0 for h in all_horses}
    for h_num in all_horses:
        mask = ov_df["組合"].apply(
            lambda x: h_num
            in [int(n) for n in re.findall(r"\d+", str(x))]
        ) if not ov_df.empty else pd.Series(dtype=bool)
        current_counts[str(h_num)] = int(mask.sum()) if len(mask) else 0

    if race_no not in horse_count_history:
        horse_count_history[race_no] = pd.DataFrame()

    hist_df = horse_count_history[race_no].copy()
    if not hist_df.empty:
        hist_df.index = pd.to_datetime(hist_df.index, errors="coerce")
        hist_df = hist_df[~hist_df.index.isna()]
        hist_df.columns = hist_df.columns.astype(str)

    sync_time = pd.to_datetime(win_df.index[-1], errors="coerce")
    if pd.isna(sync_time):
        sync_time = pd.Timestamp.now(tz=HK_TZ)

    new_entry = pd.DataFrame([current_counts], index=[sync_time])
    plot_data = pd.concat([hist_df, new_entry])
    plot_data = plot_data[~plot_data.index.duplicated(keep="last")].tail(40)
    horse_count_history[race_no] = plot_data

    if plot_data.empty:
        return result_df

    active = [
        str(h)
        for h in plot_data.columns
        if pd.to_numeric(plot_data[h].iloc[-1], errors="coerce") > 2
    ]
    if not active:
        st.info("目前沒有足夠數量的過熱組合可顯示 Heatmap。")
        return result_df

    def sort_key(h):
        count = pd.to_numeric(plot_data[h].iloc[-1], errors="coerce")
        if pd.isna(count):
            count = 0
        try:
            odds = float(latest_win.get(int(h), np.inf))
        except Exception:
            odds = float("inf")
        return (-count, odds)

    active = sorted(active, key=sort_key)
    z_df = plot_data[active].T

    y_labels = []
    for h_str in active:
        h_num = int(h_str)
        try:
            curr = float(latest_win.get(h_num, np.nan))
            curr_text = f"{curr:.1f}" if np.isfinite(curr) else "-"
        except Exception:
            curr_text = "-"
        y_labels.append(f"<b>{h_num:02d} 號</b><br><span>現時 {curr_text}</span>")

    max_count = pd.to_numeric(z_df.stack(), errors="coerce").max()
    if pd.isna(max_count):
        max_count = 10
    fixed_zmax = max(10, int(max_count))

    colorscale = [
        [0.0, "#FFFFFF"],
        [0.1, "#FFEEEE"],
        [0.2, "#FFFF99"],
        [0.4, "#FFFF00"],
        [0.6, "#FF9999"],
        [0.8, "#FF0000"],
        [1.0, "#330066"],
    ]
    fig = go.Figure(
        data=go.Heatmap(
            z=z_df.fillna(0).values,
            x=z_df.columns,
            y=y_labels,
            ygap=2.5,
            zmin=0,
            zmax=fixed_zmax,
            colorscale=colorscale,
            showscale=True,
            colorbar=dict(title="過熱組合數"),
            hovertemplate="時間: %{x}<br>%{y}<br>過熱: %{z}<extra></extra>",
        )
    )
    fig.update_layout(
        height=max(300, 140 + len(active) * 65),
        margin=dict(t=20, b=20, l=180, r=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        dragmode=False,
        xaxis=dict(showticklabels=False, fixedrange=True),
        yaxis=dict(autorange="reversed", fixedrange=True),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    return result_df


def render_henery_tri(
    result_df: pd.DataFrame,
    post_time,
    last_update,
) -> None:
    """顯示單T 過熱組合。"""
    time_str = format_countdown(post_time)
    last_upd = format_last_update(last_update)
    st.markdown(f"#### {time_str} ｜ 📟 數據最後同步: `{last_upd}`")

    if result_df is None or result_df.empty:
        st.info("目前無單T Henery 結果")
        return

    st.error("🔥 **單T 過熱組合 (Value < 0.9)**")
    ov_df = result_df[
        pd.to_numeric(result_df["Value"], errors="coerce") < 0.9
    ].copy()

    if not ov_df.empty:
        overheated = ov_df.copy()
        overheated["_排名排序"] = pd.to_numeric(
            overheated["排名"], errors="coerce"
        )
        overheated = (
            overheated.sort_values(
                ["_排名排序", "實時TRI"],
                ascending=[True, True],
                na_position="last",
            )
            .head(30)
            .drop(columns="_排名排序")
        )
        st.markdown(
            _table_html(
                overheated,
                "Reds_r",
                {
                    "實時TRI": "{:.1f}",
                    "理論TRI": "{:.1f}",
                    "Value": "{:.2f}",
                },
            ),
            unsafe_allow_html=True,
        )
        st.caption(
            "Value = 實時賠率 / 理論賠率。Value < 0.9 代表市場過熱。"
        )
    else:
        st.info("目前無單T 過熱組合")

    if not result_df.empty:
        st.markdown("---")
        st.subheader("📉 Value 最低的單T 組合（參考）")
        lowest = result_df.sort_values("Value", ascending=True).head(15)
        st.markdown(
            _table_html(
                lowest,
                "YlOrRd_r",
                {
                    "實時TRI": "{:.1f}",
                    "理論TRI": "{:.1f}",
                    "Value": "{:.2f}",
                },
            ),
            unsafe_allow_html=True,
        )
