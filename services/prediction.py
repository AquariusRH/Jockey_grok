"""預測與警示相關流程。"""

from typing import Any
import pandas as pd

from config import HIGH_MONEYFLOW_THRESHOLD


def update_high_moneyflow_alerts(
    prediction_df: pd.DataFrame,
    minutes: int,
    time_str: str,
    existing_alerts: pd.DataFrame,
    threshold: float = HIGH_MONEYFLOW_THRESHOLD,
) -> pd.DataFrame:
    """更新異常大額資金流紀錄。"""
    if prediction_df is None or prediction_df.empty:
        return existing_alerts

    high_flow = prediction_df[prediction_df["MoneyFlow"] > threshold]
    if high_flow.empty:
        return existing_alerts

    new_alerts = []
    for horse_no, row in high_flow.iterrows():
        new_alerts.append(
            {
                "分鐘": minutes,
                "時間": time_str,
                "馬號": horse_no,
                "當刻賠率": (
                    f"{row['Odds']:.1f}" if pd.notna(row.get("Odds")) else "-"
                ),
                "moneyflow": round(row["MoneyFlow"], 1),
            }
        )
    new_df = pd.DataFrame(new_alerts)
    combined = pd.concat([existing_alerts, new_df], ignore_index=True)
    return (
        combined.sort_values(by="moneyflow", ascending=False)
        .drop_duplicates(subset=["時間", "馬號"], keep="first")
        .reset_index(drop=True)
    )


def build_prediction_display(prediction_df: pd.DataFrame) -> pd.DataFrame:
    """整理成前端要顯示的欄位格式。"""
    if prediction_df is None or prediction_df.empty:
        return pd.DataFrame()
    cols = ["馬名", "馬齡", "騎師", "排位", "練馬師", "Odds", "MoneyFlow"]
    available = [c for c in cols if c in prediction_df.columns]
    display = prediction_df[available].copy()
    display = display.rename(
        columns={"Odds": "當前賠率", "MoneyFlow": "近期資金流"}
    )
    if "當前賠率" in display.columns:
        display["當前賠率"] = display["當前賠率"].apply(
            lambda x: f"{x:.1f}" if pd.notna(x) else "-"
        )
    if "近期資金流" in display.columns:
        display["近期資金流"] = display["近期資金流"].apply(
            lambda x: f"{x:.1f}k" if pd.notna(x) else "-"
        )
    return display
