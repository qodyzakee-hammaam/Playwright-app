import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Error, sync_playwright

import config
from auth import authenticate
from browser import goto, new_context
from compose import compose
from crawler import crawl


def slug(url):
    parts = urlsplit(url)
    return re.sub(r"[^a-z0-9]+", "-", parts.path + parts.fragment, flags=re.I).strip("-")[:80] or "beranda"


def shoot(page, url):
    goto(page, url)
    # Scroll untuk memicu lazy-load, lalu kembali ke atas
    page.evaluate("""async () => {
        for (let y = 0; y < Math.min(document.body.scrollHeight, 8000); y += innerHeight) {
            scrollTo({top: y, behavior: 'instant'});
            await new Promise(r => setTimeout(r, 100));
        }
        scrollTo({top: 0, behavior: 'instant'});
        await document.fonts.ready;
    }""")
    try:  # tunggu gambar selesai dimuat
        page.wait_for_function("() => [...document.images].every(i => i.complete)", timeout=8000)
    except Error:
        pass
    page.wait_for_timeout(1000)
    return page.screenshot(animations="disabled")


def capture_all(playwright, browser, urls, auth, folder, canvas):
    if not urls:
        return
    for sub in ("mockup", "desktop", "mobile"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    desktop = new_context(browser, auth, viewport=config.DESKTOP, device_scale_factor=config.SCALE)
    phone = dict(playwright.devices["iPhone 13"])
    phone.pop("default_browser_type", None)
    phone.pop("screen", None)
    phone.update(viewport=config.MOBILE, device_scale_factor=max(config.SCALE, 2))
    mobile = new_context(browser, auth, **phone)
    d, m = desktop.new_page(), mobile.new_page()

    used = set()
    for url in urls:
        name = slug(url)
        while name in used:
            name += "-2"
        used.add(name)
        try:
            a, b = shoot(d, url), shoot(m, url)
            (folder / "desktop" / f"{name}.png").write_bytes(a)
            (folder / "mobile" / f"{name}.png").write_bytes(b)
            compose(canvas, a, b, folder / "mockup" / f"{name}.{config.FORMAT}")
            print(f"  ✓ {name}")
        except Error as error:
            print(f"  ! gagal {url}: {str(error).splitlines()[0]}")
    desktop.close()
    mobile.close()


def main():
    args = sys.argv[1:]
    manual = "--manual" in args
    url = next((a for a in args if not a.startswith("--")), config.URL) or input("Masukkan URL website: ").strip()
    if not url:
        sys.exit("URL wajib diisi")
    if not re.match(r"https?://", url, re.I):
        url = f"https://{url}"
    out = Path("output") / urlsplit(url).netloc.replace(":", "_")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        print("\nMencari halaman publik...")
        guest = browser.new_context(viewport=config.DESKTOP)
        public = crawl(guest, url)
        guest.close()
        if not public:
            sys.exit(f"Tidak ada halaman yang bisa dibuka di {url}")

        auth = authenticate(browser, url, manual)
        private = []
        if auth:
            print("\nMencari halaman setelah login...")
            context = new_context(browser, auth, viewport=config.DESKTOP)
            private = crawl(context, url)
            context.close()

        canvas = browser.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=config.SCALE)
        print("\nMengambil tampilan (tamu)...")
        capture_all(playwright, browser, public, None, out / "tamu", canvas)
        if auth:
            print("\nMengambil tampilan (login)...")
            capture_all(playwright, browser, private, auth, out / "login", canvas)
        browser.close()
    print(f"\nSelesai. Hasil ada di folder {out}")


if __name__ == "__main__":
    main()
