"""Plotly 可回溯移動長條圖。"""

from typing import List, Any, Dict
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def render_move_bar(
    race_no: int,
    print_list: List[str],
    overall_investment_dict: Dict[str, pd.DataFrame],
    diff_dict: Dict[str, pd.DataFrame],
    odds_dict: Dict[str, pd.DataFrame],
    race_df: pd.DataFrame,
    post_time: Any,
) -> None:
    """繪製帶時間軸滑塊的長條圖動畫。"""
    if race_df is None or race_df.empty:
        return
    if post_time is None:
        return

    for method in print_list:
        try:
            if method == "WIN&QIN":
                df_base = overall_investment_dict.get("WIN", pd.DataFrame())
                df_top = overall_investment_dict.get("QIN", pd.DataFrame())
                diff_base = diff_dict.get("WIN", pd.DataFrame())
                diff_top = diff_dict.get("QIN", pd.DataFrame())
                odds_df = odds_dict.get("WIN", pd.DataFrame())
                label_base, label_top = "WIN", "QIN"
            elif method == "PLA&QPL":
                df_base = overall_investment_dict.get("PLA", pd.DataFrame())
                df_top = overall_investment_dict.get("QPL", pd.DataFrame())
                diff_base = diff_dict.get("PLA", pd.DataFrame())
                diff_top = diff_dict.get("QPL", pd.DataFrame())
                odds_df = odds_dict.get("PLA", pd.DataFrame())
                label_base, label_top = "PLA", "QPL"
            elif method == "PLA":
                df_base = overall_investment_dict.get("PLA", pd.DataFrame())
                if df_base is None or df_base.empty:
                    continue
                df_top = pd.DataFrame(0, index=df_base.index, columns=df_base.columns)
                diff_base = diff_dict.get("PLA", pd.DataFrame())
                if diff_base is None or diff_base.empty:
                    continue
                diff_top = pd.DataFrame(
                    0, index=diff_base.index, columns=diff_base.columns
                )
                odds_df = odds_dict.get("PLA", pd.DataFrame())
                label_base, label_top = "PLA", ""
            else:
                continue

            if (
                df_base is None
                or df_base.empty
                or df_top is None
                or df_top.empty
                or odds_df is None
                or odds_df.empty
            ):
                continue

            # 對齊 index
            common_idx = df_base.index.intersection(df_top.index).intersection(
                odds_df.index
            )
            if len(common_idx) < 1:
                continue
            df_base = df_base.loc[common_idx]
            df_top = df_top.loc[common_idx]
            odds_df = odds_df.loc[common_idx]

            all_ts = df_base.index
            data_len = len(all_ts)

            current_total = (df_base + df_top).iloc[-1]
            sorted_cols = current_total.sort_values(ascending=False).index

            # 馬名
            if "馬名" in race_df.columns:
                namelist_raw = race_df["馬名"]
            else:
                namelist_raw = race_df.reset_index().get("馬名", pd.Series(dtype=str))

            horse_labels = []
            for c in sorted_cols:
                try:
                    # columns 可能是 int 1..n 或字串
                    c_int = int(c)
                    if namelist_raw.index.name == "馬號" or str(c_int) in namelist_raw.index.astype(str):
                        name = namelist_raw.loc[str(c_int)] if str(c_int) in namelist_raw.index.astype(str) else namelist_raw.iloc[c_int - 1]
                    else:
                        name = namelist_raw.iloc[c_int - 1]
                    name = str(name)
                except Exception:
                    name = str(c)
                vertical_name = "<br>".join(list(name))
                horse_labels.append(f"{c}.<br>{vertical_name}")

            try:
                pt = pd.Timestamp(post_time)
                if pt.tzinfo is not None:
                    pt = pt.tz_convert("Asia/Hong_Kong").tz_localize(None)
            except Exception:
                pt = pd.Timestamp(post_time).to_pydatetime().replace(tzinfo=None)

            frames = []
            for i, ts in enumerate(all_ts):
                ts_raw = pd.Timestamp(ts)
                if ts_raw.tzinfo is not None:
                    ts_raw = ts_raw.tz_convert("Asia/Hong_Kong").tz_localize(None)
                time_diff = (pt - ts_raw).total_seconds() / 60

                if time_diff <= 5:
                    current_frame_color = "rgb(255, 99, 132)"
                elif time_diff <= 25:
                    current_frame_color = "rgb(54, 162, 235)"
                else:
                    current_frame_color = "rgb(255, 205, 210)"

                y_total = (df_base + df_top).iloc[i].reindex(sorted_cols)
                text_odds = odds_df.iloc[i].reindex(sorted_cols)

                frame_data = [
                    go.Bar(
                        x=horse_labels,
                        y=y_total,
                        marker_color=current_frame_color,
                        offsetgroup=1,
                        text=text_odds,
                        textposition="outside",
                        name="總投注",
                    )
                ]

                if time_diff <= 25 and diff_base is not None and not diff_base.empty:
                    start_idx = max(0, i - 9)
                    # diff 可能 index 不完全對齊，取可用範圍
                    try:
                        raw_c_base = (
                            diff_base.iloc[start_idx : i + 1]
                            .sum(axis=0)
                            .reindex(sorted_cols)
                            .fillna(0)
                        )
                        raw_c_top = (
                            diff_top.iloc[start_idx : i + 1]
                            .sum(axis=0)
                            .reindex(sorted_cols)
                            .fillna(0)
                            if diff_top is not None and not diff_top.empty
                            else pd.Series(0, index=sorted_cols)
                        )
                    except Exception:
                        raw_c_base = pd.Series(0, index=sorted_cols)
                        raw_c_top = pd.Series(0, index=sorted_cols)

                    def amplify(val):
                        try:
                            v = float(val)
                        except Exception:
                            return 0.0
                        return v * 6 if v > 0 else v * 3

                    amp_c_base = raw_c_base.apply(amplify)
                    amp_c_top = raw_c_top.apply(amplify)
                    frame_data.append(
                        go.Bar(
                            x=horse_labels,
                            y=amp_c_base,
                            marker_color="grey",
                            offsetgroup=2,
                            name=f"{label_base}變",
                        )
                    )
                    if method != "PLA":
                        frame_data.append(
                            go.Bar(
                                x=horse_labels,
                                y=amp_c_top,
                                marker_color="green",
                                offsetgroup=2,
                                base=amp_c_base,
                                name=f"{label_top}變",
                            )
                        )

                try:
                    frame_name = pd.Timestamp(ts).strftime("%H:%M:%S")
                except Exception:
                    frame_name = str(ts)
                frames.append(go.Frame(data=frame_data, name=frame_name))

            if not frames:
                continue

            fig = go.Figure(
                data=frames[-1].data,
                layout=go.Layout(
                    title=f"{method} 數據回溯",
                    barmode="group",
                    dragmode=False,
                    height=850,
                    margin=dict(l=20, r=20, t=60, b=350),
                    xaxis={
                        "fixedrange": True,
                        "tickangle": 0,
                        "automargin": True,
                        "tickfont": {"size": 14},
                    },
                    yaxis={"fixedrange": True, "automargin": True},
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1,
                    ),
                    sliders=[
                        {
                            "active": data_len - 1,
                            "currentvalue": {"prefix": "時間: ", "offset": 30},
                            "pad": {"t": 180},
                            "steps": [
                                {
                                    "args": [
                                        [f.name],
                                        {
                                            "frame": {
                                                "duration": 0,
                                                "redraw": True,
                                            },
                                            "mode": "immediate",
                                        },
                                    ],
                                    "label": f.name,
                                    "method": "animate",
                                }
                                for f in frames
                            ],
                        }
                    ],
                ),
                frames=frames,
            )

            latest_ts = str(all_ts[-1]).replace(" ", "_")[:19]
            st.plotly_chart(
                fig,
                width="stretch",
                key=f"move_bar_{race_no}_{method}_{latest_ts}_{data_len}",
            )
        except Exception as e:
            st.error(f"移動長條圖錯誤 ({method}): {e}")
