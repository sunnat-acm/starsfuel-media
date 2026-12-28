#!/usr/bin/env python3
"""6-emoji LED ticker ("lenta-ekran"): chrome bezel, black panel, amber LED dots, text scrolls right->left
in one-dot steps.  Telegram-safe: LEDs never move – each fixed dot only switches on/off (hold keys);
every tile draws only its own 0..512 slice (no masks, nothing off-canvas).

  python3 examples/led_ticker.py "STARSFUEL *"      (* = star)   -> out/led_ticker/1..6.tgs
"""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from tgskit import *
from PIL import Image, ImageDraw, ImageFont

MSG = sys.argv[1] if len(sys.argv) > 1 else 'STARSFUEL *'
N = 6                       # emojis in the ribbon
PITCH = 512 / 23            # 23 LED columns per emoji -> no column ever falls on a seam
RDOT = 8.2
Y0, Y1 = 8, 504             # bezel
PY0, PY1 = Y0 + 22, Y1 - 22 # panel
CAP_ROWS = 12
OUT = os.path.join(ROOT, 'out', 'led_ticker')

rows_y = []
y = PY0 + PITCH / 2 + 1
while y < PY1 - PITCH / 2 + 2: rows_y.append(y); y += PITCH
NR = len(rows_y)

def bitmap():
    ss = 8
    font = ImageFont.truetype(FONTS['unbounded'], size=int(CAP_ROWS * ss / 0.75))
    parts = MSG.split('*'); gap = 3 * ss
    widths = [font.getbbox(p.strip())[2] if p.strip() else 0 for p in parts]
    star_w = int(CAP_ROWS * ss * 1.05)
    total = sum(widths) + (len(parts) - 1) * (star_w + 2 * gap) + 2 * gap + 4 * ss
    img = Image.new('L', (total, NR * ss), 0); d = ImageDraw.Draw(img)
    x = gap; top = (NR - CAP_ROWS) // 2 * ss
    for n, p in enumerate(parts):
        p = p.strip()
        if p:
            bb = font.getbbox(p); d.text((x - bb[0], top - bb[1]), p, font=font, fill=255); x += widths[n]
        if n < len(parts) - 1:
            x += gap; cx, cy, R_ = x + star_w / 2, top + CAP_ROWS * ss / 2, CAP_ROWS * ss * 0.55
            d.polygon([(cx + (R_ if k % 2 == 0 else R_ * 0.45) * math.cos(math.radians(-90 + k * 36)),
                        cy + (R_ if k % 2 == 0 else R_ * 0.45) * math.sin(math.radians(-90 + k * 36))) for k in range(10)], fill=255)
            x += star_w + gap
    ncols = math.ceil(total / ss); px = img.load()
    lit = set()
    for c in range(ncols):
        for r in range(NR):
            s = sum(px[c * ss + a, r * ss + b] for a in range(ss) for b in range(ss) if c * ss + a < total)
            if s / (ss * ss * 255) > 0.42: lit.add((c, r))
    return lit, ncols

LIT, PC = bitmap()

def tile(k):
    first, last = k == 0, k == N - 1
    bx0, bx1 = (8 if first else 0), (504 if last else 512)
    px0, px1 = (30 if first else 0), (482 if last else 512)
    G_on, unlit = [], []
    for jj in range(23):
        j = k * 23 + jj
        x = (jj + 0.5) * PITCH
        if x - RDOT < px0 or x + RDOT > px1: continue
        for r, y in enumerate(rows_y):
            unlit.append(E(round(x, 1), round(y, 1), RDOT * 2))
            states = [((j + s) % PC, r) in LIT for s in range(PC)]
            if not any(states): continue
            keys, prev = [], None
            for s, on in enumerate(states):
                if on != prev: keys.append((round(s * OP / PC, 2), 100 if on else 0)); prev = on
            keys.append((OP, keys[0][1]))
            g = min(RDOT * 4.2, 2 * min(x - px0, px1 - x, y - PY0, PY1 - y) - 1)   # glow never leaves the canvas
            t = tr(); t['o'] = HOLD(keys)
            G_on.append(gr([gr([E(round(x - 2, 1), round(y - 2, 1), RDOT * 0.9), F('#FFF6D2')]),
                            gr([E(round(x, 1), round(y, 1), RDOT * 2), F('#FF9F2E')]),
                            gr([E(round(x, 1), round(y, 1), round(g, 1)), F('#FF7A14', 30)])], t=t))
    rl, rr_ = (52 if first else 0), (52 if last else 0)
    G = [gr([rr4(px0 + (30 if first else 0), PY0 + 8, px1 - (30 if last else 0), PY0 + 16, 4 if first else 0, 4 if last else 0, 4 if last else 0, 4 if first else 0), F('#FFFFFF', 22)], nm='hl'),
         gr([rr4(px0, PY0, px1, 236, rl, rr_, 0, 0), lgrad([(0, '#FFFFFF'), (1, '#FFFFFF')], (0, PY0), (0, 236), alpha=[(0, 0.15), (1, 0)])], nm='glass')]
    G += G_on
    G.append(gr(unlit + [F('#22170F')], nm='unlit'))
    G.append(gr([rr4(px0, PY0, px1, PY1, rl, rr_, rr_, rl), lgrad([(0, '#0B0D10'), (0.5, '#050607'), (1, '#0B0D10')], (0, PY0), (0, PY1))], nm='panel'))
    G.append(gr([rr4(max(px0 - 4, 0), PY0 - 4, min(px1 + 4, 512), PY1 + 4, 56 if first else 0, 56 if last else 0, 56 if last else 0, 56 if first else 0), F('#15181C')], nm='inner edge'))
    G.append(gr([rr4(bx0, Y0, bx1, Y1, 72 if first else 0, 72 if last else 0, 72 if last else 0, 72 if first else 0), lgrad(CHROME, (0, Y0), (0, Y1))], nm='bezel'))
    return finish(f'LED ticker {k + 1}', [shape_layer('led', G)])

if __name__ == '__main__':
    print('message period', PC, 'columns ->', round(PC * PITCH / 3), 'px/s')
    for k in range(N):
        print(k + 1, save(tile(k), os.path.join(OUT, f'{k + 1}')), 'B')
