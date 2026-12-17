import re
from collections import Counter, deque
from urllib.parse import urljoin, urlsplit, urlunsplit

from playwright.sync_api import Error

import config
from browser import goto

# Link yang tidak boleh dibuka (bisa logout atau mengubah data)
DANGER = re.compile(r"log-?out|sign-?out|keluar|delete|destroy|hapus|unsubscribe", re.I)
FILES = re.compile(r"\.(pdf|zip|rar|jpe?g|png|webp|gif|svg|mp4|mp3|docx?|xlsx?|apk|exe|xml|json)$", re.I)


def normalize(href, origin):
    url = urlsplit(urljoin(origin, href))
    if f"{url.scheme}://{url.netloc}" != origin:
        return None
    if FILES.search(url.path) or DANGER.search(f"{url.path}?{url.query}"):
        return None
    fragment = url.fragment if url.fragment.startswith("/") else ""  # hash-router
    return urlunsplit((url.scheme, url.netloc, url.path.rstrip("/") or "/", "", fragment))


def pattern_of(url):
    """/tempat/12 dan /tempat/34 dianggap halaman sejenis."""
    parts = urlsplit(url)
    return re.sub(r"/(\d+|[0-9a-f-]{16,}|[^/]*-\d+)(?=/|$)", "/:id", parts.path, flags=re.I) + parts.fragment


def crawl(context, base):
    page = context.new_page()
    goto(page, base)  # agar redirect domain (mis. ke www) ikut terbaca
    start = urlsplit(page.url)
    origin = f"{start.scheme}://{start.netloc}"
    queue = deque([page.url, *config.EXTRA_PATHS])
    seen, found, patterns = set(), [], Counter()

    while queue and len(found) < config.MAX_PAGES:
        url = normalize(queue.popleft(), origin)
        if not url or url in seen:
            continue
        seen.add(url)
        pattern = pattern_of(url)
        if patterns[pattern] >= config.SAMPLES:
            continue
        try:
            response = goto(page, url)
            if response and response.status >= 400:
                continue
            final = normalize(page.url, origin)
            if not final or final in found:
                continue  # redirect ke halaman yang sudah ada
            found.append(final)
            seen.add(final)
            patterns[pattern] += 1
            print(f"  + {final}")
            queue.extend(page.eval_on_selector_all("a[href]", "els => els.map(a => a.href)"))
        except Error as error:
            print(f"  ! lewati {url}: {str(error).splitlines()[0]}")
    page.close()
    return found
