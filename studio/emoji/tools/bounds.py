#!/usr/bin/env python3
"""bounds — render every 4th frame and report the real pixel bounding box (catches transformed/animated shapes
that tgcheck cannot see). Telegram: "Objects must not leave the canvas" -> left/top >= 1 and right/bottom <= 510.

  python3 tools/bounds.py out/image_to_pdf/image-to-pdf.json
"""
import asyncio, json, gzip, sys, os
from playwright.async_api import async_playwright
from PIL import Image
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preview import PLAYER, load

PAGE = """<!doctype html><html><head><script src="file://%s"></script><style>body{margin:0;background:transparent}#g{width:512px;height:512px}</style></head>
<body><div id="g"></div><script>window.load=function(d){window.a=lottie.loadAnimation({container:document.getElementById('g'),renderer:'svg',loop:false,autoplay:false,animationData:d});
a.addEventListener('DOMLoaded',function(){window.ready=1})};</script></body></html>"""

async def run(fn):
    open('/tmp/_tgs_bounds.html', 'w').write(PAGE % PLAYER)
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 512, 'height': 512})
        await pg.goto('file:///tmp/_tgs_bounds.html'); await pg.evaluate('d=>load(d)', load(fn)); await pg.wait_for_function('window.ready===1')
        box = [999, 999, 0, 0]
        for f in range(0, 180, 4):
            await pg.evaluate(f'a.goToAndStop({f},true)'); await pg.screenshot(path='/tmp/_tgs_b.png', omit_background=True)
            al = np.array(Image.open('/tmp/_tgs_b.png'))[:, :, 3]; ys, xs = np.nonzero(al > 8)
            if len(xs): box = [min(box[0], xs.min()), min(box[1], ys.min()), max(box[2], xs.max()), max(box[3], ys.max())]
        await b.close()
    ok = box[0] >= 1 and box[1] >= 1 and box[2] <= 510 and box[3] <= 510
    tag = 'OK  ' if ok else 'EDGE'   # EDGE = touches the border: fine for seams of multi-emoji strips/screens, not for single emoji
    print(tag, os.path.basename(fn), 'left/top/right/bottom =', [int(v) for v in box])

if __name__ == '__main__':
    for f in sys.argv[1:]: asyncio.run(run(f))
