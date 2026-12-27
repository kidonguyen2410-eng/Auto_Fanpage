"""
Ngày 1 — Tạo Google Sheets Content Calendar tự động
Yêu cầu: Google Service Account JSON đặt tại config/google_service_account.json

Hướng dẫn lấy Service Account:
  1. Vào console.cloud.google.com
  2. Tạo project mới
  3. Bật Google Sheets API + Google Drive API
  4. IAM → Service Accounts → Tạo mới → Download JSON
  5. Đặt file JSON vào config/google_service_account.json
  6. Share Google Sheet với email trong JSON (client_email)

Chạy: python scripts/setup_google_sheets.py --sheet-name "Auto Fanpage Calendar"
"""

import json
import argparse
from datetime import datetime, timedelta

try:
    import gspread
    from google.oauth2.service_account import Credentials
except ImportError:
    print("Chạy: pip install gspread google-auth")
    exit(1)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

HEADERS = [
    "date",
    "time",
    "topic",
    "status",
    "idea_angle",
    "caption",
    "hashtags",
    "image_prompt",
    "image_url",
    "post_id",
    "error_log"
]

STATUS_VALUES = ["pending", "generating", "ready", "posted", "failed", "skipped"]

SAMPLE_ROWS = [
    {
        "date": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
        "time": "09:00",
        "topic": "Ra mắt bộ sưu tập hè 2025",
        "status": "pending",
        "idea_angle": "", "caption": "", "hashtags": "",
        "image_prompt": "", "image_url": "", "post_id": "", "error_log": ""
    },
    {
        "date": (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
        "time": "18:00",
        "topic": "Tips phối đồ đi biển mùa hè",
        "status": "pending",
        "idea_angle": "", "caption": "", "hashtags": "",
        "image_prompt": "", "image_url": "", "post_id": "", "error_log": ""
    },
    {
        "date": (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d"),
        "time": "09:00",
        "topic": "Flash sale cuối tuần giảm 30%",
        "status": "pending",
        "idea_angle": "", "caption": "", "hashtags": "",
        "image_prompt": "", "image_url": "", "post_id": "", "error_log": ""
    }
]


def setup_sheet(sheet_name: str):
    creds = Credentials.from_service_account_file(
        "config/google_service_account.json",
        scopes=SCOPES
    )
    gc = gspread.authorize(creds)

    print(f"Tạo spreadsheet: {sheet_name}...")
    sh = gc.create(sheet_name)

    # Sheet 1: Content Calendar
    ws = sh.get_worksheet(0)
    ws.update_title("Content Calendar")

    # Header row
    ws.append_row(HEADERS)

    # Format header
    ws.format("A1:K1", {
        "backgroundColor": {"red": 0.2, "green": 0.2, "blue": 0.6},
        "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
        "horizontalAlignment": "CENTER"
    })

    # Thêm dữ liệu mẫu
    for row in SAMPLE_ROWS:
        ws.append_row([row[h] for h in HEADERS])

    # Sheet 2: Brand Config
    sh.add_worksheet(title="Brand Config", rows=30, cols=2)
    ws2 = sh.get_worksheet(1)
    ws2.update([
        ["Key", "Value"],
        ["brand_name", "LUNA Fashion"],
        ["industry", "thời trang nữ"],
        ["target_audience", "phụ nữ 22-35 tuổi, yêu thích phong cách tối giản"],
        ["image_style", "clean, minimal, pastel tones, natural light"],
        ["caption_tone", "thân thiện, trẻ trung, có cảm xúc"],
        ["posts_per_day", "2"],
        ["post_times", "09:00,18:00"],
        ["hashtag_count", "7"],
        ["language", "vi"]
    ])

    # Sheet 3: Post Logs
    sh.add_worksheet(title="Post Logs", rows=1000, cols=6)
    ws3 = sh.get_worksheet(2)
    ws3.append_row(["timestamp", "post_id", "topic", "status", "facebook_url", "error"])

    # Chia sẻ với user (optional)
    print(f"\nSpreadsheet ID: {sh.id}")
    print(f"URL: https://docs.google.com/spreadsheets/d/{sh.id}")
    print("\nHãy thêm Spreadsheet ID vào .env:")
    print(f"GOOGLE_SHEET_ID={sh.id}")

    # Lưu ID vào config
    with open("config/sheets_config.json", "w") as f:
        json.dump({"sheet_id": sh.id, "sheet_name": sheet_name}, f, indent=2)

    print("\nHoàn thành! Google Sheets đã sẵn sàng.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet-name", default="Auto Fanpage Calendar")
    args = parser.parse_args()
    setup_sheet(args.sheet_name)


if __name__ == "__main__":
    main()
