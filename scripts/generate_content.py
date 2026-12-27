"""
Buoc 1: Dung Groq (Llama 3.3 70B) de tao caption + image prompt
tu chu de dau vao.
"""

import os
import json
import sys
from dotenv import load_dotenv

load_dotenv(override=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def load_brand_config() -> dict:
    with open("config/brand_config.json", encoding="utf-8") as f:
        return json.load(f)


def call_groq(system: str, user: str) -> dict:
    from groq import Groq
    client = Groq(api_key=GROQ_API_KEY)
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user}
        ],
        response_format={"type": "json_object"},
        temperature=0.85,
        max_tokens=1200
    )
    return json.loads(resp.choices[0].message.content)


def generate_content(topic: str) -> dict:
    cfg = load_brand_config()
    brand      = cfg["brand"]
    posting    = cfg["posting"]

    # ── Caption ──────────────────────────────────────────
    caption_result = call_groq(
        system=(
            f"Ban la content creator chuyen nghiep cho Facebook Page '{brand['name']}' "
            f"chuyen ve {brand['industry']}. "
            f"Doc gia: {brand['target_audience']}. "
            f"Giong van: {brand['caption_tone']}. "
            f"Ngon ngu: Tieng Viet. "
            "QUAN TRONG: Tra ve JSON hop le, dung dau ngoac kep cho chuoi ky tu."
        ),
        user=(
            f"Viet caption Facebook cho chu de: '{topic}'.\n\n"
            "Yeu cau chinh xac:\n"
            "- Dong 1: 1 cau hook bat dau bang emoji, gay to mo, < 15 tu\n"
            "- Than bai: 2-3 cau ngan, co so lieu/vi du cu the, gia tri thuc te\n"
            "- Dong cuoi: CTA ro rang (hoi kinh nghiem, keu goi save, hoac tag ban be)\n"
            f"- {posting['hashtag_count']} hashtag mix tieng Anh + Viet lien quan den UAV/automation\n"
            f"- Tong: {posting['min_caption_words']}-{posting['max_caption_words']} tu\n\n"
            "Tra ve JSON:\n"
            '{"caption": "noi dung caption day du", '
            '"hashtags": ["#tag1", "#tag2"], '
            '"hook": "cau dau tien"}'
        )
    )

    # ── Image prompt ─────────────────────────────────────
    image_result = call_groq(
        system=(
            "You are an expert at writing detailed prompts for Flux AI image generation. "
            "Create prompts that produce high-quality, professional images. "
            "Return valid JSON only."
        ),
        user=(
            f"Create a detailed Flux AI image prompt for this Vietnamese tech Facebook post:\n"
            f"Topic: {topic}\n"
            f"Brand style: {brand['image_style']}\n\n"
            "Requirements:\n"
            "- Scene: relevant drone/automation/tech equipment, NO text or watermarks\n"
            "- Lighting: dramatic, cinematic, blue/cyan neon accents\n"
            "- Quality: photorealistic, 8k, professional photography\n"
            "- Composition: square 1:1 format, striking visual for social media\n\n"
            "Return JSON:\n"
            '{"image_prompt": "detailed English prompt here", '
            '"negative_prompt": "text, watermark, logo, blurry, cartoon, low quality, person, face"}'
        )
    )

    return {
        "topic":          topic,
        "caption":        caption_result.get("caption", ""),
        "hashtags":       caption_result.get("hashtags", []),
        "hook":           caption_result.get("hook", ""),
        "image_prompt":   image_result.get("image_prompt", ""),
        "negative_prompt": image_result.get("negative_prompt", "")
    }


if __name__ == "__main__":
    topic = sys.argv[1] if len(sys.argv) > 1 else "PID controller cho drone"
    print(f"Dang tao noi dung cho: {topic}\n")
    result = generate_content(topic)
    print("=== CAPTION ===")
    print(result["caption"])
    print("\n=== HASHTAGS ===")
    print(" ".join(result["hashtags"]))
    print("\n=== IMAGE PROMPT ===")
    print(result["image_prompt"])
