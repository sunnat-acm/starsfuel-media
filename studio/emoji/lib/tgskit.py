"""tgskit — StarsFuel animated-emoji (.tgs / Lottie) toolkit.

Everything here produces Telegram-safe Lottie JSON:
  * 512x512, 60 fps, <= 180 frames, looped
  * no masks, no mattes, no gradient strokes, no repeaters, no star shapes, no text layers, no images
  * keep every shape inside 0..512 (use tools/tgcheck.py to verify)

Paths are resolved relative to this file, so the studio works from any checkout:
  ROOT        = studio/emoji
  REPO        = repository root (brand/ lives there)
"""
import json, copy, gzip, math, os
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
FONTS = {
    'rubik': os.path.join(ROOT, 'fonts', 'Rubik-Black.ttf'),            # chunky, labels / icons
    'unbounded': os.path.join(ROOT, 'fonts', 'Unbounded-ExtraBold.ttf'),  # wide, ribbons / banners
    'nunito': os.path.join(ROOT, 'fonts', 'Nunito-Black.ttf'),          # rounded, friendly
}
FONT = FONTS['rubik']
LOGO_JSON = os.path.join(REPO, 'brand', 'logo.json')
LOGO_SVG = os.path.join(REPO, 'brand', 'logo.svg')

OP, FR = 180, 60          # 3 s @ 60 fps

# ------------------------------------------------------------------ brand palette
BRAND = {'terracotta': '#B06750', 'cream': '#FBF4EE', 'dark': '#3A1F16', 'gold': '#F2B544'}
BLUE = ('#8FDBFF', '#2D86F5'); BLUE_D = '#1A5FC8'
ORANGE = ('#FFC266', '#FF6A00'); ORANGE_D = '#B84400'
RED = ('#FF8A7E', '#D21F1F'); RED_D = '#8E0F0F'
GREEN = ('#8BE38F', '#1E9E3E'); GREEN_D = '#11692A'
YELLOW = ('#FFF3A0', '#FFB800'); YELLOW_D = '#B87800'
PURPLE = ('#D2B8FF', '#7A45F0'); PURPLE_D = '#4B22A8'
GOLD = ('#FFF1B0', '#F0A22A'); GOLD_D = '#9A5A10'
TERRA = ('#E39A7C', '#8E4A36'); TERRA_D = '#5E2E20'
PAPER = ('#FFFFFF', '#E4EAF2'); PAPER_D = '#AEBBCB'
METAL = ('#F4F6F8', '#9AA3AE'); METAL_D = '#5F6873'
DARK = ('#4A5668', '#1E2A3A')
CHROME = [(0, '#4E545B'), (0.06, '#E3E7EB'), (0.2, '#AEB4BB'), (0.5, '#6B7178'), (0.8, '#C9CED4'), (0.94, '#F2F4F6'), (1, '#3D4247')]

def hex2(c, a=1):
    c = c.lstrip('#'); return [round(int(c[i:i + 2], 16) / 255, 3) for i in (0, 2, 4)] + [a]
def c3(h): return hex2(h)[:3]
def C(h, a=1): return hex2(h)[:3] + [a]

# ------------------------------------------------------------------ primitives
def st(v): return {'a': 0, 'k': v}
def tr(p=(0, 0), a=(0, 0), s=(100, 100), r=0, o=100):
    return {'ty': 'tr', 'p': st(list(p)), 'a': st(list(a)), 's': st(list(s)), 'r': st(r), 'o': st(o), 'sk': st(0), 'sa': st(0)}
def fl(c, o=100): return {'ty': 'fl', 'c': st(c), 'o': st(o), 'r': 1}
def stroke(c, w, o=100): return {'ty': 'st', 'c': st(c), 'o': st(o), 'w': st(w), 'lc': 2, 'lj': 2}
def lgrad(stops, s, e, alpha=None):
    """linear gradient FILL (gradient strokes are forbidden by Telegram)"""
    k = []
    for off, col in stops: k += [off, *c3(col)]
    if alpha:
        for off, a in alpha: k += [off, a]
    return {'ty': 'gf', 'o': st(100), 'r': 1, 't': 1, 's': st(list(s)), 'e': st(list(e)), 'g': {'p': len(stops), 'k': st(k)}}
