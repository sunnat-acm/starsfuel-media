"""Qo'shiq qidirish va yuklash (faqat ochiq litsenziyali, tijoratda ishlatish mumkin).
Manbalar: Openverse (kalitsiz: Jamendo, Freesound, Wikimedia), Jamendo (JAMENDO_CLIENT_ID bo'lsa).
Kirish: music/requests.txt (har qatorda bitta so'rov). Natija: music/<slug>/ ichida mp3 + CREDITS.md."""
import json, os, re, sys, urllib.parse, urllib.request
UA = {"User-Agent": "starsfuel-music/1.0"}
N = int(os.environ.get("MUSIC_N", "3"))
JID = os.environ.get("JAMENDO_CLIENT_ID", "")

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "track"

def openverse(q):
    u = "https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode(
        {"q": q, "license_type": "commercial", "page_size": 20, "mature": "false"})
    out = []
    for r in json.loads(get(u))["results"]:
        if not r.get("url"):
            continue
        out.append({"title": r.get("title") or "track", "artist": r.get("creator") or "?",
                    "url": r["url"], "page": r.get("foreign_landing_url"), "source": r.get("source"),
                    "license": f'CC {r.get("license","").upper()} {r.get("license_version","")}'.strip(),
                    "license_url": r.get("license_url"), "duration_s": round((r.get("duration") or 0) / 1000),
                    "attribution": r.get("attribution")})
    return out

def jamendo(q):
    if not JID:
        return []
    u = "https://api.jamendo.com/v3.0/tracks/?" + urllib.parse.urlencode(
        {"client_id": JID, "format": "json", "limit": 20, "search": q, "include": "licenses",
         "audioformat": "mp32", "order": "relevance"})
    out = []
    for r in json.loads(get(u))["results"]:
        lic = (r.get("licenses") or {}).get("cc") or {}
        nc = str(lic.get("noncommercial", "true")).lower() == "true"
        if not r.get("audiodownload_allowed") or nc:
            continue
        out.append({"title": r["name"], "artist": r["artist_name"], "url": r["audiodownload"],
                    "page": r.get("shareurl"), "source": "jamendo", "license": "CC (tijoratga ruxsat)",
                    "license_url": r.get("license_ccurl"), "duration_s": r.get("duration"),
                    "attribution": f'"{r["name"]}" by {r["artist_name"]} ({r.get("license_ccurl")})'})
    return out

def run(q):
    d = f"music/{slug(q)}"
    os.makedirs(d, exist_ok=True)
    res = []
    for fn in (jamendo, openverse):
        try:
            res += fn(q)
        except Exception as e:
            print(f"{fn.__name__} xato: {e}")
    # musiqa: 20 s dan uzun, takrorlarsiz
    seen, picked = set(), []
    for r in res:
        k = (r["title"].lower(), r["artist"].lower())
        if k in seen or (r["duration_s"] and r["duration_s"] < 20):
            continue
        seen.add(k); picked.append(r)
        if len(picked) >= N:
            break
    lines = [f"# {q}\n", "Hammasi tijoratda ishlatish mumkin bo'lgan ochiq litsenziyada. "
             "Postda muallifni ko'rsating (CC BY/BY-SA).\n"]
    for i, r in enumerate(picked, 1):
        ext = os.path.splitext(urllib.parse.urlparse(r["url"]).path)[1] or ".mp3"
        if r["source"] == "jamendo" or len(ext) > 5:
            ext = ".mp3"
        fn = f"{i:02d}_{slug(r['title'])}{ext}"
        try:
            data = get(r["url"])
            if len(data) > 45_000_000:
                print("juda katta, o'tkazildi:", r["title"]); continue
            open(f"{d}/{fn}", "wb").write(data)
            r["file"] = fn
            lines.append(f"- **{fn}** — {r['title']} / {r['artist']} · {r['duration_s']} s · {r['license']} · "
                         f"{r['source']}\n  - Kredit: {r['attribution']}\n  - Sahifa: {r['page']}")
            print("OK", fn, r["license"])
        except Exception as e:
            print("yuklanmadi:", r["title"], e)
    if not picked:
        lines.append("Hech narsa topilmadi. Boshqa so'z bilan (janr, kayfiyat: phonk, epic, lofi) qidiring.")
    open(f"{d}/CREDITS.md", "w").write("\n".join(lines) + "\n")
    json.dump(picked, open(f"{d}/results.json", "w"), ensure_ascii=False, indent=1)

qs = sys.argv[1:] or [l.strip() for l in open("music/requests.txt") if l.strip() and not l.startswith("#")]
for q in qs:
    if os.path.exists(f"music/{slug(q)}/CREDITS.md") and not sys.argv[1:]:
        continue
    print("==", q); run(q)
