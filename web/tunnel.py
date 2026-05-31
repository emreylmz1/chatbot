import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from config import BASE_DIR, WEB_PORT

CLOUDFLARED_PATH = BASE_DIR / "tools" / "cloudflared.exe"
CLOUDFLARED_URL = (
    "https://github.com/cloudflare/cloudflared/releases/latest/download/"
    "cloudflared-windows-amd64.exe"
)


def ensure_cloudflared() -> Path:
    if CLOUDFLARED_PATH.exists():
        return CLOUDFLARED_PATH

    CLOUDFLARED_PATH.parent.mkdir(parents=True, exist_ok=True)
    print("cloudflared indiriliyor (~20 MB)...")
    urllib.request.urlretrieve(CLOUDFLARED_URL, CLOUDFLARED_PATH)
    return CLOUDFLARED_PATH


def is_server_running() -> bool:
    url = f"http://127.0.0.1:{WEB_PORT}/api/status"
    try:
        with urllib.request.urlopen(url, timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def wait_for_server(timeout: float = 30.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if is_server_running():
            return True
        time.sleep(0.5)
    return False


def start_tunnel() -> subprocess.Popen:
    cloudflared = ensure_cloudflared()
    return subprocess.Popen(
        [str(cloudflared), "tunnel", "--url", f"http://127.0.0.1:{WEB_PORT}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )


def read_public_url(proc: subprocess.Popen, timeout: float = 60.0) -> str | None:
    if proc.stdout is None:
        return None

    deadline = time.time() + timeout
    pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")

    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                break
            continue
        sys.stdout.write(line)
        match = pattern.search(line)
        if match:
            return match.group(0)
    return None


def run_public_server(start_server) -> None:
    if is_server_running():
        print("Yerel sunucu zaten çalışıyor.")
    else:
        threading.Thread(target=start_server, daemon=True).start()
        print("Yerel sunucu başlatılıyor...")
        if not wait_for_server():
            print("\nHATA: Sunucu başlatılamadı.")
            print("7860 portu meşgul olabilir. Önce eski terminal pencerelerini kapatın.")
            print("Sonra tekrar: python main.py serve-public")
            sys.exit(1)

    print("İnternet tüneli açılıyor (Cloudflare)...")
    tunnel = start_tunnel()
    public_url = read_public_url(tunnel)

    if not public_url:
        tunnel.terminate()
        print("HATA: Genel link oluşturulamadı.")
        sys.exit(1)

    print("\n" + "=" * 50)
    print("  ARKADAŞINIZ İÇİN LİNK (her yerden erişilir):")
    print(f"  {public_url}")
    print("=" * 50)
    print("\nBu pencere açık kalsın. Kapatırsanız link çalışmaz.")
    print("Durdurmak için Ctrl+C\n")

    try:
        tunnel.wait()
    except KeyboardInterrupt:
        tunnel.terminate()
        print("\nTünel kapatıldı.")
