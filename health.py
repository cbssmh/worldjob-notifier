import requests

from config import HEALTHCHECK_URL


def report_success():
    """점검 성공 신호. 신호가 끊기면 Healthchecks.io가 알려 준다.

    감시가 실패해도 알림 기능에는 영향을 주지 않는다.
    """
    if not HEALTHCHECK_URL:
        return
    try:
        requests.get(HEALTHCHECK_URL, timeout=10).raise_for_status()
    except requests.RequestException as e:
        print(f"[WARN] 상태 신호 전송 실패: {type(e).__name__}")
