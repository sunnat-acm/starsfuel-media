# Qo'llanma

Kompyuter tarmoqlari, 3-topshiriq: o'z videoservisingiz (HLS).

## Loyiha nima qiladi

Bitta video uch xil sifatda tayyorlanadi: 360p, 720p va 1080p. Har sifat 4 soniyalik qismlarga bo'linadi. Brauzerdagi pleyer internet tezligini o'lchab turadi va har qismni shu tezlikka mos sifatda yuklaydi. Tezlik tushsa, video to'xtamaydi, faqat sifati pasayadi.

## Noutbukda ishga tushirish

1. Python o'rnating (python.org). O'rnatishda «Add python.exe to PATH» belgisini qo'ying.
2. Papkada `2-ishga-tushir.bat` ni oching. Brauzerda `http://localhost:8000` ochiladi.

Qo'lda ishga tushirish uchun papkada terminal oching va yozing:

```bash
python -m http.server 8000
```

### O'z videongizni qo'yish

1. Terminalda ffmpeg o'rnating: `winget install Gyan.FFmpeg`, keyin terminalni yopib qayta oching.
2. Videongizni `video.mp4` nomi bilan shu papkaga qo'ying. 1–2 daqiqa, yotiq holatda, 1080p yoki undan yuqori.
3. `1-tayyorla.bat` ni oching va tugashini kuting.

Mac yoki Linux'da: `./tayyorla.sh`, keyin `python3 -m http.server 8000`.

## Ko'rsatish tartibi

1. Serverni ishga tushiring va terminalni ko'rsating: video o'z kompyuteringizdan berilyapti.
2. Videoni boshlang. Birinchi qism 360p, keyingilari 1080p bo'ladi: pleyer avval tezlikni bilmaydi, birinchi qismdan keyin o'lchab oladi.
3. Chrome'da **F12** ni bosing, **Network** bo'limiga o'ting. `.ts` qismlar birin-ketin yuklanayotganini ko'rsating.
4. «No throttling» ro'yxatidan **Slow 4G** ni tanlang. 10–20 soniyada sifat tushadi. Sinov videosida 720p, telefon videosida 360p bo'ladi.
5. **3G** ni tanlang: sinov videosi 360p ga tushadi. Telefon videosida bu shart emas, 3G juda sekinlik qilishi mumkin.
6. «No throttling» ga qaytaring: sifat yana 1080p ga ko'tariladi.
7. Pastdagi Manifest bo'limini ochib, qatorlarni tushuntiring.

Sifat darrov emas, bir necha soniyadan keyin almashadi: oldin yuklangan 8 soniyacha video bufer ichida turibdi, avval o'sha ko'rsatiladi.

## Manifestni tushuntirish

**master.m3u8** qaysi sifatlar borligini aytadi. Har sifatning o'z **index.m3u8** fayli bor, u qismlarni tartib bilan sanaydi.

| Qator | Ma'nosi |
| --- | --- |
| `#EXTM3U` | Fayl HLS ro'yxati ekanini bildiradi |
| `BANDWIDTH=1400000` | Shu sifat uchun kerakli tezlik, bit/s da. 1 400 000 bit/s = 1.4 Mbit/s |
| `RESOLUTION=1920x1080` | Video o'lchami |
| `#EXT-X-TARGETDURATION:4` | Eng uzun qism 4 soniyadan oshmaydi |
| `#EXTINF:4.000000` | Keyingi qism davomiyligi |
| `#EXT-X-ENDLIST` | Ro'yxat tugagan. Jonli efirda bu qator bo'lmaydi |

## ffmpeg buyrug'i

| Qismi | Vazifasi |
| --- | --- |
| `scale=1280:720` | Videoni kerakli o'lchamga keltiradi |
| `pad=...` | Tik videoning yonlarini qora bilan to'ldiradi |
| `-c:v libx264` | H.264 kodeki, hamma brauzer tushunadi |
| `-crf 16 -maxrate 2800k` | Sifatni ushlaydi, bitreytni esa belgilangan chegaradan oshirmaydi |
| `-force_key_frames` | Har 4 soniyada tayanch kadr qo'yadi, qismlar uchala sifatda bir joydan boshlanadi |
| `-hls_time 4` | Qism davomiyligi 4 soniya |
| `-hls_playlist_type vod` | Tayyor video, jonli efir emas |

