"""抓取各投注池總投注額。"""

from typing import Any, Dict, List

from config import INV_QUERY
from data.graphql_client import post_graphql


def get_investment_data(
    date: str,
    venue: str,
    race_no: int,
    methods: List[str],
) -> Dict[str, Any]:
    """
    回傳格式：
    {
        "WIN": [total_investment],
        "PLA": [...],
        ...
    }
    """
    variables = {
        "date": str(date),
        "venueCode": venue,
        "raceNo": int(race_no),
        "oddsTypes": list(methods),
    }
    data = post_graphql("racing", INV_QUERY, variables)

    investments: Dict[str, Any] = {
        "WIN": [],
        "PLA": [],
        "QIN": [],
        "QPL": [],
        "FCT": [],
        "TRI": [],
        "FF": [],
    }
    if not data or data.get("errors"):
        return investments

    for meeting in data.get("data", {}).get("raceMeetings") or []:
        for pool in meeting.get("poolInvs") or []:
            odds_type = pool.get("oddsType")
            if odds_type not in investments:
                continue

            if venue not in ("ST", "HV"):
                pool_id = pool.get("id") or ""
                if len(pool_id) >= 10 and pool_id[8:10] != venue:
                    continue

            inv = pool.get("investment")
            if inv is not None:
                try:
                    investments[odds_type].append(float(inv))
                except (TypeError, ValueError):
                    pass
    return investments
