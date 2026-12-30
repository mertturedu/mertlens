"""Kör A/B seçici: iki klasördeki aynı adlı kareleri yan yana gösterir, seçimi kaydeder, özetler.

python3 secici.py TABAN/son YENI/son --ad deney1 --tekrar 3 --ac
python3 secici.py TABAN/son --tohum-kiyasi --ad tohum1 --ac
python3 secici.py --ozet deney1
Yalnız standart kütüphane; 127.0.0.1 dışına açılmaz.
"""

import argparse
import hashlib
import json
import math
import os
import random
import re
import secrets
import subprocess
import threading
from collections import Counter
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SONUC = Path(__file__).resolve().parent / "sonuc"
UZANTILAR = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
SECIMLER = ("sol", "sag", "yok", "kotu")
NEDENLER = (
    "cilt mumsu ya da kazınmış",
    "fazla keskin / profesyonel",
    "karanlık",
    "poz, el ya da kol tuhaf",
    "yüz yapıştırılmış ya da çok büyük",
    "ifade abartılı ya da donuk",
    "arka plan boş, bulanık ya da derli toplu",
    "bozuk yazı ya da tuhaf nesne",
    "yanındakiler put gibi ya da kopya yüz",
)


def resimler(klasor):
    return {y.stem: y for y in sorted(Path(klasor).iterdir()) if y.suffix.lower() in UZANTILAR and y.stem.startswith("k")}


def ozet_degeri(yol):
    return hashlib.sha256(Path(yol).read_bytes()).hexdigest()


def yan_kayit(yol):
    for aday in (yol.with_suffix(".json"), yol.parent.parent / f"{yol.stem}.json"):
        if aday.is_file():
            return json.loads(aday.read_text(encoding="utf-8"))
    return None


def farklar(ciftler):
    """Deneyi kuran için: iki kol arasında kayıtlı hangi ayarlar değişmiş. Hangi yanın hangisi olduğunu söylemez."""
    sayac, eksik = Counter(), 0
    for _, a, b in ciftler:
        x, y = yan_kayit(a), yan_kayit(b)
        if x is None or y is None:
            eksik += 1
            continue
        for alan in ("tohum", "prompt", "model", "adim", "genislik", "yukseklik"):
            if x.get(alan) != y.get(alan):
                sayac[alan] += 1
    return sayac, eksik


def ciftleri_bul(a, b, tohum_kiyasi):
    if tohum_kiyasi:
        gruplar = {}
        for ad, yol in resimler(a).items():
            gruplar.setdefault(re.sub(r"-t\d+$", "", ad), []).append(yol)
        return [(ad, yollar[0], yollar[1]) for ad, yollar in sorted(gruplar.items()) if len(yollar) >= 2]
    x, y = resimler(a), resimler(b)
    for ad in sorted(set(x) ^ set(y)):
        print(f"Uyarı: {ad} yalnız bir kolda var, atlandı.")
    return [(ad, x[ad], y[ad]) for ad in sorted(set(x) & set(y))]


