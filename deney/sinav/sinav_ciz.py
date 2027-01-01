"""Sabit sınav setini bir kol olarak stüdyo motoruyla çizer. GPU ister; kuru deneme: --kuru.

python -B sinav_ciz.py taban                       iki tohum kümesi, 16 kare
python -B sinav_ciz.py yeni --set sinav-yeni.json    başka bir istem seti
python -B sinav_ciz.py yeniyuz --zemin-kolu taban  yalnız yüz aktarımı yeniden çizilir
Çıktı: cikti/sinav/<kol>/son (kullanıcının gördüğü), ham (son işlemsiz), aktarimsiz (yüz aktarımsız, son işlemli).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

BURASI = Path(__file__).resolve().parent
STUDYO = Path(os.environ.get("STUDYO") or BURASI.parents[1])
sys.path.insert(0, str(STUDYO / "kod"))
os.environ.pop("STUDYO_KALITE", None)

import ciz
import dogal
import isik
import ortak
import referans
import uret
import yuz_aktar


def ad(oge, tohum):
    return f"{oge['id']}-t{tohum}"


def istek(kol, alt, model, boyut, isler, referanslar=()):
    veri = {"ad": f"sinav-{kol}-{alt.replace('/', '-')}", "klasor": f"sinav/{kol}/{alt}", "model": model,
            "genislik": boyut[0], "yukseklik": boyut[1], "adim": ciz.ADIM[model], "kisiler": isler}
    if referanslar:
        veri["referanslar"] = list(referanslar)
    return veri


def calistir(veri, klasor, kuru):
    yol = klasor / f"{veri['ad']}.json"
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
    if kuru:
        if veri["model"] != "yuz":
            uret.istek_oku(yol)
        print(f"  {veri['ad']}: {veri['model']} {veri['genislik']}x{veri['yukseklik']} {len(veri['kisiler'])} kare")
        return
    if subprocess.run([sys.executable, "-B", str(STUDYO / "kod" / "uret.py"), str(yol)]).returncode:
        raise SystemExit(f"Üretim başarısız: {yol}")


def is_(oge, tohum, istem, **ek):
    return {"id": oge["id"], "tohum": tohum, "yas": oge["yas"], "prompt": istem} | ek


def yaz_son(kaynak, hedef_klasor, islemli):
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    hedef = hedef_klasor / f"{kaynak.stem}{'.jpg' if islemli else '.png'}"
    if islemli:
        dogal.dogallastir(kaynak, hedef)
    else:
        shutil.copyfile(kaynak, hedef)
    kayit = json.loads(kaynak.with_suffix(".json").read_text(encoding="utf-8"))
    hedef.with_suffix(".json").write_text(json.dumps(kayit | {"sha256": ortak.sha256(hedef)}, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("kol")
    p.add_argument("--kumeler", default="0,1", help="tohum kümeleri: 0, 1 ya da 0,1")
    p.add_argument("--set", type=Path, default=BURASI / "sinav.json")
    p.add_argument("--portre-kolu", help="portreleri bu koldan alır")
    p.add_argument("--zemin-kolu", help="portre ve zeminleri bu koldan alır")
    p.add_argument("--kuru", action="store_true", help="yalnız istek dosyalarını yazıp doğrular")
    s = p.parse_args()
    if not uret.guvenli_ad(s.kol):
        p.error("kol adı yalnız harf, rakam, tire")

    sahneler = json.loads(s.set.read_text(encoding="utf-8"))["sahneler"]
    kumeler = [int(k) for k in s.kumeler.split(",")]
    kok = ortak.CIKTI / "sinav"
    kol = kok / s.kol
    zemin_kolu = kok / (s.zemin_kolu or s.kol)
    portre_kolu = kok / (s.zemin_kolu or s.portre_kolu or s.kol)
    istekler = BURASI / "istek" / s.kol
    istekler.mkdir(parents=True, exist_ok=True)

    portreler = [o for o in sahneler if o["tur"] == "portre"]
    zeminler = [o for o in sahneler if o["tur"] == "sahne"]
    for k in kumeler:
        if portre_kolu == kol:
            calistir(istek(s.kol, "portre", "portre", [1024, 1024], [is_(o, o["tohumlar"][k], o["istem"]) for o in portreler])
                     | {"ad": f"sinav-{s.kol}-portre-{k}"}, istekler, s.kuru)
        if zemin_kolu == kol:
            for boyut in sorted({tuple(o["boyut"]) for o in zeminler}):
                calistir(istek(s.kol, f"zemin/{boyut[0]}", "portre", boyut,
                               [is_(o, o["tohumlar"][k], o["istem"]) for o in zeminler if tuple(o["boyut"]) == boyut])
                         | {"ad": f"sinav-{s.kol}-zemin-{boyut[0]}-{k}"}, istekler, s.kuru)

    for k in kumeler:
        for o in zeminler:
            portre_oge = next(q for q in portreler if q["kisi"] == o["kisi"])
            tohum = o["tohumlar"][k]
            zemin = zemin_kolu / "zemin" / str(o["boyut"][0]) / f"{ad(o, tohum)}.png"
            kimlik = kol / "kimlik" / ad(portre_oge, portre_oge["tohumlar"][k])
            if not s.kuru:
                kimlik.mkdir(parents=True, exist_ok=True)
                asil = portre_kolu / "portre" / f"{kimlik.name}.png"
                for uzanti in (".png", ".json"):
                    shutil.copyfile(asil.with_suffix(uzanti), kimlik / f"portre{uzanti}")
                referanslar = [str(referans.kirpim(kimlik / "portre.png").relative_to(ortak.KOK))]
            else:
                referanslar = [str((kimlik / "kimlik.png").relative_to(ortak.KOK))]
            calistir(istek(s.kol, f"yuz/{k}", "yuz", o["boyut"],
                           [is_(o, tohum, o["yuz_istemi"], zemin=str(zemin.relative_to(ortak.KOK)), konum=o.get("konum", ""), adet=o.get("adet", 0),
                               isik_adi=isik.adi(o["istem"]), selfie="selfie" in o["istem"],
                               goz_koru=bool(yuz_aktar.GOZ_ASAGIDA.search(o["istem"])))], referanslar)
                     | {"ad": f"sinav-{s.kol}-yuz-{ad(o, tohum)}"}, istekler, s.kuru)
    if s.kuru:
        return

    for k in kumeler:
        for o in sahneler:
            tohum = o["tohumlar"][k]
            if o["tur"] == "portre":
                son = zemin = portre_kolu / "portre" / f"{ad(o, tohum)}.png"
            else:
                son = kol / "yuz" / str(k) / f"{ad(o, tohum)}.png"
                zemin = zemin_kolu / "zemin" / str(o["boyut"][0]) / f"{ad(o, tohum)}.png"
            if not son.is_file():
                print(f"  {ad(o, tohum)}: yüz aktarımı yapılamadı, kol dışında kaldı.")
                continue
            yaz_son(son, kol / "son", True)
            yaz_son(son, kol / "ham", False)
            if o["tur"] == "sahne":
                yaz_son(zemin, kol / "aktarimsiz", True)
    print(f"Hazır: {kol}")


if __name__ == "__main__":
    main()
