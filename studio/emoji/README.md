# StarsFuel Emoji Studio

Telegram uchun animatsiyali **custom emoji** va **stiker** (`.tgs`) yasash studiyasi.
Hammasi koddan quriladi: Python → Lottie JSON → gzip → `.tgs`. After Effects kerak emas.

```
studio/emoji/
├── lib/tgskit.py          # kutubxona: shakllar, gradient, matn→shakl, logo, animatsiya kalitlari, saqlash
├── tools/tgcheck.py       # Telegram qoidalariga tekshiruv (har yuklashdan oldin MAJBURIY)
├── tools/bounds.py        # har kadrni chizib, real chegarani o'lchaydi (kanvasdan chiqmaslik)
├── tools/preview.py       # PNG/GIF ko'rinish: lenta (6 talik), ekran (5×5) yoki bitta emoji
├── examples/              # qoidaga 100% mos tayyor namunalar
│   ├── led_ticker.py      # 6 talik LED tablo lenta, yuguruvchi yozuv
│   ├── led_screen_5x5.py  # 25 talik (5×5) LED ekran, StarsFuel logo animatsiyasi
│   └── image_to_pdf.py    # bitta emoji: rasm → PDF
├── fonts/                 # ustma-ust konturlari birlashtirilgan (overlap-free) TTF shriftlar
└── out/                   # tayyor .tgs (+ .json ko'rinish uchun)
```

## 1. Telegram texnik qoidalari (rasmiy)
Manba: https://core.telegram.org/animated_stickers#technical-requirements

