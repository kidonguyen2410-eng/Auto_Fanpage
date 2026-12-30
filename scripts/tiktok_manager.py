"""
Tu dong quet kenh TikTok ca nhan -> Chon video chua dang -> Tai video sach (khong logo)
-> AI chon 1-2 linh kien Shopee phu hop nhat voi noi dung video -> Viet caption tu nhien
-> Dang len Facebook Reels (hoac Video neu > 90s) va luu log chong dang trung.

Cach dung:
  Xem danh sach video tren kenh:   python scripts/tiktok_manager.py --list
  Chay thu 1 video tiep theo:      python scripts/tiktok_manager.py --auto
  Dang that 1 video tiep theo:     python scripts/tiktok_manager.py --auto --live
  Dang 1 link TikTok cu the:       python scripts/tiktok_manager.py "https://www.tiktok.com/..." --live
"""

import os
import sys
import csv
import io
import json
import time
import subprocess
import requests
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env", override=True)

CONFIG_FILE  = ROOT / "config" / "affiliate_config.json"
CATALOG_FILE = ROOT / "config" / "components_catalog.json"
SYNC_LOG     = ROOT / "logs" / "tiktok_synced.json"
VIDEOS_DIR   = ROOT / "assets" / "videos"
VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
(ROOT / "logs").mkdir(exist_ok=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
PAGE_ID      = os.getenv("FACEBOOK_PAGE_ID", "")
PAGE_TOKEN   = os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN", "")
GRAPH        = "https://graph.facebook.com/v19.0"

YTDLP_BIN = ROOT / ".venv" / "Scripts" / "yt-dlp.exe"


# ── CONFIG & LOG ──────────────────────────────────────────────────────

def load_config() -> dict:
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


def load_synced_log() -> list:
    if SYNC_LOG.exists():
        with open(SYNC_LOG, encoding="utf-8") as f:
            try:
                return json.load(f)
            except Exception:
                return []
    return []


def save_synced_log(data: list):
    with open(SYNC_LOG, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_posted_tiktok_ids() -> set:
    """Trả về tập ID các video TikTok đã đăng thật lên Facebook."""
    logs = load_synced_log()
    return {
        str(entry["tiktok_id"])
        for entry in logs
        if not entry.get("dry_run", True) and entry.get("facebook_post_id")
    }


# ── DANH MUC LINH KIEN TU GOOGLE SHEET ────────────────────────────────

def load_catalog(refresh_from_sheet: bool = True) -> list:
    """Đọc danh sách linh kiện từ Google Sheet (nếu mạng OK) hoặc file local."""
    cfg = load_config()
    aff_cfg = cfg.get("affiliate", {})
    sheet_url = aff_cfg.get("google_sheet_csv_url")
    only_shopee = aff_cfg.get("only_shopee", True)

    items = []
    if refresh_from_sheet and sheet_url:
        try:
            r = requests.get(sheet_url, timeout=10)
            if r.status_code == 200 and r.text.strip():
                reader = csv.reader(io.StringIO(r.text))
                for row in reader:
                    if len(row) >= 4 and row[3].strip().startswith("http"):
                        items.append({
                            "name": row[1].strip(),
                            "qty": row[2].strip(),
                            "link": row[3].strip()
                        })
                if items:
                    with open(CATALOG_FILE, "w", encoding="utf-8") as f:
                        json.dump(items, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"  ! Không tải mới được Google Sheet ({e}), dùng bản lưu local.")

    if not items and CATALOG_FILE.exists():
        with open(CATALOG_FILE, encoding="utf-8") as f:
            items = json.load(f)

    # Lọc trùng tên & chỉ lấy link Shopee nếu cấu hình bật
    seen_names = set()
    cleaned = []
    for item in items:
        name = item.get("name", "").strip()
        link = item.get("link", "").strip()
        if not name or not link:
            continue
        if only_shopee and "shopee.vn" not in link.lower():
            continue
        key = name.lower()
        if key not in seen_names:
            seen_names.add(key)
            cleaned.append({"name": name, "link": link})
    return cleaned


# ── 1. QUET KENH TIKTOK TU DONG ───────────────────────────────────────

def fetch_channel_videos(max_videos: int = None) -> list:
    """Quét danh sách video công khai trên kênh TikTok cá nhân bằng yt-dlp."""
    cfg = load_config()
    tk_cfg = cfg["tiktok"]
    channel_id = tk_cfg["channel_id"]
    username = tk_cfg["username"]
    limit = max_videos or tk_cfg.get("max_scan_videos", 30)

    ytdlp_cmd = str(YTDLP_BIN) if YTDLP_BIN.exists() else "yt-dlp"
    cmd = [
        ytdlp_cmd,
        "--impersonate", "chrome",
        "--flat-playlist",
        "--dump-json",
        "--playlist-items", f"1-{limit}",
        f"tiktokuser:{channel_id}"
    ]

    print(f"\n[0/4] Đang quét kênh TikTok @{username} (tối đa {limit} video gần nhất)...")
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    if proc.returncode != 0 and not proc.stdout.strip():
        raise RuntimeError(f"Không quét được kênh TikTok: {proc.stderr.strip()[:300]}")

    videos = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            data = json.loads(line)
            vid_id = str(data.get("id", ""))
            if not vid_id:
                continue
            videos.append({
                "id": vid_id,
                "title": data.get("title", ""),
                "description": data.get("description", ""),
                "duration": data.get("duration") or 0,
                "upload_date": data.get("upload_date", ""),
                "view_count": data.get("view_count") or 0,
                "url": f"https://www.tiktok.com/@{username}/video/{vid_id}"
            })
        except json.JSONDecodeError:
            continue

    print(f"  ✓ Tìm thấy {len(videos)} video trên kênh @{username}.")
    return videos


def get_next_unposted_video(order: str = None) -> dict | None:
    """Lấy 1 video tiếp theo chưa từng đăng lên Facebook."""
    cfg = load_config()
    pick_order = order or cfg["tiktok"].get("pick_order", "newest")
    posted_ids = get_posted_tiktok_ids()
    videos = fetch_channel_videos()

    unposted = [v for v in videos if v["id"] not in posted_ids]
    if not unposted:
        return None

    if pick_order == "oldest":
        unposted.reverse()

    return unposted[0]


# ── 2. TAI VIDEO TIKTOK KHONG LOGO ────────────────────────────────────

def download_tiktok(video_url: str) -> dict | None:
    """Tải video TikTok sạch không logo bằng yt-dlp."""
    import yt_dlp

    print(f"\n[1/4] Đang tải video sạch (không logo) từ TikTok...")
    print(f"      URL: {video_url}")

    ydl_opts = {
        "outtmpl": str(VIDEOS_DIR / "tiktok_%(id)s.%(ext)s"),
        "format": "mp4/best",
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=True)
            video_id = str(info.get("id"))
            video_path = str(VIDEOS_DIR / f"tiktok_{video_id}.mp4")

            result = {
                "id": video_id,
                "title": info.get("title", ""),
                "description": info.get("description", ""),
                "duration": info.get("duration") or 0,
                "channel": info.get("channel", "automation.meme"),
                "video_path": video_path,
                "webpage_url": info.get("webpage_url", video_url)
            }
            print(f"  ✓ Tải thành công: {video_path} ({result['duration']}s)")
            return result
    except Exception as e:
        print(f"  ✗ Lỗi tải TikTok: {e}")
        return None


# ── 3. AI CHON 1-2 LINH KIEN PHU HOP + VIET CAPTION TU NHIEN ─────────

def generate_caption_and_select_links(tiktok_info: dict) -> dict:
    """
    Groq AI đọc nội dung video TikTok, chọn ra 1-2 linh kiện phù hợp nhất
    từ Google Sheet (ưu tiên đúng món xuất hiện/liên quan và hoa hồng tốt),
    rồi viết caption Facebook tự nhiên như người thật.
    """
    from groq import Groq

    cfg = load_config()
    min_links = cfg["affiliate"].get("min_links", 1)
    max_links = cfg["affiliate"].get("max_links", 2)
    catalog = load_catalog(refresh_from_sheet=True)

    print(f"\n[2/4] Groq AI đang phân tích video để chọn {min_links}-{max_links} linh kiện phù hợp & viết caption...")

    clean_desc = (tiktok_info.get("description") or tiktok_info.get("title", "")).strip()
    catalog_lines = "\n".join([f"{i}. {c['name']}" for i, c in enumerate(catalog)])

    client = Groq(api_key=GROQ_API_KEY)
    system_prompt = (
        "Bạn là chủ kênh 'Automation Meme' — kỹ sư tự động hóa / dân DIY điện tử, ESP32, STM32, Drone, RC tại Việt Nam. "
        "Phong cách viết bài: Tự nhiên như người thật chia sẻ với anh em cùng đam mê (xưng 'mình - ae'), "
        "ngắn gọn, có điểm nhấn hài hước hoặc kỹ thuật thật, KHÔNG văn mẫu quảng cáo sáo rỗng. "
        "QUAN TRỌNG: Chỉ trả về JSON hợp lệ."
    )

    user_prompt = f"""
Nội dung/mô tả video TikTok gốc:
"{clean_desc}"

Danh sách linh kiện Shopee trong kho (chọn theo chỉ số index):
{catalog_lines}

Nhiệm vụ:
1. Chọn đúng {min_links} đến {max_links} linh kiện PHÙ HỢP NHẤT với nội dung video ở trên (ưu tiên món giá trị cao / đúng mạch hoặc phụ kiện liên quan tới video; ví dụ video về ESP32 thì chọn Esp32S3/Esp32, video về drone thì chọn Khung F450 / FlySky I6 / BLDC 1000KV / STM32 / Pin 3S / GPS M10...).
2. Viết caption Facebook ngắn gọn, tự nhiên:
   - hook: 1 câu mở đầu gây tò mò hoặc vui vẻ kèm 1 emoji (< 15 từ)
   - body: 2 câu ngắn chia sẻ cảm nhận hoặc chi tiết kỹ thuật thú vị đúng với video
   - cta: 1 câu tự nhiên dẫn dắt ae xem 1-2 món linh kiện chuẩn đã test bên dưới
   - hashtags: 4-5 hashtag đúng chủ đề video

Trả về đúng JSON:
{{
  "selected_indices": [0, 1],
  "hook": "...",
  "body": "...",
  "cta": "...",
  "hashtags": ["#AutomationMeme", "#DIY", "#TuDongHoa", "#Reels"]
}}
"""

    selected_components = []
    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.8,
            max_tokens=1500
        )
        data = json.loads(resp.choices[0].message.content)

        indices = data.get("selected_indices", [])
        for idx in indices:
            if isinstance(idx, int) and 0 <= idx < len(catalog):
                comp = catalog[idx]
                if comp not in selected_components:
                    selected_components.append(comp)
            if len(selected_components) >= max_links:
                break

        if not selected_components and catalog:
            selected_components = catalog[:min_links]

        hook = data.get("hook", f"⚡ {clean_desc[:60]}")
        body = data.get("body", "Món này mình tự vọc và test thực tế rồi, chạy mượt lắm ae ạ!")
        cta = data.get("cta", "Ae nào muốn tự làm thử thì mình để sẵn link linh kiện chuẩn đã test ở dưới nhé:")
        hashtags = data.get("hashtags", ["#AutomationMeme", "#TuDongHoa", "#DIY", "#Reels"])

    except Exception as e:
        print(f"  ! Lỗi gọi Groq AI ({e}), dùng bản dự phòng.")
        selected_components = catalog[:min_links] if catalog else []
        hook = f"⚡ {clean_desc[:80]}"
        body = "Đồ tự chế test thực tế chạy êm ru ae ạ, chia sẻ cho ae cùng đam mê tham khảo!"
        cta = "Link linh kiện chuẩn mình đã test để sẵn bên dưới cho ae cần nhé:"
        hashtags = ["#AutomationMeme", "#TuDongHoa", "#DIY", "#Reels"]

    caption_lines = [
        hook,
        "",
        body,
        "",
        f"🛒 {cta}"
    ]
    for c in selected_components:
        caption_lines.append(f"👉 {c['name']}: {c['link']}")

    caption_lines.append("")
    caption_lines.append(" ".join(hashtags))
    full_caption = "\n".join(caption_lines)

    print(f"  ✓ Đã chọn {len(selected_components)} linh kiện phù hợp:")
    for c in selected_components:
        print(f"    - {c['name']} ({c['link']})")

    return {
        "full_caption": full_caption,
        "components": selected_components
    }


# ── 4. DANG LEN FACEBOOK (REELS <= 90s, VIDEO > 90s) ──────────────────

def publish_to_facebook(video_path: str, caption: str, duration: int = 0, dry_run: bool = False) -> str | None:
    """Đăng video lên Facebook Reels (nếu <= 90s) hoặc Facebook Video (nếu > 90s)."""
    cfg = load_config()
    max_reels_sec = cfg.get("reels", {}).get("max_reels_duration_sec", 90)
    use_reels = (duration <= max_reels_sec)
    mode_label = "Facebook Reels" if use_reels else "Facebook Video (do > 90s)"

    print(f"\n[3/4] Xuất bản lên {mode_label}...")

    if dry_run:
        print("  [DRY RUN — KHÔNG ĐĂNG THẬT]")
        print(f"  File video: {video_path} ({duration}s)")
        print("  --- CAPTION PREVIEW ---")
        print(caption)
        print("  -----------------------")
        return "DRY_RUN_OK"

    file_size = os.path.getsize(video_path)

    if use_reels:
        start_url = f"{GRAPH}/{PAGE_ID}/video_reels"
        print("  - Khởi tạo phiên upload Reels...")
        init_res = requests.post(
            start_url,
            data={"upload_phase": "start", "access_token": PAGE_TOKEN},
            timeout=30
        ).json()

        if "error" in init_res:
            print(f"  ✗ Lỗi khởi tạo Reels: {init_res['error'].get('message')}")
            return None

        video_id = init_res.get("video_id")
        upload_url = init_res.get("upload_url")

        print(f"  - Đang upload video ({file_size // 1024} KB)...")
        with open(video_path, "rb") as f:
            upload_res = requests.post(
                upload_url,
                headers={
                    "Authorization": f"OAuth {PAGE_TOKEN}",
                    "offset": "0",
                    "file_size": str(file_size)
                },
                data=f,
                timeout=180
            ).json()

        if not upload_res.get("success", False):
            print(f"  ✗ Upload thất bại: {upload_res}")
            return None

        print("  - Hoàn tất xuất bản Reels...")
        finish_res = requests.post(
            start_url,
            data={
                "upload_phase": "finish",
                "access_token": PAGE_TOKEN,
                "video_id": video_id,
                "video_state": "PUBLISHED",
                "description": caption
            },
            timeout=30
        ).json()

        if "error" in finish_res or not finish_res.get("success", False):
            print(f"  ✗ Lỗi xuất bản Reels: {finish_res}")
            return None

        print(f"  ✓ ĐĂNG REELS THÀNH CÔNG! Video ID: {video_id}")
        return str(video_id)

    else:
        # Video dài hơn 90s -> dùng Resumable (Chunked) Upload lên Page Video để không bị lỗi file lớn
        video_url = f"https://graph-video.facebook.com/v19.0/{PAGE_ID}/videos"
        print(f"  - Khởi tạo Resumable Upload cho Page Video ({file_size // 1024} KB)...")
        start_res = requests.post(
            video_url,
            data={
                "upload_phase": "start",
                "file_size": str(file_size),
                "access_token": PAGE_TOKEN,
            },
            timeout=60,
        ).json()

        if "error" in start_res or not start_res.get("upload_session_id"):
            print(f"  ✗ Lỗi khởi tạo upload Video: {start_res}")
            return None

        session_id = start_res["upload_session_id"]
        video_id = start_res.get("video_id")
        start_offset = int(start_res["start_offset"])
        end_offset = int(start_res["end_offset"])

        chunk_idx = 0
        with open(video_path, "rb") as f:
            while start_offset < end_offset:
                chunk_idx += 1
                f.seek(start_offset)
                chunk = f.read(end_offset - start_offset)
                pct = int(end_offset * 100 / file_size)
                print(f"  - Upload phần {chunk_idx} ({pct}%)...")
                trans_res = requests.post(
                    video_url,
                    data={
                        "upload_phase": "transfer",
                        "upload_session_id": session_id,
                        "start_offset": str(start_offset),
                        "access_token": PAGE_TOKEN,
                    },
                    files={"video_file_chunk": ("chunk.mp4", chunk, "video/mp4")},
                    timeout=180,
                ).json()

                if "error" in trans_res:
                    print(f"  ✗ Lỗi transfer phần {chunk_idx}: {trans_res['error'].get('message')}")
                    return None

                start_offset = int(trans_res["start_offset"])
                end_offset = int(trans_res["end_offset"])

        print("  - Hoàn tất xuất bản Page Video...")
        finish_res = requests.post(
            video_url,
            data={
                "upload_phase": "finish",
                "upload_session_id": session_id,
                "description": caption,
                "access_token": PAGE_TOKEN,
            },
            timeout=60,
        ).json()

        if "error" in finish_res or not finish_res.get("success", False):
            print(f"  ✗ Lỗi xuất bản Video: {finish_res}")
            return None

        print(f"  ✓ ĐĂNG VIDEO THÀNH CÔNG! Video ID: {video_id}")
        return str(video_id)


# ── 5. DIEU PHOI CHINH ────────────────────────────────────────────────

def run_sync(tiktok_url: str, dry_run: bool = True) -> bool:
    print("=" * 65)
    print("  TIKTOK ➔ FACEBOOK REELS + SHOPEE AFFILIATE (1-2 LINK PHÙ HỢP)")
    print(f"  Thời gian: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print(f"  Chế độ:    {'[DRY RUN — CHƯA ĐĂNG THẬT]' if dry_run else '[LIVE — ĐĂNG THẬT LÊN PAGE]'}")
    print("=" * 65)

    video_info = download_tiktok(tiktok_url)
    if not video_info:
        return False

    content = generate_caption_and_select_links(video_info)

    post_id = publish_to_facebook(
        video_path=video_info["video_path"],
        caption=content["full_caption"],
        duration=video_info["duration"],
        dry_run=dry_run
    )
    if not post_id:
        print("\n✗ Đăng bài thất bại.")
        return False

    # Chỉ lưu vào log khi chạy LIVE (hoặc lưu đánh dấu dry_run=True)
    synced = load_synced_log()
    synced.append({
        "tiktok_id": video_info["id"],
        "tiktok_url": tiktok_url,
        "title": video_info["title"],
        "duration": video_info["duration"],
        "video_path": video_info["video_path"],
        "facebook_post_id": post_id,
        "caption": content["full_caption"],
        "components": content["components"],
        "synced_at": datetime.now().isoformat(),
        "dry_run": dry_run
    })
    save_synced_log(synced)

    print("\n" + "=" * 65)
    print("  HOÀN THÀNH!")
    print(f"  TikTok ID: {video_info['id']}")
    print(f"  Video:     {video_info['video_path']}")
    print(f"  FB Status: {post_id}")
    if not dry_run:
        print(f"  Xem tại:   https://www.facebook.com/{PAGE_ID}/videos/{post_id}")
    print("=" * 65)
    return True


def run_auto_next(dry_run: bool = True, order: str = None) -> bool:
    """Tự động quét kênh TikTok, chọn 1 video chưa đăng tiếp theo và xử lý."""
    next_vid = get_next_unposted_video(order=order)
    if not next_vid:
        print("\n  ✓ Tất cả video quét được trên kênh TikTok đều đã đăng rồi!")
        return False

    print(f"\n  ➔ Video tiếp theo được chọn:")
    print(f"    ID:       {next_vid['id']} ({next_vid['duration']}s | ngày {next_vid['upload_date']})")
    print(f"    Tiêu đề:  {next_vid['title'][:80]}")
    return run_sync(next_vid["url"], dry_run=dry_run)


def list_channel_status():
    """In danh sách video trên kênh TikTok kèm trạng thái đã đăng / chưa đăng."""
    posted_ids = get_posted_tiktok_ids()
    videos = fetch_channel_videos()
    print(f"\nDanh sách video trên kênh (@automation.meme):")
    print("-" * 75)
    for i, v in enumerate(videos, 1):
        status = "ĐÃ ĐĂNG  " if v["id"] in posted_ids else "CHƯA ĐĂNG"
        title = (v["title"] or "").replace("\n", " ")[:48]
        print(f" {i:2d}. [{status}] {v['id']} | {v['duration']:3d}s | {v['upload_date']} | {title}")
    print("-" * 75)
    remaining = sum(1 for v in videos if v["id"] not in posted_ids)
    print(f"Tổng: {len(videos)} video | Đã đăng: {len(videos) - remaining} | Chưa đăng: {remaining}")


if __name__ == "__main__":
    args = sys.argv[1:]
    is_live = "--live" in args
    order = "oldest" if "--oldest" in args else ("newest" if "--newest" in args else None)

    if "--list" in args:
        list_channel_status()
    elif "--auto" in args or not any(a.startswith("http") for a in args):
        ok = run_auto_next(dry_run=not is_live, order=order)
        sys.exit(0 if ok else 1)
    else:
        url = next(a for a in args if a.startswith("http"))
        ok = run_sync(tiktok_url=url, dry_run=not is_live)
        sys.exit(0 if ok else 1)
