"""
Lay Long-lived Page Token khong het han tu User Token ngan han.
Chay: python scripts/refresh_token.py --user-token TOKEN_TU_GRAPH_EXPLORER
"""

import sys
import os
import json
import argparse
import requests
from dotenv import load_dotenv

load_dotenv(override=True)

APP_ID     = os.getenv("FACEBOOK_APP_ID")
APP_SECRET = os.getenv("FACEBOOK_APP_SECRET")
GRAPH      = "https://graph.facebook.com/v19.0"


def refresh(user_token: str):
    # Buoc 1: Doi short-lived -> long-lived user token (60 ngay)
    print("Dang doi sang long-lived token...")
    r = requests.get(f"{GRAPH}/oauth/access_token", params={
        "grant_type":        "fb_exchange_token",
        "client_id":         APP_ID,
        "client_secret":     APP_SECRET,
        "fb_exchange_token": user_token
    })
    data = r.json()
    if "error" in data:
        print(f"Loi: {data['error']['message']}")
        sys.exit(1)
    long_user_token = data["access_token"]
    expires         = data.get("expires_in", "khong het han")
    print(f"Long-lived user token OK (expires: {expires}s)")

    # Buoc 2: Lay Page Token tu long-lived user token
    print("Dang lay Page Token...")
    r2 = requests.get(f"{GRAPH}/me/accounts", params={
        "access_token": long_user_token,
        "fields": "id,name,access_token"
    })
    pages = r2.json().get("data", [])
    if not pages:
        print("Khong tim thay Page nao.")
        sys.exit(1)

    # Tim dung page theo PAGE_ID trong .env
    page_id = os.getenv("FACEBOOK_PAGE_ID")
    page    = next((p for p in pages if p["id"] == page_id), pages[0])
    new_token = page["access_token"]

    print(f"\nPage: {page['name']} (ID: {page['id']})")
    print(f"Page Token moi: {new_token[:40]}...")

    # Cap nhat .env
    env_path = ".env"
    with open(env_path, encoding="utf-8") as f:
        content = f.read()

    old_token = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "")
    content   = content.replace(old_token, new_token)

    with open(env_path, "w", encoding="utf-8") as f:
        f.write(content)

    print("\n.env da duoc cap nhat voi token moi!")
    print("Page Token nay KHONG het han (long-lived).")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-token", required=True,
                        help="User Token lay tu Graph API Explorer")
    args = parser.parse_args()
    refresh(args.user_token)


if __name__ == "__main__":
    main()
