# WorldJob Notifier

선착순으로 마감되는 한정 인원 프로그램(멘토링 등)을 놓치지 않도록, 월드잡 공지사항의 새 글을 Discord로 알려 주는 단일 프로세스 Python 서비스입니다.

## 동작

```text
10분마다 → 게시판 1쪽 읽기 → 처음 보는 글 ID 고르기 → Discord 전송 → '본 글'로 저장 → 성공 신호
```

- 글은 순번이 아니라 고유 ID(`bbscttNo`)로 구분합니다. 글이 삭제돼도 옛 글을 다시 알리지 않습니다.
- 여러 글이 한꺼번에 올라오면 오래된 것부터 모두 보냅니다.
- 전송에 성공한 글만 저장하므로, 실패한 글은 다음 점검에서 다시 보냅니다.
- 처음 실행할 때는 알림 없이 1·2쪽 글을 저장합니다. 이전 버전의 DB가 있으면 마지막 글 이후의 새 글은 보냅니다.

## 고장 감지

모든 사이트 점검에 성공했을 때만 [Healthchecks.io](https://healthchecks.io)에 신호를 보냅니다. 서버가 멈추거나 점검이 계속 실패하면 신호가 끊기고 Healthchecks.io가 알려 줍니다.

- 권장 설정: Period 10분, Grace 30분
- `HEALTHCHECK_URL`을 비우면 감시하지 않습니다. 감시 전송 실패는 알림에 영향을 주지 않습니다.
- 웹훅 주소와 감시 주소는 오류 메시지에 남기지 않습니다.

## 운영 중 겪은 문제

### 같은 글이 두 번 알림

![같은 글이 215번과 214번으로 두 번 전송된 Discord 알림](docs/duplicate-alert.png)

- **현상:** 2026-12-15, 같은 글(`bbscttNo=240362`)이 215번과 214번으로 두 번 전송됐습니다.
- **원인:** 이전 버전은 게시판 순번으로 새 글을 판단했고, 순번은 바뀔 수 있습니다.
- **수정:** 글의 고유 ID를 저장해 판단합니다.

### 서버가 멈춰 점검이 밀림

- **현상:** 메모리 약 500MB인 서버에서 점검이 1시간 넘게 밀린 기록이 있었습니다.
- **원인:** OS의 `dnf-makecache` 작업이 메모리 부족(OOM)으로 종료된 시각이 서버 지표가 끊긴 시각과 겹쳤습니다.
- **조치:** `dnf-makecache.timer`를 끄고, 점검이 멈추면 알 수 있도록 고장 감지를 추가했습니다.

## 실행

Python 3.9 이상.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env   # 값 채우기
python -u app.py
```

## 테스트

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python smoke_test.py   # 실제 게시판에 접속하는 수동 확인
```

## 한계

- 1쪽(일반 글 10개)만 확인합니다. 서버가 오래 멈춘 사이 10개를 넘게 올라오면 놓칠 수 있습니다.
- 게시판 화면 구조가 바뀌면 점검이 실패하며, 코드를 고쳐야 합니다.
- 전송 직후 저장에 실패하면 같은 글이 한 번 더 올 수 있습니다.

## 파일

```text
app.py        시작점
scheduler.py  주기 실행, 사이트별 실패 격리
workflow.py   새 글 판단과 전송 순서
crawler.py    게시판 읽기
db.py         '본 글' 저장(SQLite)
notifier.py   Discord 전송
health.py     성공 신호
```
