"""各場次開跑時間。"""

from datetime import datetime
from typing import Dict, Optional

from config import RACE_MEETINGS_QUERY, HEADERS
from data.graphql_client import post_graphql


def fetch_post_times(date_str: str, venue: str) -> Dict[int, Optional[datetime]]:
    """回傳 {race_no: datetime or None}。"""
    variables = {"date": str(date_str), "venueCode": venue}
    data = post_graphql("raceMeetings", RACE_MEETINGS_QUERY, variables, headers=HEADERS)

    if not data or data.get("errors"):
        return {}

    meetings = (data.get("data") or {}).get("raceMeetings") or []
    if not meetings:
        return {}

    result: Dict[int, Optional[datetime]] = {}
    for race in meetings[0].get("races") or []:
        try:
            race_no = int(race.get("no"))
        except (TypeError, ValueError):
            continue
        pt = race.get("postTime")
        if not pt:
            result[race_no] = None
            continue
        try:
            result[race_no] = datetime.fromisoformat(pt.replace("Z", "+00:00"))
        except Exception:
            result[race_no] = None
    return result
