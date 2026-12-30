'use strict';
const MANZIL = 'hls/master.m3u8';
const NOM = ['360p', '720p', '1080p'];
const RANG = ['#e7a63c', '#62a8e8', '#92c46a'];
const el = id => document.getElementById(id);
const video = el('video');
const olchov = [];
const jurnal = [];
let chegara = [];
let hls = null;
let qismlar = [];

function xato(matn) {
  el('xato').textContent = matn;
  el('xato').hidden = false;
}

function tezlikMatn(m) {
  return m >= 100 ? '100+' : m.toFixed(1);
}

function belgila(l) {
  el('belgi').hidden = l < 0;
  if (l < 0) return;
  el('belgi').textContent = NOM[l];
  el('belgi').style.color = RANG[l];
}

function tugmalar() {
  const q = el('sifat');
  ['Avto', ...NOM].forEach((nom, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = nom;
    b.setAttribute('aria-pressed', String(i === 0));
    b.onclick = () => {
      if (!hls) return;
      hls.currentLevel = i - 1;
      [...q.children].forEach((x, k) => x.setAttribute('aria-pressed', String(k === i)));
      el('rejim').textContent = i ? 'Qo\'lda: doim ' + nom : 'Avto: sifatni pleyer tanlaydi';
    };
    q.append(b);
  });
}

function qismChiz(n) {
  if (qismlar.length === n) return;
  el('qismlar').replaceChildren();
  qismlar = Array.from({ length: n }, () => {
    const i = document.createElement('i');
    el('qismlar').append(i);
    return i;
  });
}

function jurnalChiz() {
  el('jurnal').replaceChildren(...jurnal.map(r => {
    const tr = document.createElement('tr');
    tr.className = 'q' + r.l;
    [r.fayl, null, r.hajm, r.vaqt].forEach(v => {
      const td = document.createElement('td');
      if (v === null) {
        const b = document.createElement('b');
        b.textContent = NOM[r.l];
        td.append(b);
      } else td.textContent = v;
      tr.append(td);
    });
    return tr;
  }));
}

function grafik() {
  const c = el('grafik'), x = c.getContext('2d'), k = window.devicePixelRatio || 1, W = c.clientWidth, H = Math.round(W * .42), chap = 48, past = H - 10, tepa = 12, MAX = (chegara.at(-1) || 1) * 1.8;
  const y = v => past - (past - tepa) * Math.min(v, MAX) / MAX;
  c.width = W * k;
  c.height = H * k;
  x.scale(k, k);
  x.font = '500 13px Inter,"Segoe UI",Roboto,sans-serif';
  x.textBaseline = 'middle';
  chegara.forEach((v, i) => {
    x.strokeStyle = RANG[i];
    x.globalAlpha = .5;
    x.setLineDash([3, 5]);
    x.lineWidth = 1;
    x.beginPath();
    x.moveTo(chap, y(v));
    x.lineTo(W, y(v));
    x.stroke();
    x.globalAlpha = 1;
    x.fillStyle = RANG[i];
    x.fillText(NOM[i], 0, y(v));
  });
  x.setLineDash([]);
  if (!olchov.length) return;
  const qadam = (W - chap - 6) / 19;
  x.strokeStyle = '#eef3ea';
  x.lineWidth = 2;
  x.lineJoin = 'round';
  x.beginPath();
  olchov.forEach((v, i) => x[i ? 'lineTo' : 'moveTo'](chap + i * qadam, y(v)));
  x.stroke();
  x.fillStyle = '#eef3ea';
  x.beginPath();
  x.arc(chap + (olchov.length - 1) * qadam, y(olchov.at(-1)), 4, 0, 7);
  x.fill();
}

function yuklandi(d) {
  const f = d.frag, s = f.stats, ms = Math.max(1, s.loading.end - s.loading.start), m = s.total * 8 / ms / 1000;
  if (typeof f.sn !== 'number') return;
  if (qismlar[f.sn]) qismlar[f.sn].className = 'q' + f.level + (qismlar[f.sn].classList.contains('hozir') ? ' hozir' : '');
  olchov.push(m);
  if (olchov.length > 20) olchov.shift();
  el('tezlik').textContent = tezlikMatn(m);
  jurnal.unshift({ fayl: f.relurl, l: f.level, hajm: s.total > 1e6 ? (s.total / 1e6).toFixed(1) + ' MB' : Math.round(s.total / 1000) + ' KB', vaqt: ms > 1000 ? (ms / 1000).toFixed(1) + ' s' : Math.round(ms) + ' ms' });
  jurnal.length = Math.min(jurnal.length, 6);
  jurnalChiz();
  grafik();
}

function holat() {
  const t = video.currentTime;
  let b = 0;
  for (let i = 0; i < video.buffered.length; i++) if (video.buffered.start(i) <= t + .3 && video.buffered.end(i) > t) b = video.buffered.end(i) - t;
  el('bufer').textContent = b.toFixed(1);
  const k = Math.floor(t / 4);
  qismlar.forEach((q, i) => q.classList.toggle('hozir', i === k));
}

