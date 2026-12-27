"""
Scheduler tu dong quet kenh TikTok ca nhan (@automation.meme) va dang lan luot
len Facebook Reels + gan 1-2 link Shopee phu hop.

Cach chay:
  python scripts/tiktok_scheduler.py          # Chay theo lich trong config/affiliate_config.json
  python scripts/tiktok_scheduler.py --now    # Dang ngay 1 video roi tiep tuc cho theo lich
"""

import sys
import time
import schedule
import traceback
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from scripts.tiktok_manager import load_config, run_auto_next


def job():
    print(f"\n[{datetime.now().strftime('%d/%m/%Y %H:%M:%S')}] Bắt đầu đồng bộ 1 video TikTok -> Facebook...")
    try:
        ok = run_auto_next(dry_run=False)
        if ok:
            print("  ✓ Hoàn thành đăng video TikTok lên Facebook.")
        else:
            print("  ! Không có video mới hoặc xảy ra lỗi — xem logs/tiktok_synced.json.")
    except Exception as e:
        print(f"  ✗ Lỗi nghiêm trọng: {e}")
        traceback.print_exc()


def main():
    cfg = load_config()
    post_times = cfg.get("reels", {}).get("post_times", ["08:00", "19:30"])
    username = cfg.get("tiktok", {}).get("username", "automation.meme")

    print("=" * 60)
    print(f"  AUTO TIKTOK (@{username}) -> FACEBOOK REELS SCHEDULER")
    print(f"  Lịch đăng mỗi ngày: {', '.join(post_times)}")
    print("  Nhấn Ctrl+C để dừng")
    print("=" * 60)

    for t in post_times:
        schedule.every().day.at(t).do(job)
        print(f"  ✓ Đã đặt lịch: {t} mỗi ngày")

    if "--now" in sys.argv:
        print("\n  [--now] Chạy đăng ngay 1 video...")
        job()

    print("\n  Đang chờ đến giờ đăng bài...")
    while True:
        schedule.run_pending()
        next_run = schedule.next_run()
        if next_run:
            remaining = next_run - datetime.now()
            mins = max(0, int(remaining.total_seconds() // 60))
            print(
                f"\r  Lần chạy tiếp theo: {next_run.strftime('%H:%M')} (còn {mins} phút)    ",
                end="",
                flush=True,
            )
        time.sleep(30)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Scheduler TikTok đã dừng.")
