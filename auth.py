import re
import shutil
import subprocess
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import Error

import config
from browser import goto, settle

LOGIN_PATHS = ["/login", "/masuk", "/signin", "/sign-in", "/auth/login"]
REGISTER_PATHS = ["/register", "/daftar", "/signup", "/sign-up", "/auth/register"]
PASSWORD = "input[type=password]:visible"


def find_form(page, base, custom, fallbacks, link_text):
    candidates = [custom] if custom else list(fallbacks)
    if not custom:
        goto(page, base)
        try:
            link = page.get_by_role("link", name=link_text).first
            candidates.insert(0, link.get_attribute("href", timeout=2000))
        except Error:
            pass
    for path in filter(None, candidates):
        try:
            goto(page, urljoin(base, path))
        except Error:
            continue
        if page.locator(PASSWORD).count():
            return True
    return False


def value_for(hint, kind):
    if kind == "password":
        return config.PASSWORD
    if kind == "email" or re.search(r"e-?mail", hint):
        return config.EMAIL
    if kind == "tel" or re.search(r"phone|telp|telepon|\bhp\b|whatsapp", hint):
        return config.PHONE
    if kind == "date":
        return "2000-01-01"
    if kind == "number":
        return "25"
    if "user" in hint:
        return config.EMAIL.split("@")[0]
    if re.search(r"name|nama", hint):
        return config.NAME
    return "Demo"


def submit(page):
    form = page.locator("form:has(input[type=password])").first
    scope = form if form.count() else page.locator("body")
    button = scope.locator("button[type=submit]:visible, input[type=submit]:visible").first
    if not button.count():
        names = re.compile(r"masuk|log ?in|sign ?(in|up)|daftar|register|buat akun", re.I)
        button = scope.get_by_role("button", name=names).last
    button.click()
    try:
        page.locator(PASSWORD).first.wait_for(state="hidden", timeout=10000)
    except Error:
        pass
    settle(page)
    return page.locator(PASSWORD).count() == 0


def login(page, base):
    if not find_form(page, base, config.LOGIN_PATH, LOGIN_PATHS, re.compile(r"masuk|log ?in|sign ?in", re.I)):
        return False
    page.locator(
        "input[type=email]:visible, input[name*=email i]:visible, input[name*=user i]:visible, "
        "input[type=text]:visible, input[type=tel]:visible"
    ).first.fill(config.EMAIL)
    page.locator(PASSWORD).first.fill(config.PASSWORD)
    return submit(page)


def register(page, base):
    if not find_form(page, base, config.REGISTER_PATH, REGISTER_PATHS, re.compile(r"daftar|register|sign ?up", re.I)):
        return False
    for field in page.locator("input:visible, textarea:visible, select:visible").all():
        info = field.evaluate(
            """el => ({tag: el.tagName, type: el.type,
                hint: `${el.name} ${el.id} ${el.placeholder || ''} ${el.labels?.[0]?.innerText || ''}`.toLowerCase()})"""
        )
        try:
            if info["tag"] == "SELECT":
                field.select_option(index=1, timeout=3000)
            elif info["type"] in ("checkbox", "radio"):
                field.check(timeout=3000)
            elif info["type"] not in ("submit", "button", "file", "hidden", "search"):
                field.fill(value_for(info["hint"], info["type"]), timeout=3000)
        except Error:
            pass
    submit(page)
    # Banyak situs kembali ke halaman login setelah daftar, jadi dicek lewat login ulang
    return True


def open_real_browser(browser, base):
    """Login di browser biasa (bukan yang diluncurkan Playwright), lalu ambil sesinya."""
    names = ["google-chrome-stable", "google-chrome", "chromium", "chromium-browser", "brave-browser"]
    exe = config.BROWSER_PATH or next(filter(None, map(shutil.which, names)), None)
    if not exe:
        raise SystemExit("Chrome/Chromium tidak ditemukan. Jalankan: sudo apt install chromium")
    profile = Path(".auth/profile").resolve()  # profil terpisah dari profil harian
    process = subprocess.Popen(
        [exe, f"--user-data-dir={profile}", "--remote-debugging-port=9333", "--no-first-run",
         "--no-default-browser-check", urljoin(base, config.LOGIN_PATH or base)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        input("Login di jendela browser sampai masuk ke website, JANGAN ditutup, lalu tekan Enter... ")
        real = browser.browser_type.connect_over_cdp("http://127.0.0.1:9333")
        context = real.contexts[0]
        host = urlsplit(base).netloc.removeprefix("www.")
        page = next((p for p in context.pages if urlsplit(p.url).netloc.removeprefix("www.") == host), None)
        if not page:
            page = context.new_page()
            goto(page, base)
        session = read_session(context, page)
        real.close()
        return session
    finally:
        process.terminate()


def read_session(context, page):
    url = urlsplit(page.url)
    return {
        "state": context.storage_state(indexed_db=True),  # Firebase memakai IndexedDB
        "session": page.evaluate("() => ({...sessionStorage})"),
        "origin": f"{url.scheme}://{url.netloc}",
    }


def authenticate(browser, base, manual):
    """Mengembalikan sesi login, atau None bila berjalan sebagai tamu."""
    if manual:
        return open_real_browser(browser, base)
    if not (config.EMAIL and config.PASSWORD):
        return None
    context = browser.new_context(viewport=config.DESKTOP)
    page = context.new_page()
    try:
        ok = login(page, base)
        if not ok and config.AUTO_REGISTER:
            print("Login gagal, mencoba daftar...")
            if register(page, base):
                context.clear_cookies()
                ok = login(page, base)
        if not ok:
            print("! Login tidak berhasil. Hanya halaman publik yang diambil (coba --manual).")
            return None
        print("✓ Login berhasil")
        return read_session(context, page)
    finally:
        context.close()
