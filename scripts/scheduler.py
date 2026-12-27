"""
Scheduler: tu dong chay pipeline luc 07:30 va 19:00 moi ngay.
Chay: python scripts/scheduler.py

De chay ngam (background tren Windows):
  pythonw scripts/scheduler.py
"""

import sys
import time
import schedule
import traceback
from datetime import datetime
from dotenv import load_dotenv

load_dotenv(override=True)

# Gio dang bai (UTC+7)
POST_TIMES = ["07:30", "19:00"]


def job():
    print(f"\n[{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}] Bat dau chay pipeline...")
    try:
        from scripts.pipeline import run_pipeline
        success = run_pipeline(dry_run=False)
        if success:
            print("  Pipeline hoan thanh thanh cong.")
        else:
            print("  Pipeline ket thuc co loi — xem logs/posts_log.json.")
    except Exception as e:
        print(f"  Loi nghiem trong: {e}")
        traceback.print_exc()


def main():
    print("=" * 55)
    print("  AUTOMATION MEME — Scheduler dang chay")
    print(f"  Gio dang bai moi ngay: {', '.join(POST_TIMES)}")
    print("  Nhan Ctrl+C de dung")
    print("=" * 55)

    for t in POST_TIMES:
        schedule.every().day.at(t).do(job)
        print(f"  Da dat lich: {t} moi ngay")

    print("\n  Dang cho den gio dang bai...")

    # Chay luon 1 lan neu truyen --now
    if "--now" in sys.argv:
        print("\n  [--now] Chay pipeline ngay bay gio...")
        job()

    while True:
        schedule.run_pending()
        next_run = schedule.next_run()
        if next_run:
            remaining = next_run - datetime.now()
            mins = int(remaining.total_seconds() // 60)
            print(f"\r  Lan chay tiep theo: {next_run.strftime('%H:%M')} "
                  f"(con {mins} phut)    ", end="", flush=True)
        time.sleep(30)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Scheduler da dung.")
