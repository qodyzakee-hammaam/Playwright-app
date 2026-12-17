import json

from playwright.sync_api import Error


def settle(page):
    # Situs dengan polling/peta tidak pernah idle, jadi beri batas waktu
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Error:
        pass
    page.wait_for_timeout(600)


def goto(page, url):
    response = page.goto(url, wait_until="domcontentloaded", timeout=45000)
    settle(page)
    return response


def new_context(browser, auth=None, **options):
    """Membuat context baru, dengan sesi login bila ada."""
    if not auth:
        return browser.new_context(**options)
    context = browser.new_context(storage_state=auth["state"], **options)
    context.add_init_script(
        """(({origin, session}) => {
            if (location.origin !== origin) return;
            for (const [k, v] of Object.entries(session)) sessionStorage.setItem(k, v);
        })(%s)""" % json.dumps({"origin": auth["origin"], "session": auth["session"]})
    )
    return context
