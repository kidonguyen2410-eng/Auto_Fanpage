"""
Ngày 1 — Script kiểm tra kết nối Facebook Graph API
Chạy: python scripts/day1_test_facebook.py
"""

import os
import sys
import json
import requests
from dotenv import load_dotenv

load_dotenv()

PAGE_ID    = os.getenv("FACEBOOK_PAGE_ID")
PAGE_TOKEN = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN")
APP_ID     = os.getenv("FACEBOOK_APP_ID")
APP_SECRET = os.getenv("FACEBOOK_APP_SECRET")

GRAPH = "https://graph.facebook.com/v19.0"


def check(label: str, ok: bool, detail: str = ""):
    status = "OK" if ok else "FAIL"
    print(f"  [{status}] {label}")
    if detail:
        print(f"         {detail}")
    return ok


def test_token_info():
    print("\n[1] Kiểm tra token hợp lệ...")
    r = requests.get(f"{GRAPH}/me", params={
        "fields": "id,name",
        "access_token": PAGE_TOKEN
    })
    data = r.json()
    if "error" in data:
        check("Token hợp lệ", False, data["error"]["message"])
        return False
    check("Token hợp lệ", True, f"Kết nối với: {data.get('name')} (id={data.get('id')})")
    return True


def test_page_permissions():
    print("\n[2] Kiểm tra quyền trên Page...")
    r = requests.get(f"{GRAPH}/{PAGE_ID}", params={
        "fields": "id,name,fan_count,access_token",
        "access_token": PAGE_TOKEN
    })
    data = r.json()
    if "error" in data:
        check("Truy cập Page", False, data["error"]["message"])
        return False
    check("Truy cập Page", True, f"{data.get('name')} — {data.get('fan_count', '?')} followers")
    return True


def test_post_text_only():
    print("\n[3] Thử đăng bài text (draft — KHÔNG public)...")
    # Dùng backdated_time để post ở trạng thái không hiện thị
    r = requests.post(f"{GRAPH}/{PAGE_ID}/feed", data={
        "message": "[AUTO TEST] Bài kiểm tra kết nối tự động — vui lòng xóa sau khi kiểm tra.",
        "published": "false",       # unpublished draft
        "access_token": PAGE_TOKEN
    })
    data = r.json()
    if "error" in data:
        check("Đăng bài text", False, data["error"]["message"])
        return None
    post_id = data.get("id")
    check("Đăng bài text (draft)", True, f"Post ID: {post_id}")
    return post_id


def test_upload_photo():
    print("\n[4] Thử upload ảnh mẫu (draft)...")
    sample_url = "https://images.unsplash.com/photo-1490481651871-ab68de25d43d?w=1080"
    r = requests.post(f"{GRAPH}/{PAGE_ID}/photos", data={
        "url": sample_url,
        "caption": "[AUTO TEST] Ảnh kiểm tra kết nối — vui lòng xóa.",
        "published": "false",
        "access_token": PAGE_TOKEN
    })
    data = r.json()
    if "error" in data:
        check("Upload ảnh", False, data["error"]["message"])
        return None
    photo_id = data.get("id")
    check("Upload ảnh (draft)", True, f"Photo ID: {photo_id}")
    return photo_id


def test_exchange_long_lived_token():
    print("\n[5] Kiểm tra Long-lived Token...")
    if not APP_ID or not APP_SECRET:
        check("Long-lived token", False, "APP_ID hoặc APP_SECRET chưa điền trong .env")
        return

    r = requests.get(f"{GRAPH}/oauth/access_token", params={
        "grant_type": "fb_exchange_token",
        "client_id": APP_ID,
        "client_secret": APP_SECRET,
        "fb_exchange_token": PAGE_TOKEN
    })
    data = r.json()
    if "error" in data:
        check("Exchange token", False, data["error"]["message"])
        return
    expires = data.get("expires_in", "không hết hạn")
    check("Long-lived token OK", True, f"Expires in: {expires}s")


def cleanup_test_post(post_id: str):
    if not post_id:
        return
    print(f"\n[6] Xóa bài test (ID: {post_id})...")
    r = requests.delete(f"{GRAPH}/{post_id}", params={"access_token": PAGE_TOKEN})
    data = r.json()
    check("Xóa bài test", data.get("success") is True)


def main():
    print("=" * 55)
    print("  AUTO FANPAGE — Kiểm tra kết nối Facebook Ngày 1")
    print("=" * 55)

    # Kiểm tra biến môi trường
    print("\n[0] Kiểm tra biến môi trường...")
    env_ok = True
    for var in ["FACEBOOK_PAGE_ID", "FACEBOOK_PAGE_ACCESS_TOKEN"]:
        val = os.getenv(var)
        env_ok &= check(f"{var}", bool(val and "YOUR" not in val),
                        "(chưa điền)" if not val else "(vẫn là placeholder)" if "YOUR" in val else "")
    if not env_ok:
        print("\nHay điền đủ thông tin vào file .env trước khi chạy lại.")
        sys.exit(1)

    token_ok = test_token_info()
    if not token_ok:
        print("\nToken không hợp lệ. Kiểm tra lại hướng dẫn lấy token bên dưới.")
        sys.exit(1)

    test_page_permissions()
    post_id = test_post_text_only()
    test_upload_photo()
    test_exchange_long_lived_token()
    cleanup_test_post(post_id)

    print("\n" + "=" * 55)
    print("  Hoàn thành! Nếu tất cả [OK] → sang Ngày 2.")
    print("=" * 55)


if __name__ == "__main__":
    main()