| Talab | Qiymat |
|---|---|
| Kanvas | **512×512 px** (emoji ham 512 da quriladi, Telegram o'zi 100×100 ga kichraytiradi) |
| Kadr tezligi | **60 fps** |
| Davomiylik | **≤ 3 soniya** (≤ 180 kadr) |
| Fayl hajmi | **≤ 64 KB** (gzip qilingan `.tgs`) |
| Loop | Hamma animatsiya **aylanma** bo'lishi shart (oxirgi kadr = birinchi kadr) |
| Kanvas | **"Objects must not leave the canvas"** — hech bir shakl 0..512 dan chiqmasin |

**Taqiqlangan** (bor bo'lsa @Stickers boti qabul qilmaydi):
Auto-bezier keys, **Expressions**, **Masks**, Layer Effects, Images, Solids, **Texts**, 3D Layers,
Merge Paths, **Star Shapes**, **Gradient Strokes**, Repeaters, Time Stretching, Time Remapping, Auto-Oriented Layers.
Matte (track matte) rasmiy ro'yxatda yo'q, lekin xavfli — **ishlatmaymiz**.

## 2. Bizning tajribadan qat'iy qoidalar (xatolardan o'rganilgan)
1. **Mask ishlatmang.** Ichkariga "kesish" kerak bo'lsa — shaklni o'zini kerakli chegarada chizing (`rr4` bilan har burchakka alohida radius).
2. **Ko'p emojili lenta/ekran:** har bir bo'lak **faqat o'z 512×512 bo'lagini** chizadi. Butun lentani chizib, bo'lakni siljitib qo'yish — kanvasdan chiqish = rad etiladi.
   * O'rta bo'laklarda ramka/panel `x=0..512` gacha to'g'ri (kvadrat) chiziladi, faqat tashqi burchaklar yumaloq.
3. **Yuguruvchi yozuv / LED:** nuqtalar **siljimaydi** — har LED joyida turadi va `HOLD` kalitlar bilan yonib-o'chadi (haqiqiy tablo kabi). Shunda hech narsa chetdan chiqmaydi.
4. **Nuqta qadami 512 ga butun bo'linsin** (masalan `512/23`, `512/12`), aks holda chegaralarda ustun tushib qoladi va harflar orasida qora chiziq paydo bo'ladi.
5. **Nur (glow) chetga yaqin bo'lsa kichraytiriladi** — doira kanvasdan 1 px ham chiqmasin.
6. **Star shape taqiq** → yulduz `star_pts()` bilan PATH qilib chiziladi. **Matn qatlami taqiq** → `text_shapes()` shriftni konturga aylantiradi.
7. **Gradient faqat FILL** (`lgrad`). Gradient stroke taqiq.
8. **Burilish nuqtasi (anchor):** `(0,0)` atrofida chizilgan shaklga `T(..., a=(0, 0))`; absolyut koordinatada chizilganga `a = p` (standart). Aks holda shakl "uchib ketadi".
9. **Loop matematikasi:** 3 s ichida yozuv to'liq bir aylanishi kerak → matn qancha uzun bo'lsa, shuncha tez yuguradi. LED lenta uchun 1 so'z + ★ optimal.
10. **Hajm:** yuzlab mayda doira bo'lsa ham gzip yaxshi siqadi; bitta guruhga ko'p `el` + bitta `fill` qo'ying (har biriga alohida fill emas).
11. **Har yuklashdan oldin:** `tools/tgcheck.py` (qoidalar) + `tools/bounds.py` (real chegaralar).

## 3. Brend
* Logo fayllari: `brand/logo.svg`, `brand/logo.json` (Lottie shakl), `brand/logo_white.png`, `brand/logo_terracotta.png`.
* `tgskit.badge(cx, cy, size, color)` — rasmiy nishonni guruh sifatida qo'yadi. **Logo shakli animatsiya qilinmaydi** (statik turadi; atrofi harakatlanadi).
* Ranglar: terrakota `#B06750`, krem `#FBF4EE`, to'q `#3A1F16`, oltin aksent `#F2B544`.
* Username: **@StarsFuelApp** (kanal @StarsFuel, yordam @StarsFuelHelp).
* Uslublar: yaltiroq multik (gradient + qirra + soya), xrom/oltin metall, LED tablo.

## 4. Ish tartibi (foydalanuvchi bilan)
1. G'oya → **avval namuna rasm/GIF ko'rsatiladi** (`tools/preview.py`).
2. Foydalanuvchi "yasa / tgs qil" desa → `.tgs` yasaladi.
3. `tools/tgcheck.py out/<set>/*.tgs` → hammasi `OK` bo'lishi shart; `tools/bounds.py` bilan tekshiriladi.
4. Fayllar **alohida** yuboriladi (zip emas). Ko'p emojili to'plamlarda nom tartib raqami bilan: `01..25`, `1..6`.
5. Yuklash: @Stickers → `/newemojipack` → *Animated* → fayllarni tartib bilan yuborish → emoji tanlash → `/publish`.
   Rangli emoji uchun `/adaptive` yoqilmaydi.

## 5. Tez boshlash
```bash
pip install fonttools pillow playwright cairosvg && playwright install chromium
cd studio/emoji
python3 examples/led_ticker.py "STARSFUEL *"        # 6 talik LED lenta
python3 examples/led_screen_5x5.py                  # 25 talik LED ekran
python3 tools/tgcheck.py out/led_ticker/*.tgs
python3 tools/preview.py png prev.png --cols 6 out/led_ticker/*.json
python3 tools/preview.py gif prev.gif --cols 5 --size 100 out/led_screen_5x5/*.json
```

### Yangi emoji yozish shabloni
```python
import sys, os; sys.path.insert(0, 'lib')
from tgskit import *
G = sparkles([(420, 90, 26, 10)]) + [gr([circle(256, 256, 170), S(GREEN_D, 6), G2(GREEN, 86, 426)],
                                        t=T(p=(256, 426), a=(256, 426), S_=twice(lambda c: pop(c, 0, 8)) + [(180, [100, 100])]))]
print(save(finish('demo', [shape_layer('demo', G)]), 'out/demo/demo'), 'B')
```

### Shriftlar
`fonts/*.ttf` — Rubik Black, Unbounded ExtraBold, Nunito Black (SIL OFL). Konturlari `fontTools.ttLib.removeOverlaps`
bilan birlashtirilgan, shuning uchun harf chetiga stroke berilganda ichki chiziqlar chiqmaydi.
