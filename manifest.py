import math
import re
from pathlib import Path

SIFATLAR = [("360p", 640, 360), ("720p", 1280, 720), ("1080p", 1920, 1080)]
hls = Path(__file__).resolve().parent / "hls"
qatorlar = ["#EXTM3U", "#EXT-X-VERSION:3"]

for nom, eni, boyi in SIFATLAR:
    royxat = (hls / nom / "index.m3u8").read_text()
    juftlar = re.findall(r"#EXTINF:([\d.]+),\s*(\S+\.ts)", royxat)
    tezlik = max((hls / nom / fayl).stat().st_size * 8 / float(vaqt) for vaqt, fayl in juftlar)
    bandwidth = math.ceil(tezlik / 100000) * 100000
    qatorlar.append(f"#EXT-X-STREAM-INF:BANDWIDTH={bandwidth},RESOLUTION={eni}x{boyi}")
    qatorlar.append(f"{nom}/index.m3u8")
    print(f"{nom}: {len(juftlar)} ta qism, {bandwidth / 1e6:.1f} Mbit/s")

(hls / "master.m3u8").write_text("\n".join(qatorlar) + "\n", newline="\n")
print("master.m3u8 yozildi")
