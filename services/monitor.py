"""一次監控循環的業務流程編排。"""

from datetime import datetime
from typing import Any, Dict, List

from data.odds import get_odds_data
from data.investment import get_investment_data
from data.tce import request_tce_investment
from processing.odds_store import append_odds, append_investment
from processing.money_flow import (
    compute_diff,
    update_overall_investment,
    update_overall_diff,
)
from core.time_utils import get_hk_now


def run_one_monitor_cycle(
    date: str,
    venue: str,
    race_no: int,
    methods: List[str],
    state: Dict[str, Any],
    show_tce: bool = False,
    save_db: bool = False,
) -> bool:
    """
    執行一次：抓資料 → 更新歷史 → 計算 diff / overall。
    成功回傳 True。
    """
    time_now = get_hk_now()

    odds = get_odds_data(date, venue, race_no, methods)
    investments = get_investment_data(date, venue, race_no, methods)

    # 至少要有 WIN 賠率才算成功
    if not odds or not odds.get("WIN"):
        return False

    state["odds_dict"] = append_odds(
        time_now, odds, methods, state["odds_dict"]
    )
    state["investment_dict"] = append_investment(
        time_now,
        investments,
        odds,
        methods,
        state["investment_dict"],
    )
    state["diff_dict"] = compute_diff(
        time_now,
        investments,
        methods,
        state["investment_dict"],
        state["odds_dict"],
        state["diff_dict"],
    )
    state["overall_investment_dict"] = update_overall_investment(
        time_now,
        methods,
        state["investment_dict"],
        state["overall_investment_dict"],
    )
    state["diff_dict"] = update_overall_diff(
        time_now, methods, state["diff_dict"]
    )

    if show_tce:
        existing = state.get("tce_investment_df")
        state["tce_investment_df"] = request_tce_investment(
            date,
            venue,
            race_no,
            time_now=time_now,
            existing_df=existing,
        )

    state["last_update"] = time_now
    return True