def rc(cx, cy, w, h, r): return {'ty': 'rc', 'd': 1, 'p': st([cx, cy]), 's': st([w, h]), 'r': st(r)}
def el(cx, cy, w, h=None): return {'ty': 'el', 'd': 1, 'p': st([cx, cy]), 's': st([w, h if h is not None else w])}
def path(v, i=None, o=None, closed=True):
    n = len(v)
    return {'ty': 'sh', 'ks': st({'c': closed, 'v': v, 'i': i or [[0, 0]] * n, 'o': o or [[0, 0]] * n})}
def gr(items, t=None, nm=''):
    return {'ty': 'gr', 'nm': nm, 'it': list(items) + [t or tr()]}

# short aliases
P = path
E = el
R = rc
def F(c, o=100): return fl(C(c) if isinstance(c, str) else c, o)
def S(c, w, o=100): return stroke(C(c) if isinstance(c, str) else c, w, o)
def G2(pair, y0, y1, x=False):
    return lgrad([(0, pair[0]), (1, pair[1])], (0, y0) if not x else (y0, 0), (0, y1) if not x else (y1, 0))

# ------------------------------------------------------------------ geometry helpers
def rrect_path(x0, y0, x1, y1, r):
    k = 0.5523 * r
    v = [[x0 + r, y0], [x1 - r, y0], [x1, y0 + r], [x1, y1 - r], [x1 - r, y1], [x0 + r, y1], [x0, y1 - r], [x0, y0 + r]]
    i = [[-k, 0], [0, 0], [0, -k], [0, 0], [k, 0], [0, 0], [0, k], [0, 0]]
    o = [[0, 0], [k, 0], [0, 0], [0, k], [0, 0], [-k, 0], [0, 0], [0, -k]]
    return {'c': True, 'v': v, 'i': i, 'o': o}

def rrect(x0, y0, x1, y1, r):
    p = rrect_path(x0, y0, x1, y1, r); return P(p['v'], p['i'], p['o'])

def circle(cx, cy, r): return rrect(cx - r, cy - r, cx + r, cy + r, r)

def rr4(x0, y0, x1, y1, tl=0, tr_=0, br=0, bl=0):
    """rounded rect with an individual radius per corner (0 = square).
    Use it to cut multi-emoji strips/screens into tiles WITHOUT masks: give the
    outer corners a radius and keep the inner (seam) edges square at 0 / 512."""
    v, ii, oo = [], [], []
    def add(p, i_=(0, 0), o_=(0, 0)): v.append([round(p[0], 1), round(p[1], 1)]); ii.append(list(i_)); oo.append(list(o_))
    ka, kb, kc, kd = 0.5523 * tl, 0.5523 * tr_, 0.5523 * br, 0.5523 * bl
    if tl: add((x0 + tl, y0), (-ka, 0))
    else: add((x0, y0))
    if tr_: add((x1 - tr_, y0), (0, 0), (kb, 0)); add((x1, y0 + tr_), (0, -kb))
    else: add((x1, y0))
    if br: add((x1, y1 - br), (0, 0), (0, kc)); add((x1 - br, y1), (kc, 0))
    else: add((x1, y1))
    if bl: add((x0 + bl, y1), (0, 0), (-kd, 0)); add((x0, y1 - bl), (0, kd))
    else: add((x0, y1))
    if tl: add((x0, y0 + tl), (0, 0), (0, -ka))
    return P(v, ii, oo)

def star_pts(cx, cy, r, ri=0.5, rot=-90, n=5):
    """star as a PATH (Lottie 'star shape' is forbidden)"""
    pts = []
    for k in range(2 * n):
        a = math.radians(rot + k * 180 / n); rr = r if k % 2 == 0 else r * ri
        pts.append([round(cx + rr * math.cos(a), 1), round(cy + rr * math.sin(a), 1)])
    return pts

def sparkle_path(r, w=0.22):
    return P([[0, -r], [r * w, -r * w], [r, 0], [r * w, r * w], [0, r], [-r * w, r * w], [-r, 0], [-r * w, -r * w]])

