"""香港時區與時間處理工具。"""

from datetime import datetime, timezone, timedelta
from typing import Optional, Union
import pandas as pd

HK_TZ = timezone(timedelta(hours=8))


def get_hk_now() -> datetime:
    """回傳目前香港時間（aware datetime）。"""
    return datetime.now(HK_TZ)


def normalize_timestamp(value) -> pd.Timestamp:
    """將任意時間值轉成無時區的香港本地 Timestamp。"""
    ts = pd.Timestamp(value)
    if ts.tzinfo is not None:
        ts = ts.tz_convert(HK_TZ).tz_localize(None)
    return ts


def normalize_datetime_index(index) -> pd.DatetimeIndex:
    """將 index 轉成無時區的香港本地 DatetimeIndex。"""
    dt_index = pd.DatetimeIndex(pd.to_datetime(index, errors="coerce"))
    if dt_index.tz is not None:
        dt_index = dt_index.tz_convert(HK_TZ).tz_localize(None)
    return dt_index


def format_countdown(post_time, now: Optional[datetime] = None) -> str:
    """根據開跑時間產生倒數字串。"""
    if post_time is None or (isinstance(post_time, float) and pd.isna(post_time)):
        return "未載入"
    if now is None:
        now = get_hk_now()
    try:
        pt = pd.Timestamp(post_time)
        if pt.tzinfo is None:
            pt = pt.tz_localize(HK_TZ)
        else:
            pt = pt.tz_convert(HK_TZ)
        seconds_left = (pt - pd.Timestamp(now)).total_seconds()
        if seconds_left <= 0:
            return "🏁 已開跑"
        return f"⏳ 離開跑 {int(seconds_left // 60)} 分"
    except (TypeError, ValueError):
        return "未載入"


def seconds_until_post(post_time, now: Optional[datetime] = None) -> Optional[float]:
    """回傳距離開跑的秒數。"""
    if post_time is None:
        return None
    if now is None:
        now = get_hk_now()
    try:
        pt = pd.Timestamp(post_time)
        if pt.tzinfo is None:
            pt = pt.tz_localize(HK_TZ)
        else:
            pt = pt.tz_convert(HK_TZ)
        return (pt - pd.Timestamp(now)).total_seconds()
    except (TypeError, ValueError):
        return None


def format_last_update(last_update) -> str:
    """格式化最後同步時間。"""
    if last_update is None:
        return "N/A"
    try:
        ts = pd.Timestamp(last_update)
        if ts.tzinfo is not None:
            ts = ts.tz_convert(HK_TZ)
        return ts.strftime("%H:%M:%S")
    except (TypeError, ValueError):
        return "N/A"