def denemeler_kur(ciftler, tekrar, rastgele):
    """Yanlar yarı yarıya dağıtılır; tekrarlar sona, yanları çevrilmiş olarak eklenir."""
    sollar = ["A", "B"] * (len(ciftler) // 2 + 1)
    sollar = sollar[: len(ciftler)]
    rastgele.shuffle(sollar)
    sira = list(ciftler)
    rastgele.shuffle(sira)
    asil = [{"cift": ad, "A": str(a.resolve()), "B": str(b.resolve()), "sol": sol, "tekrar": None}
            for (ad, a, b), sol in zip(sira, sollar)]
    ek = [dict(d, sol="B" if d["sol"] == "A" else "A", tekrar=i)
          for i, d in rastgele.sample(list(enumerate(asil)), min(tekrar, len(asil)))]
    denemeler = asil + ek
    for d in denemeler:
        d["sha"] = {k: ozet_degeri(d[k]) for k in ("A", "B")}
    return denemeler


class Oturum:
    def __init__(self, yol):
        self.yol = Path(yol)
        self.veri = json.loads(self.yol.read_text(encoding="utf-8"))
        self.kilit = threading.Lock()

    @classmethod
    def ac(cls, ad, a=None, b=None, tekrar=0, tohum_kiyasi=False, tohum=None):
        yol = SONUC / f"{ad}.json"
        if yol.exists():
            oturum = cls(yol)
            kollar = oturum.veri["kollar"]
            if a and (str(Path(a).resolve()), str(Path(b or a).resolve())) != (kollar["A"], kollar["B"]):
                raise SystemExit(f"'{ad}' başka klasörlerle açılmış. Yeni bir --ad ver.")
            for d in oturum.veri["denemeler"]:
                if any(not Path(d[k]).is_file() or ozet_degeri(d[k]) != d["sha"][k] for k in ("A", "B")):
                    raise SystemExit(f"Kareler oturum açıldıktan sonra değişmiş ({d['cift']}). Yeni bir --ad ver.")
            return oturum
        if not a or (not b and not tohum_kiyasi):
            raise SystemExit("İki klasör gerekli (ya da tek klasör ve --tohum-kiyasi).")
        bulunan = ciftleri_bul(a, b, tohum_kiyasi)
        ciftler = [c for c in bulunan if ozet_degeri(c[1]) != ozet_degeri(c[2])]
        if len(ciftler) < len(bulunan):
            print(f"{len(bulunan) - len(ciftler)} çift birebir aynı kare, sorulmayacak.")
        if not ciftler:
            raise SystemExit("Eşleşen kare yok (dosya adları 'k' ile başlamalı ve iki kolda aynı olmalı).")
        sayac, eksik = farklar(ciftler)
        print(f"{len(ciftler)} çift. Kollar arasında değişen alanlar (çift sayısı): {dict(sayac) or 'yok'}; kaydı olmayan: {eksik}")
        if sayac.get("tohum") and not tohum_kiyasi:
            print("Uyarı: tohumlar farklı; bu karşılaştırma ayarı değil şansı da ölçer.")
        tohum = secrets.randbelow(10**9) if tohum is None else tohum
        veri = {
            "ad": ad,
            "kollar": {"A": str(Path(a).resolve()), "B": str(Path(b or a).resolve())},
            "tohum_kiyasi": tohum_kiyasi,
            "denemeler": denemeler_kur(ciftler, tekrar, random.Random(tohum)),
            "cevaplar": {},
        }
        SONUC.mkdir(exist_ok=True)
        yol.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
        return cls(yol)

    def yaz(self):
        gecici = self.yol.with_suffix(".gecici")
        gecici.write_text(json.dumps(self.veri, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(gecici, self.yol)

    def siradaki(self):
        return next((i for i in range(len(self.veri["denemeler"])) if str(i) not in self.veri["cevaplar"]), None)

    def durum(self):
        i, toplam = self.siradaki(), len(self.veri["denemeler"])
        if i is None:
            return {"bitti": True, "ozet": ozet_metni(self.veri)}
        return {"bitti": False, "no": i, "yapilan": len(self.veri["cevaplar"]), "toplam": toplam}

    def sec(self, no, secim, nedenler, gercek):
        with self.kilit:
            if no != self.siradaki() or secim not in SECIMLER:
                return False
            self.veri["cevaplar"][str(no)] = {
                "secim": secim,
                "nedenler": [n for n in nedenler if type(n) is int and 0 <= n < len(NEDENLER)],
                "gercek": sorted({y for y in gercek if y in ("sol", "sag")}) if isinstance(gercek, list) else [],
                "zaman": datetime.now().isoformat(timespec="seconds"),
            }
            self.yaz()
            return True

    def geri(self):
        with self.kilit:
            if self.veri["cevaplar"]:
                del self.veri["cevaplar"][max(self.veri["cevaplar"], key=int)]
                self.yaz()

    def resim_yolu(self, no, yan):
        d = self.veri["denemeler"][no]
        kol = d["sol"] if yan == "sol" else ("B" if d["sol"] == "A" else "A")
        return Path(d[kol])


def kazanan(deneme, secim):
    if secim not in ("sol", "sag"):
        return None
    return deneme["sol"] if secim == "sol" else ("B" if deneme["sol"] == "A" else "A")


def gercek_kollar(deneme, cevap):
    """Eski kayıtlarda tek evet/hayır vardır ve yalnız seçilen kare için sorulmuştur."""
    yanlar = cevap["gercek"]
    if not isinstance(yanlar, list):
        yanlar = [cevap["secim"]] if yanlar else []
    return [kazanan(deneme, y) for y in yanlar]


def p_degeri(k, n):
    """İki yönlü işaret testi: fark yokken bu kadar ya da daha tek yanlı bir sonuç olasılığı."""
    if n == 0:
        return 1.0
    ust = max(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(ust, n + 1)) / 2**n)


def gereken(n, alfa=0.05):
    return next((k for k in range(n // 2, n + 1) if p_degeri(k, n) < alfa), None)


def ozet_metni(veri):
    denemeler, cevaplar = veri["denemeler"], {int(k): v for k, v in veri["cevaplar"].items()}
    kazanc, gercek, kayip_nedeni = Counter(), Counter(), {"A": Counter(), "B": Counter()}
    bos, kotu, satirlar, uyum, tekrarlanan = 0, 0, [], 0, 0
    for i, d in enumerate(denemeler):
        c = cevaplar.get(i)
        if c is None:
            continue
        k = kazanan(d, c["secim"])
        if d["tekrar"] is not None:
            ilk = cevaplar.get(d["tekrar"])
            if ilk:
                tekrarlanan += 1
                uyum += kazanan(denemeler[d["tekrar"]], ilk["secim"]) == k
            continue
        gercek.update(gercek_kollar(d, c))
        satirlar.append(f"  {d['cift']:<12} {k or ('ikisi de kötü' if c['secim'] == 'kotu' else 'fark yok')}")
        if k:
            kazanc[k] += 1
            kayip_nedeni["B" if k == "A" else "A"].update(c["nedenler"])
        else:
            kotu += c["secim"] == "kotu"
            bos += c["secim"] == "yok"
            for kol in ("A", "B"):
                kayip_nedeni[kol].update(c["nedenler"])
    n = kazanc["A"] + kazanc["B"]
    metin = [f"Oturum: {veri['ad']}  ({len(cevaplar)}/{len(denemeler)} cevap)"]
    if veri.get("tohum_kiyasi"):
        toplam = n + bos + kotu
        metin.append(f"Tohum kıyası: {n}/{toplam} çiftte birini seçtin, {bos} fark yok, {kotu} ikisi de kötü.")
        metin.append("Seçim sıksa aday çizip seçmek işe yarar; ayar deneylerinde tek tohuma güvenilmez.")
    else:
        for kol in ("A", "B"):
            metin.append(f"{kol} = {veri['kollar'][kol]}\n    seçildi: {kazanc[kol]}   'gerçek sanılır': {gercek[kol]}")
        metin.append(f"Fark yok: {bos}   İkisi de kötü: {kotu}")
        k, esik = max(kazanc["A"], kazanc["B"]), gereken(n)
        if esik is None:
            metin.append(f"KARAR YOK: yalnız {n} ayrım var, en az 6 (tercihen 16) gerekli.")
        elif k >= esik:
            metin.append(f"SONUÇ: {'A' if kazanc['A'] > kazanc['B'] else 'B'} tercih edildi ({k}/{n}, p={p_degeri(k, n):.3f}).")
        else:
            metin.append(f"KARAR YOK: {k}/{n}, p={p_degeri(k, n):.3f}; {n} ayrımda en az {esik} gerekir.")
    if tekrarlanan:
        metin.append(f"Tekrarlanan çiftlerde kendinle uyum: {uyum}/{tekrarlanan}")
    for kol in ("A", "B"):
        if kayip_nedeni[kol] and not veri.get("tohum_kiyasi"):
            metin.append(f"{kol} için yazılan kusurlar: " + ", ".join(f"{NEDENLER[n_]} ({s})" for n_, s in kayip_nedeni[kol].most_common()))
    return "\n".join(metin + ["", "Çiftler:"] + satirlar)


SAYFA = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hangisi gerçek fotoğrafa daha yakın?</title>
<style>
:root{--zemin:#141518;--kart:#1f2126;--cizgi:#33363d;--yazi:#eceef2;--soluk:#9aa0ab;--vurgu:#5b8cff;--iyi:#2fbf71}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:var(--zemin);color:var(--yazi);font:15px/1.4 -apple-system,sans-serif}
body{display:flex;flex-direction:column}
header{display:flex;align-items:center;gap:14px;padding:10px 18px;border-bottom:1px solid var(--cizgi)}
.cubuk{flex:1;height:6px;border-radius:3px;background:var(--cizgi);overflow:hidden}
.cubuk i{display:block;height:100%;width:0;background:var(--vurgu);transition:width .25s}
main{flex:1;min-height:220px;display:flex;gap:14px;padding:14px 18px}
figure{margin:0;flex:1;min-width:0;position:relative;display:flex;align-items:center;justify-content:center;background:var(--kart);border:3px solid transparent;border-radius:14px;cursor:pointer;overflow:auto}
figure:hover{border-color:var(--cizgi)}
figure.secili{border-color:var(--iyi)}
figure img{max-width:100%;max-height:100%;border-radius:10px}
figcaption{position:absolute;left:10px;top:10px;min-width:30px;padding:3px 10px;border-radius:8px;background:#000a;font-weight:700;text-align:center}
figure.secili figcaption{background:var(--iyi)}
.gercekboy figure{align-items:flex-start;justify-content:flex-start}
.gercekboy figure img{max-width:none;max-height:none}
.tek figure.gizli{display:none}
section{background:var(--kart);border-top:1px solid var(--cizgi);padding:12px 18px 14px;max-height:48vh;overflow:auto}
h2{margin:0 0 8px;font-size:15px}
h2 small{color:var(--soluk);font-weight:400;margin-left:6px}
.secenekler{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px}
button{font:inherit;color:var(--yazi);background:#2a2d34;border:1px solid var(--cizgi);border-radius:10px;padding:9px 16px;cursor:pointer}
button:hover{border-color:var(--vurgu)}
button.acik{background:var(--vurgu);border-color:var(--vurgu);color:#fff}
button.acik::before{content:"✓ "}
.alt{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
#kaydet{background:var(--iyi);border-color:var(--iyi);color:#06210f;font-weight:700;padding:11px 26px}
#kaydet:disabled{opacity:.35;cursor:default}
.ipucu{color:var(--soluk);font-size:13px;margin-left:auto}
pre{white-space:pre-wrap;background:var(--kart);padding:18px;border-radius:14px;margin:0;flex:1;overflow:auto}
</style></head><body>
<header><b id="sayac">Yükleniyor</b><div class="cubuk"><i id="ilerleme"></i></div><button id="geri">Geri al</button></header>
<main><figure id="f-sol"><img id="sol" alt="1. kare"><figcaption>1</figcaption></figure>
<figure id="f-sag"><img id="sag" alt="2. kare"><figcaption>2</figcaption></figure></main>
<section id="panel">
<h2>1. Hangisi gerçek fotoğrafa daha yakın?<small>resme tıklayarak da seçebilirsin</small></h2>
<div class="secenekler" id="secimler">
<button data-s="sol">1. kare</button><button data-s="sag">2. kare</button><button data-s="yok">İkisi aynı</button><button data-s="kotu">İkisi de kötü</button></div>
<h2 id="neden-baslik">2. Seçmediğinde ne rahatsız etti?<small>isteğe bağlı, birden çok seçebilirsin</small></h2>
<div class="secenekler" id="nedenler"></div>
<h2>3. Hangisi gerçek bir fotoğraf sanılır?<small>beğenmediğin kare de sanılabilir</small></h2>
<div class="secenekler"><button data-g="sol">1. kare</button><button data-g="sag">2. kare</button><button data-g="sol,sag">İkisi de</button><button data-g="">Hiçbiri</button></div>
<div class="alt"><button id="kaydet" disabled>Kaydet, sıradaki →</button><button id="buyut">Gerçek boy</button>
<span class="ipucu">1-4 seçim · q w e r: gerçek sanılan · Enter kaydet · boşluk: aynı yerde sırayla göster · z: gerçek boy · u: geri al</span></div>
</section>
<script>
const NEDENLER = __NEDENLER__;
const SECIMLER = ["sol", "sag", "yok", "kotu"];
let no = null, secim = null, secili = new Set(), gercek = null, gorunen = "sol", mesgul = false;
const el = id => document.getElementById(id);
function ciz() {
  document.querySelectorAll("[data-s]").forEach(d => d.className = d.dataset.s === secim ? "acik" : "");
  [...el("nedenler").children].forEach((d, i) => d.className = secili.has(i) ? "acik" : "");
  document.querySelectorAll("[data-g]").forEach(d => d.className = d.dataset.g === gercek ? "acik" : "");
  for (const yan of ["sol", "sag"]) el("f-" + yan).className = (secim === yan ? "secili " : "") + (gorunen === yan ? "" : "gizli");
  el("neden-baslik").firstChild.textContent = secim === "yok" || secim === "kotu" ? "2. Ne rahatsız etti?" : "2. Seçmediğinde ne rahatsız etti?";
  el("kaydet").disabled = secim === null || gercek === null;
}
function sec(s) { secim = s; ciz(); }
NEDENLER.forEach((ad, i) => {
  const d = document.createElement("button");
  d.textContent = ad;
  d.onclick = () => { secili.has(i) ? secili.delete(i) : secili.add(i); ciz(); };
  el("nedenler").appendChild(d);
});
async function gonder(yol, govde) {
  const y = await fetch(yol, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(govde || {})});
  return y.ok;
}
async function yukle() {
  const d = await (await fetch("/durum")).json();
  secim = null; secili.clear(); gercek = null; gorunen = "sol";
  if (d.bitti) {
    no = null;
    const on = document.createElement("pre");
    on.textContent = "Bitti, teşekkürler. Aşağıdaki yazıyı kopyalayıp gönderebilirsin.\\n\\n" + d.ozet;
    document.querySelector("main").replaceChildren(on);
    el("panel").hidden = true;
    el("sayac").textContent = "Bitti";
    el("ilerleme").style.width = "100%";
    return;
  }
  if (!el("sol")) { location.reload(); return; }
  no = d.no;
  el("sayac").textContent = "Soru " + (d.yapilan + 1) + " / " + d.toplam;
  el("ilerleme").style.width = (100 * d.yapilan / d.toplam) + "%";
  for (const yan of ["sol", "sag"]) el(yan).src = "/resim/" + no + "/" + yan + "?" + Date.now();
  ciz();
}
async function kaydet() {
  if (no === null || secim === null || gercek === null || mesgul) return;
  mesgul = true;
  await gonder("/sec", {no, secim, nedenler: [...secili], gercek: gercek ? gercek.split(",") : []});
  await yukle();
  mesgul = false;
}
async function geriAl() { await gonder("/geri"); await yukle(); }
const boy = () => document.body.classList.toggle("gercekboy");
document.querySelectorAll("[data-s]").forEach(d => d.onclick = () => sec(d.dataset.s));
document.querySelectorAll("[data-g]").forEach(d => d.onclick = () => { gercek = d.dataset.g; ciz(); });
for (const yan of ["sol", "sag"]) el("f-" + yan).onclick = () => sec(yan);
el("kaydet").onclick = kaydet;
el("geri").onclick = geriAl;
el("buyut").onclick = boy;
document.addEventListener("keydown", e => {
  if (e.metaKey || e.ctrlKey || e.altKey || e.repeat) return;
  const k = e.key;
  if (k >= "1" && k <= "4") sec(SECIMLER[Number(k) - 1]);
  else if ("qwer".includes(k)) { gercek = ["sol", "sag", "sol,sag", ""]["qwer".indexOf(k)]; ciz(); }
  else if (k === "Enter") kaydet();
  else if (k === "u") geriAl();
  else if (k === "z") boy();
  else if (k === "t") document.body.classList.remove("tek");
  else if (k === " ") {
    if (document.body.classList.contains("tek")) gorunen = gorunen === "sol" ? "sag" : "sol";
    else document.body.classList.add("tek");
    ciz();
  } else return;
  e.preventDefault();
});
yukle();
</script></body></html>"""


def isleyici(oturum):
    class Isleyici(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def _yolla(self, govde, tur="application/json", kod=200):
            veri = govde if isinstance(govde, bytes) else govde.encode()
            self.send_response(kod)
            self.send_header("Content-Type", tur)
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(veri)

        def do_GET(self):
            yol = self.path.split("?")[0]
            if yol == "/":
                sayfa = SAYFA.replace("__NEDENLER__", json.dumps(NEDENLER, ensure_ascii=False))
                return self._yolla(sayfa, "text/html; charset=utf-8")
            if yol == "/durum":
                return self._yolla(json.dumps(oturum.durum(), ensure_ascii=False))
            uyan = re.fullmatch(r"/resim/(\d+)/(sol|sag)", yol)
            if uyan and int(uyan[1]) < len(oturum.veri["denemeler"]):
                dosya = oturum.resim_yolu(int(uyan[1]), uyan[2])
                return self._yolla(dosya.read_bytes(), UZANTILAR[dosya.suffix.lower()])
            self._yolla("{}", kod=404)

        def do_POST(self):
            if self.headers.get("Content-Type") != "application/json":
                return self._yolla("{}", kod=415)
            govde = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            if self.path == "/sec":
                tamam = oturum.sec(govde.get("no"), govde.get("secim"), govde.get("nedenler") or [], govde.get("gercek"))
                return self._yolla("{}", kod=200 if tamam else 409)
            if self.path == "/geri":
                oturum.geri()
                return self._yolla("{}")
            if self.path == "/bitir":
                self._yolla("{}")
                return threading.Thread(target=self.server.shutdown).start()
            self._yolla("{}", kod=404)

    return Isleyici


def main():
    p = argparse.ArgumentParser(description="Kör A/B kare seçici")
    p.add_argument("a", nargs="?")
    p.add_argument("b", nargs="?")
    p.add_argument("--ad", help="oturum adı; aynı adla yeniden açınca kaldığı yerden sürer")
    p.add_argument("--tekrar", type=int, default=0, help="yanları çevrilip yeniden sorulacak çift sayısı")
    p.add_argument("--tohum-kiyasi", action="store_true", help="tek klasörde aynı sahnenin iki tohumunu kıyaslar")
    p.add_argument("--ozet", help="oturumun özetini yazar ve çıkar")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--ac", action="store_true", help="tarayıcıda aç")
    s = p.parse_args()
    if s.ozet:
        return print(ozet_metni(Oturum(SONUC / f"{s.ozet}.json").veri))
    if not s.ad:
        p.error("--ad gerekli")
    oturum = Oturum.ac(s.ad, s.a, s.b, s.tekrar, s.tohum_kiyasi)
    sunucu = ThreadingHTTPServer(("127.0.0.1", s.port), isleyici(oturum))
    adres = f"http://127.0.0.1:{sunucu.server_address[1]}/"
    print(f"Seçici: {adres}   (bitince Ctrl+C)")
    if s.ac:
        subprocess.run(["open", adres], check=False)
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sunucu.server_close()
    print(ozet_metni(oturum.veri))


if __name__ == "__main__":
    main()