def gold_star(r):
    """glossy Telegram-like star centred at 0,0"""
    outer = P(star_pts(0, 0, r, 0.52)); inner = P(star_pts(0, -r * 0.05, r * 0.62, 0.52))
    return [gr([el(-r * 0.28, -r * 0.38, r * 0.4, r * 0.22), fl([1, 1, 1, 1], 85)], t=tr(p=(-r * 0.28, -r * 0.38), a=(-r * 0.28, -r * 0.38), r=-30), nm='star hl'),
            gr([inner, lgrad([(0, '#FFF1B0'), (1, '#FFC23D')], (0, -r), (0, r)), stroke(c3('#FFD25A') + [1], r * 0.2, 90)], nm='star in'),
            gr([outer, lgrad([(0, '#FFD25A'), (1, '#F08A1C')], (0, -r), (0, r)), stroke(c3('#F5A32A') + [1], r * 0.34)], nm='star')]

# ------------------------------------------------------------------ text -> shapes (Text layers are forbidden)
_font_cache = {}
def text_shapes(text, size, cx, baseline, letter=0.0, font=None):
    """returns (list of 'sh' items, total width). Fonts must be overlap-free (see README) so outlines stroke cleanly."""
    fpath = font or FONT
    if fpath not in _font_cache: _font_cache[fpath] = TTFont(fpath)
    f = _font_cache[fpath]; gs = f.getGlyphSet(); cmap = f.getBestCmap(); upm = f['head'].unitsPerEm
    sc = size / upm
    names = [cmap[ord(ch)] for ch in text]
    widths = [gs[n].width * sc + letter * size for n in names]
    total = sum(widths) - letter * size
    x = cx - total / 2
    items = []
    for n, w in zip(names, widths):
        pen = RecordingPen(); gs[n].draw(pen)
        contours, cur = [], None
        def Pt(p): return [x + p[0] * sc, baseline - p[1] * sc]
        for op, args in pen.value:
            if op == 'moveTo':
                cur = {'v': [Pt(args[0])], 'i': [[0, 0]], 'o': [[0, 0]]}
            elif op == 'lineTo':
                cur['v'].append(Pt(args[0])); cur['i'].append([0, 0]); cur['o'].append([0, 0])
            elif op == 'curveTo':
                c1, c2, e = map(Pt, args); prev = cur['v'][-1]
                cur['o'][-1] = [c1[0] - prev[0], c1[1] - prev[1]]
                cur['v'].append(e); cur['i'].append([c2[0] - e[0], c2[1] - e[1]]); cur['o'].append([0, 0])
            elif op == 'qCurveTo':
                pts = [Pt(a) if a is not None else None for a in args]
                ctrl, end = pts[:-1], pts[-1]
                if end is None: end = [(ctrl[-1][0] + ctrl[0][0]) / 2, (ctrl[-1][1] + ctrl[0][1]) / 2]
                for k, c in enumerate(ctrl):
                    e = end if k == len(ctrl) - 1 else [(c[0] + ctrl[k + 1][0]) / 2, (c[1] + ctrl[k + 1][1]) / 2]
                    prev = cur['v'][-1]
                    c1 = [prev[0] + 2 / 3 * (c[0] - prev[0]), prev[1] + 2 / 3 * (c[1] - prev[1])]
                    c2 = [e[0] + 2 / 3 * (c[0] - e[0]), e[1] + 2 / 3 * (c[1] - e[1])]
                    cur['o'][-1] = [c1[0] - prev[0], c1[1] - prev[1]]
                    cur['v'].append(e); cur['i'].append([c2[0] - e[0], c2[1] - e[1]]); cur['o'].append([0, 0])
            elif op in ('closePath', 'endPath'):
                v = cur['v']
                if len(v) > 1 and abs(v[0][0] - v[-1][0]) < 1e-3 and abs(v[0][1] - v[-1][1]) < 1e-3:
                    cur['i'][0] = cur['i'][-1]; v.pop(); cur['i'].pop(); cur['o'].pop()
                contours.append(cur); cur = None
        for c in contours:
            items.append({'ty': 'sh', 'ks': {'a': 0, 'k': {'c': True, **{k: [[round(a, 2) for a in p] for p in c[k]] for k in ('v', 'i', 'o')}}}})
        x += w
    return items, total

