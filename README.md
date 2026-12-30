# O'z videoservisim (HLS)

Internet tezligiga qarab sifatini o'zi almashtiradigan video pleyer. Video ffmpeg bilan 360p, 720p va 1080p ga bo'linadi, oddiy veb-serverdan beriladi va brauzerda hls.js orqali ochiladi.

Kompyuter tarmoqlari fani, 3-topshiriq.

**Jonli ko'rish:** https://chorshamov.uz/video/

![Pleyer: yuklangan qismlar, tezlik grafigi va manifest](docs/pleyer.png)

## Ishga tushirish

Faqat Python kerak. Tayyor sinov videosi va hls.js repo ichida, internet talab qilinmaydi.

```bash
python -m http.server 8000
```

Keyin brauzerda `http://localhost:8000` ni oching. Windows'da `2-ishga-tushir.bat` ni bossangiz ham bo'ladi.

`index.html` ni fayl sifatida ochmang: brauzer manifestni faqat server orqali yuklaydi.

## O'z videongiz bilan

1. ffmpeg o'rnating. Windows: `winget install Gyan.FFmpeg`, macOS: `brew install ffmpeg`, Ubuntu: `sudo apt install ffmpeg`.
2. Videoni `video.mp4` nomi bilan shu papkaga qo'ying.
3. Windows'da `1-tayyorla.bat`, macOS va Linux'da `./tayyorla.sh` ni ishga tushiring.

## Qanday ishlaydi

1. **ffmpeg** videoni uch sifatda kodlaydi va har birini 4 soniyalik `.ts` qismlarga bo'ladi.
2. **manifest.py** qismlar hajmini o'lchab, `hls/master.m3u8` ni yozadi.
3. **hls.js** har qismning yuklanish tezligini o'lchaydi va keyingisini mos sifatda oladi.

```
hls/
├── master.m3u8        qaysi sifatlar bor
├── 360p/index.m3u8    shu sifat qismlari ro'yxati
│   └── qism_000.ts    4 soniyalik video
├── 720p/
└── 1080p/
```

## Sifat almashishini ko'rish

Chrome'da F12 → **Network** → «No throttling» o'rniga **Slow 4G** yoki **3G** ni tanlang. 10–20 soniyada sifat tushadi, cheklovni olsangiz qaytib ko'tariladi.

## Fayllar

| Fayl | Vazifasi |
| --- | --- |
| `index.html`, `uslub.css`, `pleyer.js` | Pleyer sahifasi |
| `1-tayyorla.bat`, `tayyorla.sh` | Videoni uch sifatga bo'lish |
| `manifest.py` | `master.m3u8` ni yozish |
| `2-ishga-tushir.bat` | Mahalliy serverni ishga tushirish |
| `docs/QOLLANMA.md` | Batafsil qo'llanma va savol-javoblar |

Pleyer [hls.js](https://github.com/video-dev/hls.js) 1.6.10 dan foydalanadi (Apache 2.0 litsenziyasi).
