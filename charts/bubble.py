"""WIN&QIN / PLA&QPL 氣泡圖。"""

from typing import List
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.time_utils import format_countdown


def render_bubble(
    race_no: int,
    print_list: List[str],
    overall_investment_dict: dict,
    diff_dict: dict,
    post_time,
) -> None:
    """繪製資金流向氣泡圖。"""
    if (
        "WIN" not in overall_investment_dict
        or overall_investment_dict["WIN"].empty
    ):
        return

    for method in print_list:
        if method not in ("WIN&QIN", "PLA&QPL"):
            continue
        try:
            if method == "WIN&QIN":
                vol_a = overall_investment_dict.get("WIN", pd.DataFrame())
                vol_b = overall_investment_dict.get("QIN", pd.DataFrame())
                diff_a = diff_dict.get("WIN", pd.DataFrame())
                diff_b = diff_dict.get("QIN", pd.DataFrame())
                names = ["WIN", "QIN"]
            else:
                vol_a = overall_investment_dict.get("PLA", pd.DataFrame())
                vol_b = overall_investment_dict.get("QPL", pd.DataFrame())
                diff_a = diff_dict.get("PLA", pd.DataFrame())
                diff_b = diff_dict.get("QPL", pd.DataFrame())
                names = ["PLA", "QPL"]

            if vol_a.empty or vol_b.empty or diff_a.empty or diff_b.empty:
                continue

            total_volume = vol_a.tail(1) + vol_b.tail(1)
            delta_a = diff_a.tail(10).sum(axis=0) * 10
            delta_b = diff_b.tail(10).sum(axis=0) * 10

            df = pd.DataFrame(
                {
                    "horse": total_volume.columns.astype(str),
                    "ΔI": delta_a.values,
                    "ΔQ": delta_b.values,
                    "總投注量": total_volume.iloc[0]
                    .fillna(0)
                    .round(0)
                    .astype(int)
                    .values,
                }
            )
            df = df[df["總投注量"] > 0]
            if df.empty:
                continue

            time_str = format_countdown(post_time)
            raw_size = df["總投注量"]
            bubble_size = (
                20
                + (raw_size - raw_size.min())
                / (raw_size.max() - raw_size.min() + 1e-6)
                * 80
            )

            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=df["ΔI"],
                    y=df["ΔQ"],
                    mode="markers+text",
                    text=df["horse"],
                    textposition="middle center",
                    textfont=dict(color="white", size=22),
                    marker=dict(
                        size=bubble_size,
                        sizemode="area",
                        sizeref=2.0 * bubble_size.max() / (60**2),
                        color=df["ΔI"],
                        colorscale="Bluered_r",
                        reversescale=True,
                        line=dict(width=1, color="white"),
                        opacity=0.8,
                    ),
                    customdata=df["總投注量"],
                    hovertemplate=(
                        "<b>馬號：%{text}</b><br>總量：%{customdata:,}K"
                        "<br>Δ%{yaxis.title.text}: %{y:.1f}K"
                        "<br>Δ%{xaxis.title.text}: %{x:.1f}K"
                    ),
                )
            )
            fig.add_hline(y=0, line_color="lightgrey")
            fig.add_vline(x=0, line_color="lightgrey")
            fig.update_layout(
                title=f"{method} 氣泡圖 (第{race_no}場) | {time_str}",
                xaxis_title=names[0],
                yaxis_title=names[1],
                height=500,
                margin=dict(l=20, r=20, t=40, b=20),
                dragmode=False,
            )
            st.plotly_chart(fig, width="stretch")
        except Exception as e:
            st.error(f"Bubble Chart Error: {e}")
