import requests

from config import DISCORD_WEBHOOK_URL


def send_discord_message(content: str):
    payload = {"content": content, "allowed_mentions": {"parse": []}}

    # requests의 예외 메시지에는 웹훅 주소(비밀값)가 들어가므로 그대로 올리지 않는다.
    try:
        response = requests.post(DISCORD_WEBHOOK_URL, json=payload, timeout=10)
    except requests.RequestException as e:
        raise RuntimeError(f"Discord 연결 실패: {type(e).__name__}") from None

    if not 200 <= response.status_code < 300:
        raise RuntimeError(f"Discord 전송 실패: HTTP {response.status_code}")