def text(t, size, cx, base, fill, font=None):
    shp, w = text_shapes(t, size, cx, base, font=font)
    return gr(shp + [fill], nm='txt ' + t), w

# ------------------------------------------------------------------ StarsFuel logo (static – never animate the logo itself)
def _set_fill(items, c):
    for it in items:
        if it['ty'] == 'fl': it['c'] = st(c)
        if it.get('it'): _set_fill(it['it'], c)

def badge(cx, cy, size, color='#FFFFFF'):
    """official StarsFuel badge (from brand/logo.json) as a group. Logo design space is 512, badge ~452 wide."""
    lg = json.load(open(LOGO_JSON))
    items = copy.deepcopy(lg['layers'][0]['shapes'])
    _set_fill(items, C(color))
    sc = size / 452 * 100
    return gr(items, t=tr(p=(cx, cy), a=(256, 256), s=(sc, sc)), nm='StarsFuel badge')

# ------------------------------------------------------------------ styling
def body(shape, pair, y0, y1, edge, sw=5, shadow=(6, 12), nm='body'):
    """glossy cartoon body: gradient + darker edge + soft drop shadow (shadow must stay on canvas!)"""
    out = [gr([copy.deepcopy(shape), S(edge, sw, 85), G2(pair, y0, y1)], nm=nm)]
    if shadow: out.append(gr([copy.deepcopy(shape), F('#000000', 22)], t=tr(p=shadow), nm=nm + ' shadow'))
    return out

def gloss(cx, cy, w, h, o=40, r=None):
    return gr([R(cx, cy, w, h, r if r is not None else h / 2), F('#FFFFFF', o)], nm='gloss')

def oval(cx, cy, w, h, rot, color='#FFFFFF', o=70):
    """rotated highlight; anchor = own centre (rotating around 0,0 throws it off the object)"""
    return gr([E(cx, cy, w, h), F(color, o)], t=tr(p=(cx, cy), a=(cx, cy), r=rot), nm='oval')

# ------------------------------------------------------------------ keyframes
_EASE = {'io': ((0.42, 0), (0.58, 1)), 'o': ((0.2, 0), (0.4, 1)), 'i': ((0.6, 0), (0.9, 1)),
         'lin': ((0.001, 0.001), (0.999, 0.999)), 'back': ((0.3, 0), (0.5, 1.5))}

def K(pairs, ease='io', spatial=False):
    """pairs [(frame, value), ...] -> animated property. Explicit easing on every key (no auto-bezier)."""
    pairs = sorted(pairs, key=lambda q: q[0])
    res = []
    for n, (t, v) in enumerate(pairs):
        if res and t <= res[-1]['t']: continue
        v = v if isinstance(v, list) else [v]
        k = {'t': t, 's': v}
        o, i = _EASE[ease]
        if n < len(pairs) - 1:
            if spatial: k.update({'o': {'x': o[0], 'y': o[1]}, 'i': {'x': i[0], 'y': i[1]}, 'to': [0] * len(v), 'ti': [0] * len(v)})
            else: k.update({'o': {'x': [o[0]] * len(v), 'y': [o[1]] * len(v)}, 'i': {'x': [i[0]] * len(v), 'y': [i[1]] * len(v)}})
        res.append(k)
    return {'a': 1, 'k': res}

def HOLD(pairs):
    """step keys (LED style): value jumps, no interpolation"""
    pairs = sorted(pairs, key=lambda q: q[0])
    res = [{'t': t, 's': v if isinstance(v, list) else [v], 'h': 1} for t, v in pairs[:-1]]
    t, v = pairs[-1]; res.append({'t': t, 's': v if isinstance(v, list) else [v]})
    return {'a': 1, 'k': res}

def twice(fn):
    """fn(c) -> pairs for a 90-frame cycle starting at c; returns both cycles (0 and 90)"""
    return fn(0) + fn(90)

