"""
Ngày 1 — Lấy danh sách Pages và Page Token tự động
Chạy sau khi đã có User Token từ Graph API Explorer:
  python scripts/day1_get_token.py --user-token YOUR_USER_TOKEN
"""

import sys
import json
import argparse
import requests

GRAPH = "https://graph.facebook.com/v19.0"


def get_pages(user_token: str):
    print("\nĐang lấy danh sách Pages bạn quản lý...")
    r = requests.get(f"{GRAPH}/me/accounts", params={
        "access_token": user_token,
        "fields": "id,name,access_token,fan_count,category"
    })
    data = r.json()

    if "error" in data:
        print(f"\nLỗi: {data['error']['message']}")
        print("Kiểm tra lại User Token và quyền pages_show_list, pages_manage_posts")
        sys.exit(1)

    pages = data.get("data", [])
    if not pages:
        print("Không tìm thấy Page nào. Bạn cần là Admin của Page.")
        sys.exit(1)

    print(f"\nTìm thấy {len(pages)} Page:\n")
    for i, page in enumerate(pages):
        print(f"  [{i+1}] {page['name']}")
        print(f"       Page ID     : {page['id']}")
        print(f"       Category    : {page.get('category', '?')}")
        print(f"       Followers   : {page.get('fan_count', '?')}")
        print(f"       Page Token  : {page['access_token'][:40]}...")
        print()

    print("\n" + "="*60)
    print("Chọn Page để copy thông tin vào .env:")
    print("="*60)

    choice = input(f"\nNhập số [1-{len(pages)}]: ").strip()
    try:
        idx = int(choice) - 1
        page = pages[idx]
    except (ValueError, IndexError):
        print("Lựa chọn không hợp lệ.")
        sys.exit(1)

    print(f"\n--- Copy vào file .env ---")
    print(f"FACEBOOK_PAGE_ID={page['id']}")
    print(f"FACEBOOK_PAGE_ACCESS_TOKEN={page['access_token']}")
    print(f"--------------------------")

    # Lưu ra file để tiện dùng
    output = {
        "page_id": page["id"],
        "page_name": page["name"],
        "page_token": page["access_token"]
    }
    with open("config/facebook_page.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print("\nĐã lưu vào config/facebook_page.json")
    print("LƯU Ý: Đừng commit file này lên git!")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-token", required=True,
                        help="User Access Token lấy từ Graph API Explorer")
    args = parser.parse_args()
    get_pages(args.user_token)


if __name__ == "__main__":
    main()
