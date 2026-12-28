#!/usr/bin/env python3
"""preview — render Lottie .json/.tgs files to a PNG contact sheet or a GIF, exactly as Telegram lays them out.

  python3 tools/preview.py png  out.png  --cols 6 --frames 0,45,90  files...      # strip / grid stills
  python3 tools/preview.py gif  out.gif  --cols 5 --size 100        files...      # animated preview

--cols = emojis per row (6 for a 6-emoji ribbon, 5 for a 5x5 screen). Gap between emojis mimics Telegram.
Needs: pip install playwright pillow ; playwright install chromium
Uses studio/tg_icons/lottie.min.js (lottie-web) as the player.
"""
import asyncio, json, gzip, sys, os, argparse
from playwright.async_api import async_playwright
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PLAYER = os.path.normpath(os.path.join(HERE, '..', '..', 'tg_icons', 'lottie.min.js'))

def load(fn):
    raw = open(fn, 'rb').read()
    try: raw = gzip.decompress(raw)
    except OSError: pass
    return json.loads(raw)

HTML = """<!doctype html><html><head><script src="file://%s"></script><style>body{margin:0;background:#0e1621}
#g{display:grid;grid-template-columns:repeat(%d,%dpx);gap:%dpx;padding:%dpx}#g div{width:%dpx;height:%dpx}</style></head>
<body><div id="g"></div><script>
window.A=[];window.load=function(arr){var g=document.getElementById('g');var n=0;arr.forEach(function(d){var e=document.createElement('div');g.appendChild(e);
var a=lottie.loadAnimation({container:e,renderer:'svg',loop:false,autoplay:false,animationData:d});A.push(a);a.addEventListener('DOMLoaded',function(){if(++n==arr.length)window.ready=1})})};
window.go=function(f){A.forEach(function(a){a.goToAndStop(f,true)})};</script></body></html>"""

async def run(mode, out, files, cols, size, gap, frames):
    rows = (len(files) + cols - 1) // cols
    W = cols * size + (cols - 1) * gap + 2 * gap; H = rows * size + (rows - 1) * gap + 2 * gap
    page = '/tmp/_tgs_preview.html'
    open(page, 'w').write(HTML % (PLAYER, cols, size, gap, gap, size, size))
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': W, 'height': H})
        await pg.goto('file://' + page)
        await pg.evaluate('d=>load(d)', [load(f) for f in files]); await pg.wait_for_function('window.ready===1', timeout=120000)
        ims = []
        for f in frames:
            await pg.evaluate(f'go({f})'); await pg.screenshot(path='/tmp/_tgs_frame.png'); ims.append(Image.open('/tmp/_tgs_frame.png').convert('RGB'))
        await b.close()
    if mode == 'gif':
        ims[0].save(out, save_all=True, append_images=ims[1:], duration=33, loop=0)
    else:
        s = Image.new('RGB', (W, H * len(ims)), (14, 22, 33)); [s.paste(im, (0, i * H)) for i, im in enumerate(ims)]; s.save(out)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['png', 'gif']); ap.add_argument('out'); ap.add_argument('files', nargs='+')
    ap.add_argument('--cols', type=int, default=6); ap.add_argument('--size', type=int, default=160); ap.add_argument('--gap', type=int, default=4)
    ap.add_argument('--frames', default='0,45,90,135')
    a = ap.parse_args()
    frames = list(range(0, 180, 2)) if a.mode == 'gif' else [int(x) for x in a.frames.split(',')]
    asyncio.run(run(a.mode, a.out, a.files, a.cols, a.size, a.gap, frames))