const IZOH = [
  [/^#EXTM3U/, () => 'Fayl HLS ro\'yxati ekanini bildiradi'],
  [/^#EXT-X-VERSION:(\d+)/, m => 'HLS protokolining ' + m[1] + '-versiyasi'],
  [/^#EXT-X-STREAM-INF:.*BANDWIDTH=(\d+).*RESOLUTION=(\d+)x(\d+)/, m => 'Sifat varianti: ' + m[2] + '×' + m[3] + ', kamida ' + (m[1] / 1e6).toFixed(1) + ' Mbit/s kerak'],
  [/^#EXT-X-TARGETDURATION:(\d+)/, m => 'Eng uzun qism ' + m[1] + ' soniyadan oshmaydi'],
  [/^#EXT-X-MEDIA-SEQUENCE:(\d+)/, m => 'Birinchi qismning tartib raqami: ' + m[1]],
  [/^#EXT-X-PLAYLIST-TYPE:VOD/, () => 'Tayyor video, jonli efir emas'],
  [/^#EXTINF:([\d.]+)/, m => 'Keyingi qism ' + Number(m[1]).toFixed(1) + ' soniya davom etadi'],
  [/^#EXT-X-ENDLIST/, () => 'Ro\'yxat tugadi, boshqa qism yo\'q'],
  [/\.m3u8$/, () => 'Shu sifat qismlari ro\'yxati'],
  [/\.ts$/, () => 'Video qismi (MPEG-TS fayl)']
];

async function manifest(yol) {
  let matn = '';
  try {
    const r = await fetch(yol, { cache: 'no-store' });
    if (!r.ok) throw 0;
    matn = await r.text();
  } catch (e) {
    return;
  }
  const q = matn.split(/\r?\n/).filter(Boolean), qisqa = q.length > 14 ? [...q.slice(0, 11), '…', ...q.slice(-1)] : q;
  el('manifest').replaceChildren(...qisqa.map(s => {
    const li = document.createElement('li'), c = document.createElement('code'), i = document.createElement('span');
    c.textContent = s;
    const t = IZOH.find(z => z[0].test(s));
    i.textContent = t ? t[1](s.match(t[0])) : s === '…' ? 'Qolgan qismlar ham shu tartibda' : '';
    li.append(c, i);
    return li;
  }));
}

function tablar() {
  const q = el('tablar');
  [['master.m3u8', MANZIL], ...NOM.map(n => [n, 'hls/' + n + '/index.m3u8'])].forEach(([nom, yol], i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = nom;
    b.setAttribute('aria-pressed', String(i === 0));
    b.onclick = () => {
      [...q.children].forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      manifest(yol);
    };
    q.append(b);
  });
  manifest(MANZIL);
}

function boshla() {
  if (location.protocol === 'file:') return xato('Sahifani fayl sifatida emas, server orqali oching: papkada python -m http.server 8000 ni ishga tushiring, keyin http://localhost:8000 ga kiring.');
  tugmalar();
  tablar();
  grafik();
  if (!window.Hls || !Hls.isSupported()) {
    if (video.canPlayType('application/vnd.apple.mpegurl')) {
      video.src = MANZIL;
      el('rejim').textContent = 'Bu brauzerda sifatni tizimning o\'zi tanlaydi';
      [...el('sifat').children].slice(1).forEach(b => b.disabled = true);
    } else xato('Bu brauzer HLS videoni ocholmaydi. Chrome yoki Edge bilan oching.');
    return;
  }
  hls = new Hls({
    enableWorker: false,
    maxBufferLength: 8,
    maxMaxBufferLength: 8,
    backBufferLength: 4,
    abrEwmaFastVoD: 0.05,
    abrEwmaSlowVoD: 0.2,
    xhrSetup: (xhr, url) => xhr.open('GET', url.endsWith('.ts') ? url + '?t=' + Date.now() : url, true)
  });
  hls.on(Hls.Events.MANIFEST_PARSED, (e, d) => {
    chegara = d.levels.map(l => l.bitrate / 1e6);
    grafik();
  });
  hls.on(Hls.Events.LEVEL_LOADED, (e, d) => qismChiz(d.details.fragments.length));
  hls.on(Hls.Events.FRAG_LOADED, (e, d) => yuklandi(d));
  hls.on(Hls.Events.FRAG_CHANGED, (e, d) => belgila(d.frag.level));
  hls.on(Hls.Events.ERROR, (e, d) => {
    if (!d.fatal) return;
    if (d.type === Hls.ErrorTypes.MEDIA_ERROR) return hls.recoverMediaError();
    xato('Video yuklanmadi. hls papkasi va server ishlayotganini tekshiring.');
    setTimeout(() => hls.startLoad(), 3000);
  });
  hls.loadSource(MANZIL);
  hls.attachMedia(video);
  setInterval(holat, 250);
  window.addEventListener('resize', grafik);
}

boshla();