`manifest.py` har sifatdagi eng katta qismni o'lchab, `BANDWIDTH` ni hisoblaydi va `master.m3u8` ni yozadi.

## Berilishi mumkin bo'lgan savollar

### HLS nima?

HTTP Live Streaming. Video mayda fayllarga bo'linadi va oddiy HTTP orqali beriladi. Apple ishlab chiqqan, RFC 8216 da yozilgan.

### Oddiy MP4 faylni qo'yib qo'ysa bo'lmasmidi?

Bo'ladi, lekin sifati bitta bo'ladi. Internet sekinlashsa, video to'xtab qoladi. HLS'da pleyer keyingi qismni pastroq sifatda oladi.

### Sifatni kim tanlaydi: server yoki brauzer?

Brauzerdagi pleyer. Server faqat fayl beradi, hech narsani hisoblamaydi. Shuning uchun oddiy `http.server` yetadi.

### Pleyer tezlikni qanday biladi?

Qism hajmini yuklash vaqtiga bo'ladi. Masalan, 500 KB fayl 2 soniyada kelsa: 500 × 8 / 2 = 2000 kbit/s, ya'ni 2 Mbit/s.

### Bu qanday ataladi?

ABR, adaptive bitrate streaming: tezlikka moslashadigan bitreyt.

### Nega qism 4 soniya?

Qisqa bo'lsa, sifat tez almashadi, lekin so'rovlar ko'payadi. Uzun bo'lsa, so'rov kam, lekin moslashish sekin. Apple odatda 6 soniyani tavsiya qiladi, biz almashishni tezroq ko'rsatish uchun 4 ni tanladik.

### Tayanch kadr (keyframe) nima uchun kerak?

Dekoder videoni faqat tayanch kadrdan boshlay oladi. Har qism shunday kadrdan boshlangani uchun istalgan qismda boshqa sifatga o'tsa bo'ladi.

### Qaysi transport protokoli ishlatiladi: TCP yoki UDP?

TCP. Bizning server HTTP bilan ishlaydi, HTTP esa TCP ustida. Yo'qolgan paket qayta yuboriladi, kechikishni bufer qoplaydi. HTTP/3 ishlatilsa, UDP ustidagi QUIC bo'ladi.

### hls.js nima uchun kerak?

Safari HLS'ni o'zi ochadi, ko'p boshqa brauzerlarda esa bu imkon yo'q yoki cheklangan. hls.js manifestni o'qiydi, qismlarni yuklaydi va Media Source Extensions orqali `video` elementiga beradi.

### 8000 nima, localhost nima?

8000 port raqami, server shu portda so'rov kutadi. localhost shu kompyuterning o'zi, 127.0.0.1 manzili.

### Bufer nima?

Oldindan yuklab qo'yilgan video. Bizda 8 soniya atrofida. Internet qisqa uzilsa, video buferdan davom etadi.

### YouTube ham shunday ishlaydimi?

G'oyasi bir xil: qismlar va bir nechta sifat. YouTube asosan shunga o'xshash DASH texnologiyasini ishlatadi.

## Ishlamasa

- **Sahifa ochilmaydi:** terminalda server ishlab turganini tekshiring. 8000 port band bo'lsa, 8080 ni ishlating va `localhost:8080` ga kiring.
- **«python topilmadi»:** Python'ni «Add python.exe to PATH» belgisi bilan qayta o'rnating.
- **Sifat almashmaydi:** pleyerda «Avto» tanlanganini va DevTools ochiq turganini tekshiring. DevTools yopilsa, tezlik cheklovi ham o'chadi.
- **Videoda ovoz yo'q:** pleyer ovozsiz boshlanadi, karnay belgisini bosing. Sinov videosining o'zida ovoz yo'q.
