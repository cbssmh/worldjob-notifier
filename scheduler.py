import json

from apscheduler.schedulers.blocking import BlockingScheduler

from config import CHECK_INTERVAL_MINUTES, SITES_PATH
from health import report_success
from workflow import process_site


def load_sites():
    with open(SITES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def check_sites():
    print("[CHECK] 사이트 점검 시작")
    failed = False

    try:
        sites = load_sites()
    except (OSError, ValueError) as e:
        print(f"[ERROR] sites.json: {e}")
        return

    for site in sites:
        try:
            result = process_site(site)
            print(f"[{result['status'].upper()}] {result['site']}: 새 글 {result['new_count']}건")
        except Exception as e:
            failed = True
            print(f"[ERROR] {site.get('name', '?')}: {e}")

    if sites and not failed:
        report_success()


def start_scheduler():
    scheduler = BlockingScheduler()

    scheduler.add_job(
        check_sites,
        "interval",
        minutes=CHECK_INTERVAL_MINUTES,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )

    print(f"스케줄러 시작: {CHECK_INTERVAL_MINUTES}분마다 점검")
    check_sites()
    scheduler.start()
