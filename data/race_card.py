"""排位表（本地 ST/HV 與海外場）。"""

from datetime import datetime
from typing import Any, Dict, Optional
import pandas as pd
import requests
from bs4 import BeautifulSoup

from config import CARD_QUERY, GRAPHQL_URL


def fetch_horse_age_only(
    date_val,
    place_val: str,
    race_no: int,
) -> Optional[pd.DataFrame]:
    """從 RaceCard 頁面額外抓馬齡。"""
    if place_val not in ("ST", "HV"):
        return None
    base_url = "https://racing.hkjc.com/racing/information/Chinese/racing/RaceCard.aspx?"
    date_str = str(date_val).replace("-", "/")
    url = f"{base_url}RaceDate={date_str}&Racecourse={place_val}&RaceNo={race_no}"
    try:
        response = requests.get(url, timeout=20)
        if response.status_code != 200:
            return None
        soup = BeautifulSoup(response.text, "html.parser")
        table_rows = soup.find_all("tr", class_="f_tac f_fs13")
        age_data = []
        for row in table_rows:
            tds = row.find_all("td")
            if len(tds) > 16 and tds[16]:
                age_data.append(
                    {
                        "編號": tds[0].text.strip(),
                        "馬名": tds[3].text.strip(),
                        "馬齡": tds[16].text.strip(),
                    }
                )
        if not age_data:
            return None
        return pd.DataFrame(age_data).set_index("編號")
    except Exception:
        return None


def fetch_race_card(date_str: str, venue: str) -> Dict[int, Dict[str, Any]]:
    """
    回傳：
    {
        race_no: {
            "df": DataFrame (index=馬號),
            "post_time": datetime or None
        },
        ...
    }
    """
    headers = {
        "accept": "*/*",
        "content-type": "application/json",
        "origin": "https://bet.hkjc.com",
        "referer": "https://bet.hkjc.com/",
        "user-agent": (
            "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/149.0.0.0 Mobile Safari/537.36"
        ),
    }
    payload = {
        "operationName": "racing",
        "variables": {"date": date_str, "venueCode": venue},
        "query": CARD_QUERY,
    }
    try:
        response = requests.post(
            GRAPHQL_URL, headers=headers, json=payload, timeout=10
        )
        if response.status_code != 200:
            return {}
        data = response.json()
        races = data.get("data", {}).get("raceMeetings", [])
        race_info: Dict[int, Dict[str, Any]] = {}

        for meeting in races:
            for race in meeting.get("races", []):
                r_no = race["no"]
                runners = race.get("runners", [])
                filtered_runners = [r for r in runners if not r.get("standbyNo")]

                data_list = []
                for r in filtered_runners:
                    try:
                        rating_val = int(r.get("currentRating", "0") or 0)
                    except (ValueError, TypeError):
                        rating_val = 0
                    try:
                        draw_val = int(r.get("barrierDrawNumber", "0") or 0)
                    except (ValueError, TypeError):
                        draw_val = 0
                    try:
                        weight_val = int(r.get("handicapWeight", "0") or 0)
                    except (ValueError, TypeError):
                        weight_val = 0

                    data_list.append(
                        {
                            "馬號": r["no"],
                            "馬名": r["name_ch"],
                            "騎師": r["jockey"]["name_ch"] if r.get("jockey") else "",
                            "練馬師": r["trainer"]["name_ch"]
                            if r.get("trainer")
                            else "",
                            "近績": r.get("last6run", ""),
                            "評分": rating_val,
                            "排位": draw_val,
                            "負磅": weight_val,
                        }
                    )

                df = pd.DataFrame(data_list)
                if not df.empty:
                    df["馬號_int"] = pd.to_numeric(df["馬號"], errors="coerce")
                    df = (
                        df.sort_values("馬號_int")
                        .drop(columns=["馬號_int"])
                        .set_index("馬號")
                    )

                df_age = fetch_horse_age_only(date_str, venue, r_no)
                if df_age is not None and not df_age.empty:
                    df = df.join(df_age[["馬齡"]], how="left")
                else:
                    df["馬齡"] = ""

                pt_str = race.get("postTime")
                pt = datetime.fromisoformat(pt_str) if pt_str else None
                race_info[r_no] = {"df": df, "post_time": pt}

        return race_info
    except Exception:
        return {}


