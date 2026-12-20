#!/usr/bin/env python3
"""Image -> PDF single emoji (photo flies into a PDF page, TO badge, sparkles)."""
import json, sys, copy, math, gzip, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from tgskit import *

OP, FR = 180, 60

def kv(t, v, o=(0.33, 0), i=(0.67, 1), last=False):
    v = v if isinstance(v, list) else [v]
    k = {'t': t, 's': v}
    if not last: k.update({'o': {'x': [o[0]] * len(v), 'y': [o[1]] * len(v)}, 'i': {'x': [i[0]] * len(v), 'y': [i[1]] * len(v)}})
    return k
def kp(t, v, o=(0.33, 0), i=(0.67, 1), last=False):
    k = {'t': t, 's': v}
    if not last: k.update({'o': {'x': o[0], 'y': o[1]}, 'i': {'x': i[0], 'y': i[1]}, 'to': [0, 0], 'ti': [0, 0]})
    return k
def cyc(fn):
    """repeat a 90-frame key list twice"""
    out = []
    for c in (0, 90):
        for k in fn(c): out.append(k)
    out.sort(key=lambda q: q['t'])
    res = []
    for q in out:
        if res and q['t'] <= res[-1]['t']: continue
        res.append(q)
    res[-1] = {'t': res[-1]['t'], 's': res[-1]['s']}
    return res

def P(v, i=None, o=None, closed=True): return path(v, i, o, closed)

# ---------------- image icon ----------------
def photo(w, h, r):
    """mountains + sun picture inside a rounded frame, centred at 0,0"""
    G = []
    x0, y0 = -w / 2, -h / 2
    # gloss
    G.append(gr([rc(0, y0 + h * 0.16, w * 0.82, h * 0.12, h * 0.06), fl([1, 1, 1, 1], 35)], nm='gloss'))
    # mountains
    m1 = P([[x0 + w * 0.02, y0 + h * 0.98], [x0 + w * 0.36, y0 + h * 0.48], [x0 + w * 0.62, y0 + h * 0.98]])
    m2 = P([[x0 + w * 0.34, y0 + h * 0.98], [x0 + w * 0.66, y0 + h * 0.36], [x0 + w * 0.98, y0 + h * 0.98]])
    snow = P([[x0 + w * 0.66, y0 + h * 0.36], [x0 + w * 0.72, y0 + h * 0.47], [x0 + w * 0.66, y0 + h * 0.44], [x0 + w * 0.61, y0 + h * 0.47]])
    G.append(gr([snow, fl(hex2('#FFFFFF'), 95)], nm='snow'))
    G.append(gr([m2, lgrad([(0, '#5FD068'), (1, '#1E8E3E')], (0, y0 + h * 0.36), (0, y0 + h))], nm='mountain2'))
    G.append(gr([m1, lgrad([(0, '#8BE38F'), (1, '#2DA84A')], (0, y0 + h * 0.48), (0, y0 + h))], nm='mountain1'))
    # sun
    sun = [gr([el(x0 + w * 0.27, y0 + h * 0.3, w * 0.2, w * 0.2), lgrad([(0, '#FFF3A0'), (1, '#FFB800')], (0, y0 + h * 0.2), (0, y0 + h * 0.4))])]
    G += sun
    # sky
    G.append(gr([rc(0, 0, w, h, r), lgrad([(0, '#8FDBFF'), (1, '#2D86F5')], (0, y0), (0, y0 + h))], nm='sky'))
    return G

def image_icon():
    w = 196
    G = photo(w - 28, w - 28, 26)
    G.append(gr([rc(0, 0, w, w, 40), stroke(hex2('#B9C6D6'), 4), lgrad([(0, '#FFFFFF'), (1, '#E4EAF2')], (0, -w / 2), (0, w / 2))], nm='frame'))
    G.append(gr([rc(6, 12, w, w, 40), fl([0, 0, 0, 1], 22)], nm='shadow'))
    t = tr(p=(132, 196), a=(0, w / 2), r=-9)
    t['p'] = st([132, 196 + w / 2])
    t['s'] = {'a': 1, 'k': cyc(lambda c: [kv(c, [100, 100]), kv(c + 4, [108, 90]), kv(c + 10, [94, 108]), kv(c + 16, [103, 97]), kv(c + 22, [100, 100])])}
    return gr(G, t=t, nm='image icon')

