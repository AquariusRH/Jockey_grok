"""三重彩 (TCEInvest) 投注額抓取。"""

from datetime import datetime
from typing import Optional
import pandas as pd
import requests

from config import GRAPHQL_URL, TCE_QUERY
from core.time_utils import get_hk_now


def request_tce_investment(
    date: str,
    venue_code: str,
    race_no: int,
    time_now: Optional[datetime] = None,
    existing_df: Optional[pd.DataFrame] = None,
) -> pd.DataFrame:
    """
    請求並合併 TCE 投注額歷史。
    欄位為 MultiIndex (馬號, 名次)。
    """
    if isinstance(date, (datetime, pd.Timestamp)):
        date = date.strftime("%Y-%m-%d")
    else:
        date = str(date)

    if time_now is None:
        time_now = get_hk_now()

    tce_df = existing_df if existing_df is not None else pd.DataFrame()
    if (
        not tce_df.empty
        and (
            not isinstance(tce_df.columns, pd.MultiIndex)
            or tce_df.columns.nlevels != 2
        )
    ):
        tce_df = pd.DataFrame()

    payload = {
        "operationName": "sp4e_racing_pmPool",
        "variables": {
            "date": date,
            "venueCode": venue_code,
            "raceNo": race_no,
            "oddsTypes": ["WIN", "TCEInvest"],
        },
        "query": TCE_QUERY,
    }
    headers = {
        "Content-Type": "application/json",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0"
        ),
        "Referer": "https://racing.hkjc.com/",
        "Origin": "https://racing.hkjc.com",
        "Accept": "*/*",
    }

    try:
        resp = requests.post(GRAPHQL_URL, json=payload, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        meetings = data.get("data", {}).get("raceMeetings", [])
        if not meetings:
            return tce_df

        pools = meetings[0].get("pmPools", [])
        tce_pool = next(
            (p for p in pools if p.get("oddsType") == "TCEInvest"), None
        )
        if not tce_pool or not tce_pool.get("oddsNodes"):
            return tce_df

        tce_values = {}
        for node in tce_pool["oddsNodes"]:
            horse = str(node.get("combString", "")).strip()
            if not horse:
                continue
            inv = {
                str(b.get("combString")): int(b.get("oddsValue") or 0)
                for b in node.get("bankerOdds", [])
            }
            first = inv.get("1", 0)
            second = inv.get("2", 0)
            third = inv.get("3", 0)
            if first == 0 and second == 0 and third == 0:
                continue
            tce_values[(horse, "第一名")] = first
            tce_values[(horse, "第二名")] = second
            tce_values[(horse, "第三名")] = third

        if not tce_values:
            return tce_df

        new_df = pd.DataFrame([tce_values], index=[time_now])
        new_df.columns = pd.MultiIndex.from_tuples(
            new_df.columns, names=["馬號", "名次"]
        )
        tce_df = tce_df.drop(index=time_now, errors="ignore")
        tce_df = pd.concat([tce_df, new_df], axis=0).fillna(0)

        rank_order = {"第一名": 1, "第二名": 2, "第三名": 3}
        sorted_columns = sorted(
            tce_df.columns.tolist(),
            key=lambda x: (
                int(x[0]) if str(x[0]).isdigit() else 9999,
                rank_order.get(x[1], 99),
            ),
        )
        tce_df = tce_df.reindex(
            columns=pd.MultiIndex.from_tuples(sorted_columns, names=["馬號", "名次"])
        )
        tce_df = tce_df.sort_index()
        return tce_df
    except Exception:
        return tce_df
