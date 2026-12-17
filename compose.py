import base64
from io import BytesIO

from PIL import Image

import config

# Posisi sama dengan gambar contoh
TEMPLATE = """<!doctype html><style>
  body {{ margin:0; width:1600px; height:900px; overflow:hidden; background:#eef0f4; position:relative; }}
  div {{ position:absolute; overflow:hidden; background:#fff; }}
  img {{ display:block; width:100%; height:100%; }}
  .desktop {{ left:24px; top:50px; width:1280px; height:800px; border-radius:14px;
             box-shadow:0 12px 40px rgba(30,40,60,.14); }}
  .mobile  {{ left:1186px; top:28px; width:390px; height:844px; border-radius:36px;
             box-shadow:0 18px 50px rgba(30,40,60,.26); }}
</style>
<div class="desktop"><img src="data:image/png;base64,{desktop}"></div>
<div class="mobile"><img src="data:image/png;base64,{mobile}"></div>"""


def compose(page, desktop, mobile, path):
    page.set_content(TEMPLATE.format(
        desktop=base64.b64encode(desktop).decode(),
        mobile=base64.b64encode(mobile).decode(),
    ))
    page.evaluate("() => Promise.all([...document.images].map(i => i.decode()))")
    image = Image.open(BytesIO(page.screenshot()))
    if config.FORMAT == "webp":
        image.save(path, "WEBP", quality=95, method=6)
    else:
        image.save(path, "PNG")
