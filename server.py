import os
import re
from datetime import datetime
from fastapi import FastAPI, Request
import requests

app = FastAPI()

SAVE_DIR = "photos_from_form"
os.makedirs(SAVE_DIR, exist_ok=True)

url_pattern = re.compile(r'https?://[^\s"\']+')

def extract_urls(obj):
    found = []
    if isinstance(obj, dict):
        for v in obj.values():
            found.extend(extract_urls(v))
    elif isinstance(obj, list):
        for item in obj:
            found.extend(extract_urls(item))
    elif isinstance(obj, str):
        found.extend(url_pattern.findall(obj))
    return found

@app.get("/")
async def root():
    return {"status": "server is running"}

@app.post("/webhook")
async def receive_webhook(request: Request):
    try:
        data = await request.json()
    except Exception:
        raw = await request.body()
        print("Пришёл не JSON:", raw.decode("utf-8", errors="ignore"))
        return {"status": "ok"}

    urls = extract_urls(data)
    downloaded = 0

    for idx, url in enumerate(urls):
        if any(domain in url for domain in ["forms", "disk", "storage.yandexcloud", "avatars.mds.yandex"]):
            try:
                resp = requests.get(url, timeout=20)
                if resp.status_code == 200 and len(resp.content) > 100:
                    content_type = resp.headers.get("Content-Type", "").lower()
                    ext = ".jpg"
                    if "png" in content_type:
                        ext = ".png"
                    elif "webp" in content_type:
                        ext = ".webp"

                    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"photo_{stamp}_{idx + 1}{ext}"
                    filepath = os.path.join(SAVE_DIR, filename)

                    with open(filepath, "wb") as f:
                        f.write(resp.content)

                    downloaded += 1
                    print(f"[+] Сохранено: {filename}")
            except Exception as e:
                print(f"[-] Не удалось скачать {url}: {e}")

    print(f"[i] Заявка обработана. Скачано фоток: {downloaded}")
    return {"status": "ok", "downloaded": downloaded}