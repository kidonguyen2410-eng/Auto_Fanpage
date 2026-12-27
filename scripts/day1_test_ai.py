"""
Ngay 1 - Kiem tra Groq API + Pollinations.ai
Stack: Groq/Llama-3.3-70B (caption) + Pollinations (image) = $0/thang
"""

import os
import sys
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

load_dotenv(override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def check(label, ok, detail=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {label}")
    if detail:
        print(f"         {detail}")
    return ok


def call_groq(system: str, user: str) -> dict:
    from groq import Groq
    client = Groq(api_key=GROQ_API_KEY)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user}
        ],
        response_format={"type": "json_object"},
        temperature=0.8,
        max_tokens=1024
    )
    return json.loads(response.choices[0].message.content)


# ── GROQ TESTS ────────────────────────────────────────────

def test_groq_connection():
    print("\n[1] Kiem tra Groq API key...")
    if not GROQ_API_KEY:
        check("GROQ_API_KEY", False, "Chua dien vao .env")
        return False
    try:
        from groq import Groq
        client = Groq(api_key=GROQ_API_KEY)
        client.models.list()
        check("Groq API key hop le", True, f"Model: {GROQ_MODEL}")
        return True
    except Exception as e:
        msg = str(e)
        if "401" in msg or "invalid" in msg.lower():
            check("Groq key", False, "Key sai. Kiem tra lai tai console.groq.com")
        else:
            check("Groq key", False, msg[:120])
        return False


def test_groq_caption():
    print("\n[2] Thu tao caption UAV bang Groq (Llama-3.3-70B)...")
    try:
        result = call_groq(
            system=(
                "You are a Vietnamese content creator for the Facebook Page 'Automation Meme' "
                "about UAV and industrial automation. "
                "Audience: engineers, tech students, drone enthusiasts. "
                "Always respond in Vietnamese. Return valid JSON only."
            ),
            user=(
                "Viet caption Facebook cho chu de: "
                "'PID controller va cach tune drone cho nguoi moi'.\n"
                "Yeu cau:\n"
                "- Dong 1: cau hook gay to mo (khong qua 12 tu)\n"
                "- 2-3 cau giai thich thuc te, co so lieu cu the\n"
                "- CTA phu hop (hoi kinh nghiem hoac keu goi save)\n"
                "- 7 hashtag mix tieng Anh va tieng Viet\n\n"
                "Tra ve JSON:\n"
                '{"caption": "...", "hashtags": ["#tag1", "..."], "hook": "..."}'
            )
        )
        caption = result.get("caption", "")
        ok = check("Tao caption", bool(caption), f"Preview: {caption[:70]}...")
        if ok:
            print(f"\n--- Caption mau cho 'Automation Meme' ---")
            print(caption)
            print("Hashtags:", " ".join(result.get("hashtags", [])))
            print("-" * 42)
        return ok
    except Exception as e:
        check("Tao caption", False, str(e)[:120])
        return False


def test_groq_image_prompt():
    print("\n[3] Thu tao image prompt bang Groq...")
    try:
        result = call_groq(
            system="You are an expert at writing prompts for Flux AI image generation. Return valid JSON only.",
            user=(
                "Create a detailed image prompt for a UAV/drone automation themed post.\n"
                "Style: futuristic technology, dark background, blue/cyan neon accent lights, "
                "cinematic composition, 8k photorealistic. No text in image.\n\n"
                "Return JSON:\n"
                '{"image_prompt": "...", "negative_prompt": "..."}'
            )
        )
        img_prompt = result.get("image_prompt", "")
        check("Tao image prompt", bool(img_prompt), f"Preview: {img_prompt[:70]}...")
        return img_prompt
    except Exception as e:
        check("Tao image prompt", False, str(e)[:120])
        return None


# ── POLLINATIONS TEST ─────────────────────────────────────

def test_pollinations(image_prompt=None):
    print("\n[4] Thu tao anh voi Pollinations.ai (mien phi)...")
    if not image_prompt:
        image_prompt = (
            "autonomous drone hovering over industrial field, "
            "blue cyan neon lights, dark dramatic sky, "
            "futuristic engineering, cinematic, 8k photorealistic"
        )
    url = (
        "https://image.pollinations.ai/prompt/"
        + requests.utils.quote(image_prompt)
        + "?width=512&height=512&model=flux&nologo=true"
    )
    print("         Dang tao anh (10-20s)...")
    try:
        r = requests.get(url, timeout=60)
        if r.status_code == 200 and "image" in r.headers.get("content-type", ""):
            out = Path("assets/templates")
            out.mkdir(parents=True, exist_ok=True)
            path = out / "test_generated.jpg"
            path.write_bytes(r.content)
            size_kb = len(r.content) // 1024
            check("Pollinations.ai", True, f"Da luu: {path} ({size_kb} KB)")
            return str(path)
        else:
            check("Pollinations.ai", False, f"HTTP {r.status_code}")
    except requests.Timeout:
        check("Pollinations.ai", False, "Timeout - kiem tra mang")
    return None


# ── MAIN ─────────────────────────────────────────────────

def main():
    print("=" * 55)
    print("  AUTOMATION MEME - Test: Groq + Pollinations")
    print("  Chi phi: $0/thang | 14.400 req/ngay")
    print("=" * 55)

    print("\n[0] Kiem tra bien moi truong...")
    if not check("GROQ_API_KEY", bool(GROQ_API_KEY), "(chua dien)" if not GROQ_API_KEY else ""):
        print("\n  -> Lay key MIEN PHI tai: https://console.groq.com")
        print("     Dang ky bang Google -> API Keys -> Create API Key")
        sys.exit(1)

    if not test_groq_connection():
        sys.exit(1)

    caption_ok  = test_groq_caption()
    img_prompt  = test_groq_image_prompt() if caption_ok else None
    test_pollinations(img_prompt)

    print("\n" + "=" * 55)
    print("  HOAN THANH NGAY 1!")
    print("  Stack: Groq (Llama 3.3 70B) + Pollinations.ai")
    print("  Mo anh: assets/templates/test_generated.jpg")
    print("  -> San sang sang NGAY 2!")
    print("=" * 55)


if __name__ == "__main__":
    main()