def T(p=(0, 0), a=None, s=(100, 100), r=0, o=100, P_=None, S_=None, R_=None, O_=None):
    """transform. NOTE: anchor defaults to p (for shapes drawn in absolute coords).
    For shapes drawn around 0,0 pass a=(0, 0)."""
    t = tr(p=p, a=a if a is not None else p, s=s, r=r, o=o)
    if P_: t['p'] = K(P_, spatial=True)
    if S_: t['s'] = K(S_)
    if R_: t['r'] = K(R_)
    if O_: t['o'] = K(O_)
    return t

def pop(c, d=0, amt=10):
    """squash & stretch hop scale pairs"""
    s = c + d
    return [(c, [100, 100]), (s, [100, 100]), (s + 4, [100 + amt, 100 - amt]), (s + 10, [100 - amt * 0.6, 100 + amt * 0.8]),
            (s + 16, [100 + amt * 0.3, 100 - amt * 0.3]), (s + 22, [100, 100])]

def trim(end_pairs=None, start_pairs=None):
    tm = {'ty': 'tm', 's': st(0), 'e': st(100), 'o': st(0), 'm': 1}
    if start_pairs: tm['s'] = K(start_pairs)
    if end_pairs: tm['e'] = K(end_pairs)
    return tm

def sparkles(spots, color='#FFD54A'):
    """twinkling 4-point sparkles [(x, y, r, t0)] – twice per loop"""
    G = []
    for x, y, r, t0 in spots:
        ps, pr = [], []
        for c in (0, 90):
            b = c + t0
            ps += [(c, [0, 0]), (b, [0, 0]), (b + 8, [100, 100]), (b + 22, [0, 0])]
            pr += [(c, 0), (b, 0), (b + 22, 80)]
        ps.append((180, [0, 0])); pr.append((180, 80))
        G.append(gr([sparkle_path(r), F(color)], t=T(p=(x, y), a=(0, 0), S_=ps, R_=pr), nm='sparkle'))
    return G

# ------------------------------------------------------------------ document
def shape_layer(name, shapes):
    return {'ddd': 0, 'ind': 1, 'ty': 4, 'nm': name, 'sr': 1,
            'ks': {'o': st(100), 'r': st(0), 'p': st([0, 0, 0]), 'a': st([0, 0, 0]), 's': st([100, 100, 100])},
            'ao': 0, 'shapes': shapes, 'ip': 0, 'op': OP, 'st': 0, 'bm': 0}

def finish(name, layers):
    """wrap layers into a Telegram Lottie doc, renumber, round numbers (smaller files)"""
    L = []
    for l in layers:
        l = copy.deepcopy(l); l['ind'] = len(L) + 1; L.append(l)
    an = {'tgs': 1, 'v': '5.5.2', 'fr': FR, 'ip': 0, 'op': OP, 'w': 512, 'h': 512, 'nm': name, 'ddd': 0, 'assets': [], 'layers': L}
    def rnd(o):
        if isinstance(o, float): return round(o, 1) if abs(o) > 2 else round(o, 3)
        if isinstance(o, list): return [rnd(x) for x in o]
        if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
        return o
    return rnd(an)

def save(an, path_no_ext):
    """writes .json (for preview) and .tgs (gzip) side by side; returns tgs size"""
    raw = json.dumps(an, separators=(',', ':')).encode()
    os.makedirs(os.path.dirname(path_no_ext), exist_ok=True)
    open(path_no_ext + '.json', 'wb').write(raw)
    gz = gzip.compress(raw, 9)
    open(path_no_ext + '.tgs', 'wb').write(gz)
    return len(gz)

def ks(p=(0, 0), a=(0, 0), s=(100, 100), r=0, o=100):
    return {'o': o if isinstance(o, dict) else st(o), 'r': r if isinstance(r, dict) else st(r),
            'p': p if isinstance(p, dict) else st(list(p) + [0]), 'a': st(list(a) + [0]),
            's': s if isinstance(s, dict) else st(list(s) + [100])}

def layer(ind, nm, shapes, k=None, ip=0, op=OP):
    return {'ddd': 0, 'ind': ind, 'ty': 4, 'nm': nm, 'sr': 1, 'ks': k or ks(), 'ao': 0, 'shapes': shapes, 'ip': ip, 'op': op, 'st': 0, 'bm': 0}
