import os
from pathlib import Path

env_file = Path(".env")
if env_file.exists():
    for line in env_file.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def get(key, default=""):
    return os.environ.get(key) or default


URL = get("TARGET_URL")
EMAIL = get("LOGIN_EMAIL")
PASSWORD = get("LOGIN_PASSWORD")
AUTO_REGISTER = get("AUTO_REGISTER").lower() == "true"
NAME = get("REGISTER_NAME", "Akun Demo")
PHONE = get("REGISTER_PHONE", "081234567890")
BROWSER_PATH = get("BROWSER_PATH")
LOGIN_PATH = get("LOGIN_PATH")
REGISTER_PATH = get("REGISTER_PATH")
EXTRA_PATHS = [p.strip() for p in get("EXTRA_PATHS").split(",") if p.strip()]
MAX_PAGES = int(get("MAX_PAGES", "30"))
SAMPLES = int(get("SAMPLES_PER_PATTERN", "2"))
SCALE = float(get("SCALE", "2"))
FORMAT = "png" if get("FORMAT") == "png" else "webp"

# Ukuran mengikuti contoh layout (kanvas 1600x900)
DESKTOP = {"width": 1280, "height": 800}
MOBILE = {"width": 390, "height": 844}