# ---------------- pdf doc ----------------
def pdf_doc():
    w, h, fold = 184, 240, 54
    x0, y0 = -w / 2, -h / 2
    G = []
    # red label with PDF text
    txt, tw = text_shapes('PDF', 62, 0, y0 + h * 0.70 + 22)
    G.append(gr(txt + [fl([1, 1, 1, 1])], nm='pdf text'))
    lab_flash = {'ty': 'fl', 'c': st([1, 1, 1, 1]), 'r': 1, 'o': {'a': 1, 'k': cyc(lambda c: [kv(c + 36, 0), kv(c + 40, 45), kv(c + 56, 0)])}}
    G.append(gr([rc(0, y0 + h * 0.70, w + 34, 82, 18), lab_flash], nm='label flash'))
    G.append(gr([rc(0, y0 + h * 0.70, w + 34, 82, 18), lgrad([(0, '#FF6B5E'), (1, '#D21F1F')], (0, y0 + h * 0.70 - 41), (0, y0 + h * 0.70 + 41))], nm='label'))
    G.append(gr([rc(4, y0 + h * 0.70 + 8, w + 34, 82, 18), fl(hex2('#7A0E0E'), 40)], nm='label shadow'))
    # text lines on the page
    for k, ww in enumerate((0.62, 0.74, 0.5)):
        G.append(gr([rc(x0 + 26 + (w - 52) * ww / 2, y0 + 64 + k * 28, (w - 52) * ww, 12, 6), fl(hex2('#C8D2DE'))]))
    # folded corner
    G.append(gr([P([[w / 2 - fold, y0], [w / 2, y0 + fold], [w / 2 - fold, y0 + fold]]), lgrad([(0, '#E9EEF4'), (1, '#B9C6D6')], (w / 2 - fold, y0), (w / 2, y0 + fold)), stroke(hex2('#AEBBCB'), 3)], nm='fold'))
    page = P([[x0 + 20, y0], [w / 2 - fold, y0], [w / 2, y0 + fold], [w / 2, h / 2 - 20], [w / 2 - 20, h / 2], [x0 + 20, h / 2], [x0, h / 2 - 20], [x0, y0 + 20]],
             i=[[-11, 0], [0, 0], [0, 0], [0, 0], [11, 0], [0, 0], [0, 11], [0, 0]], o=[[0, 0], [0, 0], [0, 0], [0, 11], [0, 0], [-11, 0], [0, 0], [0, -11]])
    G.append(gr([copy.deepcopy(page), stroke(hex2('#B9C6D6'), 4), lgrad([(0, '#FFFFFF'), (1, '#E8EDF3')], (0, y0), (0, h / 2))], nm='page'))
    G.append(gr([page, fl([0, 0, 0, 1], 22)], t=tr(p=(6, 12)), nm='shadow'))
    t = tr(p=(382, 300 + h / 2), a=(0, h / 2), r=7)
    t['s'] = {'a': 1, 'k': cyc(lambda c: [kv(c, [100, 100]), kv(c + 32, [100, 100]), kv(c + 37, [110, 90]), kv(c + 44, [95, 107]), kv(c + 51, [102, 98]), kv(c + 58, [100, 100])])}
    return gr(G, t=t, nm='pdf doc')

# ---------------- flying photo ----------------
def flyer():
    G = photo(64, 52, 10)
    G.append(gr([rc(0, 0, 76, 64, 13), stroke(hex2('#B9C6D6'), 3), fl([1, 1, 1, 1])]))
    t = tr()
    def pk(c):
        return [kp(c, [150, 190], (0.3, 0), (0.6, 1)), kp(c + 8, [168, 150], (0.4, 0), (0.6, 1)), kp(c + 20, [262, 92], (0.4, 0), (0.6, 1)),
                kp(c + 32, [380, 236], (0.5, 0), (0.7, 1)), kp(c + 89, [380, 236])]
    t['p'] = {'a': 1, 'k': cyc(pk)}
    t['s'] = {'a': 1, 'k': cyc(lambda c: [kv(c, [0, 0]), kv(c + 8, [110, 110]), kv(c + 22, [100, 100]), kv(c + 32, [30, 30]), kv(c + 33, [0, 0]), kv(c + 89, [0, 0])])}
    t['r'] = {'a': 1, 'k': cyc(lambda c: [kv(c, [-20]), kv(c + 32, [28]), kv(c + 89, [28])])}
    return gr(G, t=t, nm='flying photo')

