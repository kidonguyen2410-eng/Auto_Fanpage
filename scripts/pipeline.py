"""
Pipeline chinh: doc chu de -> tao content -> tao anh -> dang Facebook
Chay thu cong: python scripts/pipeline.py
Chay tu dong:  python scripts/scheduler.py
"""

import sys
import json
import traceback
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Them thu muc goc vao path de import duoc cac module khac
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env", override=True)

TOPICS_FILE = "config/topics.json"
LOG_FILE    = "logs/posts_log.json"

Path("logs").mkdir(exist_ok=True)


# ── Topic management ──────────────────────────────────────

def load_topics() -> list:
    with open(TOPICS_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_topics(topics: list):
    with open(TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(topics, f, ensure_ascii=False, indent=2)


def get_next_topic(topics: list) -> dict | None:
    for t in topics:
        if t["status"] == "pending":
            return t
    return None


def update_topic_status(topics: list, topic_id: int, status: str, post_id: str = None):
    for t in topics:
        if t["id"] == topic_id:
            t["status"]         = status
            t["scheduled_time"] = datetime.now().isoformat()
            if post_id:
                t["post_id"] = post_id
    save_topics(topics)


# ── Logging ───────────────────────────────────────────────

def append_log(entry: dict):
    logs = []
    if Path(LOG_FILE).exists():
        with open(LOG_FILE, encoding="utf-8") as f:
            try:
                logs = json.load(f)
            except json.JSONDecodeError:
                logs = []
    logs.append(entry)
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


# ── Pipeline steps ────────────────────────────────────────

def step_generate_content(topic: str) -> dict:
    print("\n[Buoc 1] Tao caption + image prompt bang Groq...")
    from scripts.generate_content import generate_content
    result = generate_content(topic)
    if not result.get("caption"):
        raise ValueError("Khong tao duoc caption")
    print(f"  Caption OK ({len(result['caption'].split())} tu)")
    print(f"  Image prompt OK")
    return result


def step_create_image(image_prompt: str, topic_id: int) -> str:
    print("\n[Buoc 2] Tao anh bang Pollinations.ai...")
    from scripts.create_image import create_image
    image_path = create_image(image_prompt, topic_id=topic_id)
    if not image_path:
        raise ValueError("Khong tao duoc anh")
    return image_path


def step_post_facebook(image_path: str, caption: str, hashtags: list) -> str:
    print("\n[Buoc 3] Dang bai len Facebook Fanpage...")
    from scripts.post_facebook import post_to_fanpage
    post_id = post_to_fanpage(image_path, caption, hashtags)
    if not post_id:
        raise ValueError("Dang bai that bai")
    return post_id


# ── Main pipeline ─────────────────────────────────────────

def run_pipeline(dry_run: bool = False) -> bool:
    """
    Chay 1 chu trinh day du.
    dry_run=True: tao content + anh nhung KHONG dang len Facebook.
    """
    started_at = datetime.now().isoformat()
    print("=" * 55)
    print(f"  AUTOMATION MEME — Pipeline bat dau")
    print(f"  {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    if dry_run:
        print("  [DRY RUN — khong dang that]")
    print("=" * 55)

    topics = load_topics()
    topic  = get_next_topic(topics)

    if not topic:
        print("\n  Khong con chu de nao trong hang doi!")
        print("  Them chu de vao config/topics.json roi chay lai.")
        return False

    topic_id   = topic["id"]
    topic_text = topic["topic"]
    print(f"\n  Chu de: {topic_text}")

    log_entry = {
        "topic_id":   topic_id,
        "topic":      topic_text,
        "started_at": started_at,
        "status":     "failed",
        "post_id":    None,
        "error":      None
    }

    try:
        # ── Buoc 1: Tao content ──────────────────────────
        update_topic_status(topics, topic_id, "generating")
        content = step_generate_content(topic_text)

        # ── Buoc 2: Tao anh ──────────────────────────────
        image_path = step_create_image(content["image_prompt"], topic_id)

        # ── Buoc 3: Dang bai ─────────────────────────────
        if dry_run:
            print("\n[Buoc 3] DRY RUN — bo qua dang Facebook")
            print(f"  Caption:\n{content['caption']}")
            print(f"\n  Hashtags: {' '.join(content.get('hashtags', []))}")
            post_id = "DRY_RUN_NO_POST"
        else:
            post_id = step_post_facebook(
                image_path,
                content["caption"],
                content["hashtags"]
            )

        # ── Thanh cong ───────────────────────────────────
        if not dry_run:
            update_topic_status(topics, topic_id, "posted", post_id)
        else:
            update_topic_status(topics, topic_id, "pending")
        log_entry.update({
            "status":       "success" if not dry_run else "dry_run",
            "post_id":      post_id,
            "image_path":   image_path,
            "caption":      content["caption"],
            "hashtags":     content.get("hashtags", []),
            "finished_at":  datetime.now().isoformat()
        })
        append_log(log_entry)

        print("\n" + "=" * 55)
        print("  THANH CONG!")
        print(f"  Post ID: {post_id}")
        print(f"  Anh: {image_path}")
        print("=" * 55)
        return True

    except Exception as e:
        err_msg = str(e)
        print(f"\n  LOI: {err_msg}")
        traceback.print_exc()
        update_topic_status(topics, topic_id, "failed")
        log_entry["error"] = err_msg
        append_log(log_entry)
        return False


if __name__ == "__main__":
    dry = "--dry-run" in sys.argv
    success = run_pipeline(dry_run=dry)
    sys.exit(0 if success else 1)
