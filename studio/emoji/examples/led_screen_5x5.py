#!/usr/bin/env python3
"""25-emoji (5x5) LED screen with the StarsFuel logo: scan-on -> ripple -> glowing logo with shimmer & rays -> star rain.
Telegram-safe (fixed LEDs with hold keys, per-tile geometry, no masks).  -> out/led_screen_5x5/01..25.tgs"""
import sys, os, math, random, io
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from tgskit import *
from PIL import Image
import cairosvg

SIZE = 2560; T = 512; NT = 5
PITCH = 512 / 12; RD = 15.0; NC = 60
STEP = 3; NS = OP // STEP           # LED refresh 20 fps
BEZ = 30
OUT = os.path.join(ROOT, 'out', 'led_screen_5x5')

png = cairosvg.svg2png(url=LOGO_SVG, output_width=1640, output_height=1640)
m = Image.new('L', (SIZE, SIZE), 0); m.paste(Image.open(io.BytesIO(png)).split()[-1], ((SIZE - 1640) // 2, (SIZE - 1640) // 2 - 30))
MW = m.load(); CX, CY = SIZE / 2, SIZE / 2 - 30
rnd = random.Random(7); RAND = [[rnd.random() for _ in range(NC)] for _ in range(NC)]
def logo(x, y): return 0 <= x < SIZE and 0 <= y < SIZE and MW[int(x), int(y)] > 120

def state(i, j, s):
    x, y = (i + 0.5) * PITCH, (j + 0.5) * PITCH; t = s * STEP; L = logo(x, y); d = math.hypot(x - CX, y - CY)
    if t < 36:                                    # scan line
        sy = t / 34 * SIZE
        if abs(y - sy) < PITCH * 0.7: return 'white'
        if y < sy and L: return 'amber'
        if y < sy and RAND[j][i] < 0.025 and s % 4 < 2: return 'terra'
        return None
    if t < 66:                                    # ripple
        rad = (t - 36) / 30 * 1500
        if abs(d - rad) < PITCH * 0.75: return 'white'
        return 'amber' if L else None
    if t < 132:                                   # glow + shimmer + rays
        if L:
            pos = (t - 70) / 50 * 2.6 - 0.3
            return 'white' if abs((x + y) / SIZE - pos) < 0.09 else 'amber'
        if 1000 < d < 1230 and (math.atan2(y - CY, x - CX) / (2 * math.pi) * 14 + (t - 66) * 0.05) % 1 < 0.3: return 'terra'
        return None
    if t < 174:                                   # star rain
        tt = max(0, t - 132 - (RAND[0][i] * 10 + i / NC * 8))
        if logo(x, y - 0.5 * 2600 * (tt / 60) ** 2 * 4) and RAND[j][i] > 0.18:
            return 'white' if RAND[j][i] > 0.9 else 'amber'
    return None

COL = {'amber': ('#FF9F2E', '#FF7A14', '#FFF6D2'), 'white': ('#FFF4D8', '#FFD27A', '#FFFFFF'), 'terra': ('#D9714E', '#B06750', '#F7C6B2')}

def tile(tx, ty):
    top, bot, left, right = ty == 0, ty == NT - 1, tx == 0, tx == NT - 1
    px0, px1 = (BEZ if left else 0), (T - BEZ if right else T)
    py0, py1 = (BEZ if top else 0), (T - BEZ if bot else T)
    on, unlit = [], []
    for jj in range(12):
        for ii in range(12):
            i, j = tx * 12 + ii, ty * 12 + jj
            x, y = (ii + 0.5) * PITCH, (jj + 0.5) * PITCH
            if x - RD < px0 or x + RD > px1 or y - RD < py0 or y + RD > py1: continue
            unlit.append(E(round(x, 1), round(y, 1), RD * 2))
            states = [state(i, j, s) for s in range(NS)]
            g = min(RD * 4.0, 2 * min(x - px0, px1 - x, y - py0, py1 - y) - 1)
            for cname, (core, glow, hot) in COL.items():
                seq = [c == cname for c in states]
                if not any(seq): continue
                keys, prev = [], None
                for s, v in enumerate(seq):
                    if v != prev: keys.append((s * STEP, 100 if v else 0)); prev = v
                keys.append((OP, keys[0][1]))
                t = tr(); t['o'] = HOLD(keys)
                on.append(gr([gr([E(round(x - 3, 1), round(y - 3, 1), RD * 0.9), F(hot)]), gr([E(round(x, 1), round(y, 1), RD * 2), F(core)]),
                              gr([E(round(x, 1), round(y, 1), round(g, 1)), F(glow, 32)])], t=t))
    c = lambda cond: 60 if cond else 0
    G = []
    if ty <= 1:
        gy1 = min(py1, 1100 - ty * T)
        G.append(gr([P([[px0, py0], [px1, py0], [px1, gy1], [px0, gy1]]), lgrad([(0, '#FFFFFF'), (1, '#FFFFFF')], (0, -ty * T + 30), (0, 1100 - ty * T), alpha=[(0, 0.13), (1, 0)])], nm='glass'))
    G += on
    G.append(gr(unlit + [F('#21160F')], nm='unlit'))
    G.append(gr([rr4(px0, py0, px1, py1, c(left and top), c(right and top), c(right and bot), c(left and bot)), F('#060708')], nm='panel'))
    if top or bot or left or right:
        r = lambda cond: 90 if cond else 0
        G.append(gr([rr4(6 if left else 0, 6 if top else 0, T - 6 if right else T, T - 6 if bot else T, r(left and top), r(right and top), r(right and bot), r(left and bot)),
                     lgrad(CHROME, (0, -ty * T), (0, SIZE - ty * T))], nm='bezel'))
    return finish(f'LED screen r{ty + 1}c{tx + 1}', [shape_layer('screen', G)])

if __name__ == '__main__':
    n = 0
    for ty in range(NT):
        for tx in range(NT):
            n += 1; print(n, save(tile(tx, ty), os.path.join(OUT, f'{n:02d}')), 'B')
