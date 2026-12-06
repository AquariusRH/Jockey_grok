"""騎師 / 練馬師賽季排名。"""

from typing import Optional, Tuple
import pandas as pd
import requests

from config import (
    GRAPHQL_URL,
    JOCKEY_RANKING_QUERY,
    TRAINER_RANKING_QUERY,
    SEASON,
)


def fetch_hkjc_jockey_ranking() -> Tuple[Optional[pd.DataFrame], Optional[str]]:
    """回傳 (df, error_message)。成功時 error 為 None。"""
    payload = {
        "operationName": "rw_GetJockeyRanking",
        "variables": {"season": SEASON},
        "query": JOCKEY_RANKING_QUERY,
    }
    headers = {
        "accept": "*/*",
        "content-type": "application/json",
        "Referer": "https://racing.hkjc.com/racing/information/Chinese/Jockey/JockeyRanking.aspx",
        "Origin": "https://racing.hkjc.com",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
    }
    try:
        response = requests.post(
            GRAPHQL_URL, json=payload, headers=headers, timeout=15
        )
        response.raise_for_status()
        result = response.json()

        if isinstance(result, list):
            return None, f"API 返回錯誤列表: {result[0].get('message')}"

        data = result.get("data")
        if not data:
            error_msg = result.get("errors", [{}])[0].get("message", "Unknown error")
            return None, f"GraphQL 錯誤: {error_msg}"

        jockeys = data.get("jockeyStat", [])
        if not jockeys:
            return None, f"找不到賽季 {SEASON} 的資料"

        rows = []
        for j in jockeys:
            ssn_stats = j.get("ssnStat", [])
            stat_all = {}
            if isinstance(ssn_stats, list):
                for s in ssn_stats:
                    if s.get("trk") == "ALL" and s.get("ven") == "ALL":
                        stat_all = s
                        break
                if not stat_all and len(ssn_stats) > 0:
                    stat_all = ssn_stats[0]

            rows.append(
                {
                    "騎師編號": j.get("code"),
                    "騎師": j.get("name_ch"),
                    "英文名": j.get("name_en"),
                    "勝": stat_all.get("numFirst", 0),
                    "亞": stat_all.get("numSecond", 0),
                    "季": stat_all.get("numThird", 0),
                    "殿": stat_all.get("numFourth", 0),
                    "第五": stat_all.get("numFifth", 0),
                    "出賽": stat_all.get("numStarts", 0),
                    "獎金": stat_all.get("stakeWon", 0),
                    "賽季": j.get("season"),
                }
            )

        df = pd.DataFrame(rows)
        numeric_cols = ["勝", "亞", "季", "殿", "第五", "出賽", "獎金"]
        df[numeric_cols] = (
            df[numeric_cols].apply(pd.to_numeric, errors="coerce").fillna(0)
        )
        df["勝率 (%)"] = (df["勝"] / df["出賽"].replace(0, 1) * 100).round(1)
        df = df.sort_values(by=["勝", "亞", "季"], ascending=False).reset_index(
            drop=True
        )
        df.insert(0, "排名", df.index + 1)
        return df, None
    except Exception as e:
        return None, f"系統抓取異常: {str(e)}"


def fetch_hkjc_trainer_ranking() -> Tuple[Optional[pd.DataFrame], Optional[str]]:
    """回傳 (df, error_message)。"""
    payload = {
        "operationName": "rw_GetTrainerRanking",
        "variables": {"season": SEASON},
        "query": TRAINER_RANKING_QUERY,
    }
    headers = {
        "Content-Type": "application/json",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0"
        ),
        "Referer": "https://racing.hkjc.com/racing/information/Chinese/Trainers/TrainerRanking.aspx",
        "Origin": "https://racing.hkjc.com",
        "Accept": "*/*",
    }
    try:
        resp = requests.post(
            GRAPHQL_URL, json=payload, headers=headers, timeout=15
        )
        resp.raise_for_status()
        result = resp.json()

        if "errors" in result:
            return None, f"GraphQL 錯誤: {result['errors'][0].get('message')}"

        data_section = result.get("data")
        if not data_section:
            return None, "API 回傳 data 欄位為空"

        trainers = data_section.get("trainerStat", [])
        if not trainers:
            return None, f"找不到賽季 {SEASON} 的練馬師資料"

        rows = []
        for t in trainers:
            ssn_list = t.get("ssnStat", [])
            target_stat = {}
            if isinstance(ssn_list, list):
                for s in ssn_list:
                    if s.get("trk") == "ALL" and s.get("ven") == "ALL":
                        target_stat = s
                        break
                if not target_stat and len(ssn_list) > 0:
                    target_stat = ssn_list[0]

            rows.append(
                {
                    "練馬師": (t.get("name_ch") or "").strip(),
                    "勝": target_stat.get("numFirst", 0),
                    "亞": target_stat.get("numSecond", 0),
                    "季": target_stat.get("numThird", 0),
                    "出賽": target_stat.get("numStarts", 0),
                    "獎金": target_stat.get("stakeWon", 0),
                }
            )

        df = pd.DataFrame(rows)
        numeric_cols = ["勝", "亞", "季", "出賽", "獎金"]
        df[numeric_cols] = (
            df[numeric_cols].apply(pd.to_numeric, errors="coerce").fillna(0)
        )
        return df, None
    except Exception as e:
        return None, f"抓取異常: {str(e)}"
