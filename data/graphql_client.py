"""共用 GraphQL 請求客戶端。"""

from typing import Any, Dict, Optional
import time
import requests

from config import GRAPHQL_URL, HEADERS


def post_graphql(
    operation_name: str,
    query: str,
    variables: Dict[str, Any],
    headers: Optional[Dict[str, str]] = None,
    retries: int = 3,
    timeout: int = 12,
) -> Optional[Dict[str, Any]]:
    """
    發送 GraphQL 請求並回傳完整 JSON。
    失敗時回傳 None。
    """
    payload = {
        "operationName": operation_name,
        "variables": variables,
        "query": query,
    }
    use_headers = headers or HEADERS
    session = requests.Session()

    for attempt in range(retries):
        try:
            resp = session.post(
                GRAPHQL_URL,
                headers=use_headers,
                json=payload,
                timeout=timeout,
            )
            if resp.status_code != 200:
                time.sleep(0.8)
                continue
            data = resp.json()
            if data.get("errors"):
                return data  # 讓呼叫端決定如何處理 errors
            return data
        except Exception:
            time.sleep(0.5)
    return None
