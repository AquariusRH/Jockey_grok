"""抓取各投注池賠率。"""

from typing import Any, Dict, List
import numpy as np

from config import ODDS_QUERY
from data.graphql_client import post_graphql


def get_odds_data(
    date: str,
    venue: str,
    race_no: int,
    methods: List[str],
) -> Dict[str, Any]:
    """
    回傳格式：
    {
        "WIN": [float, ...],
        "PLA": [float, ...],
        "QIN": [(comb, odds), ...],
        ...
    }
    """
    variables = {
        "date": str(date),
        "venueCode": venue,
        "raceNo": int(race_no),
        "oddsTypes": list(methods),
    }
    data = post_graphql("racing", ODDS_QUERY, variables)

    odds_values: Dict[str, Any] = {
        "WIN": [],
        "PLA": [],
        "QIN": [],
        "QPL": [],
        "FCT": [],
        "TRI": [],
        "FF": [],
    }
    if not data or data.get("errors"):
        return odds_values

    for meeting in data.get("data", {}).get("raceMeetings") or []:
        for pool in meeting.get("pmPools") or []:
            odds_type = pool.get("oddsType")
            if odds_type not in odds_values:
                continue

            # 海外場過濾
            if venue not in ("ST", "HV"):
                pool_id = pool.get("id") or ""
                if len(pool_id) >= 10 and pool_id[8:10] != venue:
                    continue

            odds_values[odds_type] = []
            for node in pool.get("oddsNodes") or []:
                raw = node.get("oddsValue")
                if raw == "SCR":
                    val = np.inf
                else:
                    try:
                        val = float(raw)
                    except (TypeError, ValueError):
                        continue

                if odds_type in ("QIN", "QPL", "FCT", "TRI", "FF"):
                    comb = node.get("combString")
                    if comb:
                        odds_values[odds_type].append((comb, val))
                else:
                    odds_values[odds_type].append(val)

    for o_type in ("QIN", "QPL", "FCT", "TRI", "FF"):
        if odds_values[o_type]:
            odds_values[o_type].sort(key=lambda x: x[0])

    return odds_values