def fetch_race_card_oversea(
    date_val,
    place_val: str,
    race_no: int,
) -> Dict[int, Dict[str, Any]]:
    """海外場排位表。"""
    date_str = str(date_val).replace("-", "")
    headers = {
        "accept": "*/*",
        "content-type": "application/json",
        "origin": "https://racing.hkjc.com",
        "referer": "https://racing.hkjc.com/",
        "user-agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/144.0.0.0 Safari/537.36"
        ),
    }
    json_data = {
        "variables": {
            "date": str(date_val),
            "venueCode": str(place_val),
            "type": "LIEF_TIME",
            "meetingDate": date_str,
            "raceNumber": str(race_no),
            "venCode": str(place_val),
        },
        "query": (
            "\nquery RaceCardProfile($date: String, $venueCode: String, "
            "$type: STStatType, $ids: [String!], $raceNumber: String, "
            "$meetingDate: String) {\n"
            "  raceMeetingProfile(date: $date, venueCode: $venueCode) {\n"
            "    totalNumberOfRace\n status\n"
            "    races {\n id\n no\n status\n postTime\n"
            "      runners {\n"
            "        horse { name_en name_ch id }\n"
            "        status color no handicapWeight\n"
            "        jockey { code name_en name_ch }\n"
            "        trainer { code name_en name_ch }\n"
            "        id last6run internationalRating currentRating\n"
            "        age barrierDrawNumber gearInfo\n"
            "      }\n"
            "    }\n"
            "    date\n venueCode\n"
            "  }\n"
            "}\n"
        ),
    }
    try:
        response = requests.post(
            GRAPHQL_URL, headers=headers, json=json_data, timeout=15
        )
        if response.status_code != 200:
            return {}
        res_json = response.json()
        data = res_json.get("data", {})
        profile_list = data.get("raceMeetingProfile", [])
        if not isinstance(profile_list, list):
            profile_list = [profile_list] if profile_list else []

        race_info: Dict[int, Dict[str, Any]] = {}
        for profile in profile_list:
            races_list = profile.get("races", [])
            for race in races_list:
                runners = race.get("runners", [])
                r_no = race["no"]
                data_list = []
                for r in runners:
                    h = r.get("horse", {})
                    rating_val = int(r.get("currentRating") or 0)
                    draw_val = int(r.get("barrierDrawNumber") or 0)
                    weight_val = int(r.get("handicapWeight") or 0)
                    data_list.append(
                        {
                            "馬號": str(r.get("no", "")),
                            "馬名": h.get("name_ch", ""),
                            "馬齡": str(r.get("age", "")),
                            "騎師": r["jockey"]["name_ch"] if r.get("jockey") else "",
                            "練馬師": r["trainer"]["name_ch"]
                            if r.get("trainer")
                            else "",
                            "近績": r.get("last6run", ""),
                            "評分": rating_val,
                            "排位": draw_val,
                            "負磅": weight_val,
                        }
                    )
                df = pd.DataFrame(data_list)
                if not df.empty:
                    df["馬號_int"] = pd.to_numeric(df["馬號"], errors="coerce")
                    df = (
                        df.sort_values("馬號_int")
                        .drop(columns=["馬號_int"])
                        .set_index("馬號")
                    )
                pt_str = race.get("postTime")
                pt = datetime.fromisoformat(pt_str) if pt_str else None
                race_info[r_no] = {"df": df, "post_time": pt}
        return race_info
    except Exception:
        return {}
