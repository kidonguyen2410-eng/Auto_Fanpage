"""
Buoc 3: Dang bai len Facebook Fanpage bang Graph API
Upload anh + caption + hashtag
"""

import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv(override=True)

PAGE_ID    = os.getenv("FACEBOOK_PAGE_ID", "")
PAGE_TOKEN = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "")
GRAPH      = "https://graph.facebook.com/v19.0"


def post_to_fanpage(image_path: str, caption: str, hashtags: list) -> str | None:
    """Dang anh + caption len Fanpage trong 1 buoc (don gian, it loi nhat)."""
    full_text = caption + "\n\n" + " ".join(hashtags)

    print(f"  Uploading anh va dang bai: {image_path}")
    with open(image_path, "rb") as f:
        r = requests.post(
            f"{GRAPH}/{PAGE_ID}/photos",
            data={
                "message":      full_text,
                "published":    "true",
                "access_token": PAGE_TOKEN
            },
            files={"source": f},
            timeout=60
        )
    data = r.json()
    if "error" in data:
        print(f"  Loi: {data['error']['message']}")
        return None

    post_id = data.get("post_id") or data.get("id")
    print(f"  Dang bai OK — post_id: {post_id}")
    return post_id


if __name__ == "__main__":
    # Test nhanh voi anh co san
    import glob
    images = glob.glob("assets/generated/*.jpg") + glob.glob("assets/templates/*.jpg")
    if not images:
        print("Khong tim thay anh. Chay create_image.py truoc.")
        sys.exit(1)

    test_image = images[-1]
    test_caption = "[TEST] Bai kiem tra he thong tu dong - vui long xoa sau khi xem."
    test_tags    = ["#AutomationMeme", "#Test"]

    print(f"Dang test voi anh: {test_image}")
    post_id = post_to_fanpage(test_image, test_caption, test_tags)
    if post_id:
        print(f"\nTHANH CONG! Post ID: {post_id}")
        page_url = f"https://www.facebook.com/{PAGE_ID}/posts/{post_id.split('_')[-1]}"
        print(f"Xem tai: {page_url}")
    else:
        print("\nTHAT BAI. Kiem tra token va quyen page.")
