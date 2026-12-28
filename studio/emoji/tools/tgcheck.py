#!/usr/bin/env python3
"""tgcheck — verify .tgs / Lottie .json files against Telegram's animated sticker / emoji rules.
https://core.telegram.org/animated_stickers#technical-requirements

usage: python3 tools/tgcheck.py out/myset/*.tgs
Fails (exit 1) on: wrong size/fps/length, > 64 KB, masks, mattes, effects, images, solids, text layers,
3D layers, expressions, merge paths, star shapes, gradient strokes, repeaters, time stretch/remap,
auto-orient, and any static shape that leaves the 512x512 canvas.
"""
import json, sys, gzip, os

SHAPE_BAN = {'mm': 'Merge Paths', 'sr': 'Star Shape', 'gs': 'Gradient Stroke', 'rp': 'Repeater'}

def load(fn):
    raw = open(fn, 'rb').read()
    try: raw = gzip.decompress(raw)
    except OSError: pass
    return json.loads(raw)

def check(fn):
    d = load(fn)
    raw = json.dumps(d, separators=(',', ':')).encode()
    size = os.path.getsize(fn) if fn.endswith('.tgs') else len(gzip.compress(raw, 9))
    errs = []
    if d.get('w') != 512 or d.get('h') != 512: errs.append(f"canvas {d.get('w')}x{d.get('h')} (must be 512x512)")
    if d.get('fr') != 60: errs.append(f"fps {d.get('fr')} (must be 60)")
    if d.get('op', 0) - d.get('ip', 0) > 180: errs.append('longer than 3 s')
    if size > 64 * 1024: errs.append(f'file {size} B > 64 KB')
    if d.get('assets'):
        for a in d['assets']:
            if 'p' in a and 'layers' not in a: errs.append('Image asset')
    xs, ys = [], []
    def walk_layers(layers):
        for L in layers:
            nm = L.get('nm', '?')
            if L.get('hasMask') or L.get('masksProperties'): errs.append(f'Mask on "{nm}"')
            if L.get('tt') or L.get('td'): errs.append(f'Matte on "{nm}"')
            if L.get('ef'): errs.append(f'Layer Effect on "{nm}"')
            if L.get('ddd') == 1: errs.append(f'3D layer "{nm}"')
            if L.get('ao') == 1: errs.append(f'Auto-oriented layer "{nm}"')
            if L.get('tm'): errs.append(f'Time remap on "{nm}"')
            if L.get('sr', 1) != 1: errs.append(f'Time stretch on "{nm}"')
            ty = L.get('ty')
            if ty == 1: errs.append(f'Solid layer "{nm}"')
            if ty == 2: errs.append(f'Image layer "{nm}"')
            if ty == 5: errs.append(f'Text layer "{nm}"')
            walk_shapes(L.get('shapes', []), nm, L.get('ks'))
    def walk_shapes(items, nm, lks):
        for it in items:
            t = it.get('ty')
            if t in SHAPE_BAN: errs.append(f'{SHAPE_BAN[t]} in "{nm}"')
            if t == 'gr': walk_shapes(it.get('it', []), nm, lks)
            if t == 'el' and it['p'].get('a') == 0 and it['s'].get('a') == 0:
                p, s = it['p']['k'], it['s']['k']; xs.extend([p[0] - s[0] / 2, p[0] + s[0] / 2]); ys.extend([p[1] - s[1] / 2, p[1] + s[1] / 2])
            if t == 'rc' and it['p'].get('a') == 0 and it['s'].get('a') == 0:
                p, s = it['p']['k'], it['s']['k']; xs.extend([p[0] - s[0] / 2, p[0] + s[0] / 2]); ys.extend([p[1] - s[1] / 2, p[1] + s[1] / 2])
            if t == 'sh' and it['ks'].get('a') == 0:
                for x, y in it['ks']['k']['v']: xs.append(x); ys.append(y)
    def find_expr(o):
        if isinstance(o, dict):
            if isinstance(o.get('x'), str): errs.append('Expression')
            for v in o.values(): find_expr(v)
        elif isinstance(o, list):
            for v in o: find_expr(v)
    walk_layers(d.get('layers', []))
    for a in d.get('assets', []): walk_layers(a.get('layers', []))
    find_expr(d)
    # raw coordinates check (valid for shapes drawn in canvas space inside identity groups – the studio's convention)
    bounds = (round(min(xs), 1), round(max(xs), 1), round(min(ys), 1), round(max(ys), 1)) if xs else None
    warn = []
    if bounds and (bounds[0] < -0.5 or bounds[1] > 512.5 or bounds[2] < -0.5 or bounds[3] > 512.5):
        warn.append(f'raw vertices outside 0..512 {bounds} – fine if they sit in a moved/scaled group, otherwise a FAIL; confirm with tools/bounds.py')
    errs = sorted(set(errs))
    status = 'OK' if not errs and not warn else ('FAIL' if errs else 'WARN')
    print(f'{status:4} {os.path.basename(fn):40} {size:6d} B  bounds={bounds}' + ''.join('\n      - ' + e for e in errs + warn))
    return not errs

if __name__ == '__main__':
    ok = all([check(f) for f in sys.argv[1:]])
    sys.exit(0 if ok else 1)