# ---------------- TO badge ----------------
def to_badge():
    G = []
    txt, tw = text_shapes('TO', 58, 236, 282)
    G.append(gr(copy.deepcopy(txt) + [fl([1, 1, 1, 1])], nm='to'))
    G.append(gr(txt + [fl(hex2('#8A3A00'), 60)], t=tr(p=(0, 4)), nm='to shadow'))
    # arrow chevron sliding right
    chev = P([[0, -16], [16, 0], [0, 16]], closed=False)
    a = tr(p=(292, 262))
    a['p'] = {'a': 1, 'k': cyc(lambda c: [kp(c, [290, 262]), kp(c + 20, [306, 262]), kp(c + 30, [290, 262]), kp(c + 89, [290, 262])])}
    a['o'] = {'a': 1, 'k': cyc(lambda c: [kv(c, [100]), kv(c + 20, [40]), kv(c + 30, [100]), kv(c + 89, [100])])}
    G.append(gr([chev, stroke([1, 1, 1, 1], 9)], t=a, nm='chevron'))
    G.append(gr([rc(256, 236, 150, 22, 11), fl([1, 1, 1, 1], 40)], nm='pill gloss'))
    G.append(gr([rc(256, 260, 172, 92, 46), stroke(hex2('#FFFFFF'), 6), lgrad([(0, '#FFB23F'), (1, '#FF6A00')], (0, 214), (0, 306))], nm='pill'))
    G.append(gr([rc(260, 268, 172, 92, 46), fl([0, 0, 0, 1], 24)], nm='pill shadow'))
    t = tr(p=(256, 260), a=(256, 260))
    t['s'] = {'a': 1, 'k': cyc(lambda c: [kv(c, [100, 100]), kv(c + 18, [100, 100]), kv(c + 24, [108, 108]), kv(c + 32, [100, 100]), kv(c + 89, [100, 100])])}
    return gr(G, t=t, nm='to badge')

def sparkle(x, y, r, t0):
    sh = [gr([P([[0, -r], [r * 0.22, -r * 0.22], [r, 0], [r * 0.22, r * 0.22], [0, r], [-r * 0.22, r * 0.22], [-r, 0], [-r * 0.22, -r * 0.22]]), fl(hex2('#FFD54A'))])]
    t = tr(p=(x, y))
    t['s'] = {'a': 1, 'k': cyc(lambda c: [kv(c, [0, 0]), kv(c + t0, [0, 0]), kv(c + t0 + 8, [100, 100]), kv(c + t0 + 20, [0, 0]), kv(c + 89, [0, 0])])}
    t['r'] = {'a': 1, 'k': cyc(lambda c: [kv(c, [0]), kv(c + t0, [0]), kv(c + t0 + 20, [70]), kv(c + 89, [70])])}
    return gr(sh, t=t, nm='sparkle')

def build_icon():
    L = []
    def add(nm, shapes):
        L.append(layer(len(L) + 1, nm, shapes, ks()))
    add('sparkles', [sparkle(470, 150, 26, 38), sparkle(300, 150, 16, 44), sparkle(462, 448, 18, 50)])
    add('to', [to_badge()])
    add('flyer', [flyer()])
    add('pdf', [pdf_doc()])
    add('image', [image_icon()])
    an = {'tgs': 1, 'v': '5.5.2', 'fr': FR, 'ip': 0, 'op': OP, 'w': 512, 'h': 512, 'nm': 'Image to PDF', 'ddd': 0, 'assets': [], 'layers': L}
    def rnd(o):
        if isinstance(o, float): return round(o, 1) if abs(o) > 2 else round(o, 3)
        if isinstance(o, list): return [rnd(x) for x in o]
        if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
        return o
    return rnd(an)

if __name__ == '__main__':
    an = build_icon()
    for L in an['layers']:      # 93% so the bounce never touches the canvas edge
        L['ks']['a'] = st([256, 256, 0]); L['ks']['p'] = st([256, 262, 0]); L['ks']['s'] = st([93, 93, 100])
    print(save(an, os.path.join(ROOT, 'out', 'image_to_pdf', 'image-to-pdf')), 'B')

