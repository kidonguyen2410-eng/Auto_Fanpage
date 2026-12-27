"""
Buoc 2: Tao anh bang Pollinations.ai (mien phi, khong can API key)
Luu vao thu muc assets/generated/
"""

import os
import sys
import time
import requests
from pathlib import Path
from datetime import datetime


OUTPUT_DIR = Path("assets/generated")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def create_image(image_prompt: str, topic_id: int = 0, retries: int = 3) -> str | None:
    encoded = requests.utils.quote(image_prompt)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width=1024&height=1024&model=flux&nologo=true&enhance=true"
    )

    filename = f"post_{topic_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    output_path = OUTPUT_DIR / filename

    for attempt in range(1, retries + 1):
        try:
            print(f"  Tao anh (lan {attempt}/{retries})...")
            r = requests.get(url, timeout=90)
            content_type = r.headers.get("content-type", "")

            if r.status_code == 200 and "image" in content_type:
                output_path.write_bytes(r.content)
                size_kb = len(r.content) // 1024
                print(f"  Anh da luu: {output_path} ({size_kb} KB)")
                return str(output_path)

            print(f"  Lan {attempt} that bai: HTTP {r.status_code}")

        except requests.Timeout:
            print(f"  Lan {attempt} timeout")
        except Exception as e:
            print(f"  Lan {attempt} loi: {e}")

        if attempt < retries:
            time.sleep(5 * attempt)

    print("  Khong the tao anh sau nhieu lan thu")
    return None


if __name__ == "__main__":
    prompt = sys.argv[1] if len(sys.argv) > 1 else (
        "autonomous industrial drone flying over smart farm at night, "
        "blue cyan neon lights, dark sky, futuristic technology, "
        "cinematic composition, 8k photorealistic"
    )
    result = create_image(prompt, topic_id=0)
    print(f"Ket qua: {result}")
