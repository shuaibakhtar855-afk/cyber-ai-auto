import json
import os
import textwrap
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
import boto3
from botocore.config import Config
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)

# This allow-list keeps the account focused on defensive cybersecurity education.
SAFE_TOPICS = [
    "Phishing warning signs",
    "Why multi-factor authentication matters",
    "How to make software updates a habit",
    "Password manager basics",
    "How to check a link before opening it",
    "Why backups protect your important files",
    "Safer public Wi-Fi habits",
    "How to secure your social media account",
    "What to do after a suspicious login alert",
    "Privacy settings everyone should review",
    "How to spot fake job and internship messages",
    "Why you should never share an OTP",
]

PROMPT = """Create one short, original Instagram Reel script for beginner-friendly defensive cybersecurity education.
Return ONLY valid JSON with keys: title, narration, on_screen, caption, hashtags.
Rules: 20-35 seconds of narration; simple English; accurate, calm, non-alarmist; no instructions for breaking into accounts, exploiting systems, evading detection, stealing credentials, malware, or attacking anyone. Give practical protective advice only. Do not claim the topic is trending unless evidence is supplied. Use 4-7 relevant hashtags. Topic: {topic}
"""


def generate_content():
    api_key = os.environ["OPENAI_API_KEY"]
    model = os.environ["OPENAI_MODEL"]
    # Rotate deterministically by day and slot to reduce repeated topics.
    day = datetime.now(timezone.utc).timetuple().tm_yday
    slot = int(os.getenv("REEL_SLOT", "0"))
    topic = SAFE_TOPICS[(day * 3 + slot) % len(SAFE_TOPICS)]
    response = requests.post(
        "https://api.openai.com/v1/responses",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "input": PROMPT.format(topic=topic)},
        timeout=90,
    )
    response.raise_for_status()
    data = response.json()
    chunks = []
    for item in data.get("output", []):
        for part in item.get("content", []):
            if part.get("type") == "output_text":
                chunks.append(part.get("text", ""))
    raw = "\n".join(chunks).strip()
    content = json.loads(raw)
    required = {"title", "narration", "on_screen", "caption", "hashtags"}
    if not required.issubset(content):
        raise ValueError("AI response is missing required fields")
    if not all(isinstance(content[k], str) for k in required):
        raise ValueError("AI response fields must be strings")
    return content


def load_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def render_reel(content, filename):
    # Simple vertical 9:16 branded visual. Silent video is supported; add licensed/original audio later.
    img = Image.new("RGB", (1080, 1920), (7, 18, 38))
    draw = ImageDraw.Draw(img)
    for y in range(1920):
        shade = int(20 + 35 * y / 1920)
        draw.line((0, y, 1080, y), fill=(5, shade, min(90, shade + 35)))
    draw.rounded_rectangle((65, 90, 1015, 1830), radius=48, outline=(45, 180, 210), width=5)
    draw.text((110, 160), "CYBER AI DAILY", font=load_font(44, True), fill=(90, 225, 240))
    draw.text((110, 310), "CYBERSECURITY", font=load_font(34, True), fill=(180, 210, 235))

    title = content["title"][:100]
    y = 450
    for line in textwrap.wrap(title, width=22):
        draw.text((110, y), line, font=load_font(76, True), fill=(255, 255, 255))
        y += 100
    y += 70
    body = content["on_screen"][:420]
    for line in textwrap.wrap(body, width=30):
        draw.text((115, y), line, font=load_font(44), fill=(210, 230, 245))
        y += 66
    draw.rounded_rectangle((110, 1500, 970, 1640), radius=28, fill=(10, 105, 130))
    draw.text((155, 1540), "LEARN • SECURE • STAY AWARE", font=load_font(32, True), fill="white")
    draw.text((110, 1710), "Follow for simple security tips", font=load_font(34), fill=(150, 220, 235))

    poster = OUT / "poster.png"
    img.save(poster)
    import subprocess
    subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-i", str(poster), "-t", "12",
        "-vf", "scale=1080:1920,fps=30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(filename)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def upload_to_r2(video_path):
    account_id = os.environ["R2_ACCOUNT_ID"]
    bucket = os.environ["R2_BUCKET"]
    endpoint = f"https://{account_id}.r2.cloudflarestorage.com"
    client = boto3.client(
        "s3", endpoint_url=endpoint,
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto", config=Config(signature_version="s3v4")
    )
    key = f"reels/{video_path.name}"
    client.upload_file(str(video_path), bucket, key, ExtraArgs={"ContentType": "video/mp4"})
    public_base = os.environ["R2_PUBLIC_BASE_URL"].rstrip("/")
    return f"{public_base}/{key}"


def publish_reel(video_url, caption):
    version = os.environ["META_GRAPH_VERSION"]  # e.g. vXX.X: use a currently supported version from Meta docs
    ig_id = os.environ["IG_USER_ID"]
    token = os.environ["META_PAGE_ACCESS_TOKEN"]
    base = f"https://graph.facebook.com/{version}"
    create = requests.post(
        f"{base}/{ig_id}/media",
        data={"media_type": "REELS", "video_url": video_url,
              "caption": caption, "share_to_feed": "true", "access_token": token},
        timeout=60,
    )
    create.raise_for_status()
    container_id = create.json()["id"]

    # Instagram fetches/processes the public video URL asynchronously.
    for _ in range(30):
        status = requests.get(
            f"{base}/{container_id}",
            params={"fields": "status_code,status", "access_token": token}, timeout=30
        )
        status.raise_for_status()
        state = status.json().get("status_code")
        if state == "FINISHED":
            break
        if state in {"ERROR", "EXPIRED"}:
            raise RuntimeError(f"Instagram media processing failed: {status.json()}")
        time.sleep(10)
    else:
        raise TimeoutError("Instagram media container did not finish in time")

    publish = requests.post(
        f"{base}/{ig_id}/media_publish",
        data={"creation_id": container_id, "access_token": token}, timeout=60
    )
    publish.raise_for_status()
    return publish.json()["id"]


def main():
    content = generate_content()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    video = OUT / f"cyber-reel-{stamp}.mp4"
    render_reel(content, video)
    public_url = upload_to_r2(video)
    caption = f"{content['caption']}\n\n{content['hashtags']}\n\nEducational content only. Practice only in systems you own or have permission to use."
    media_id = publish_reel(public_url, caption)
    print(json.dumps({"status": "published", "media_id": media_id, "video": video.name}))


if __name__ == "__main__":
    main()
