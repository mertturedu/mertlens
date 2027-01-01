import io
import json
import math
import sys
import zlib
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageStat

import isik
import kamera
import yuz
from kurallar import sentetik_exif

# yalnız yüzün seçilemeyeceği kadar koyu gündüz karesi açılır; akşam akşam kalır
KARANLIK_DIP, KARANLIK_ALT, KARANLIK_HEDEF = 30, 70, 88
GECE_ISIGI = {"gece", "mavi_saat", "ampul", "masa_lambasi", "tavan_gece", "sarkit", "sicak_ampuller", "karisik", "arac_gece", "flas"}
# 1,0 gözle fark etmiyordu, 1,7 bulanık duruyordu
GUC = 1.25


def pozla(resim):
    parlaklik = ImageStat.Stat(resim.convert("L")).mean[0]
    if not KARANLIK_DIP < parlaklik < KARANLIK_ALT:
        return resim
    gama = max(0.75, math.log(KARANLIK_HEDEF / 255) / math.log(parlaklik / 255))
    return resim.point([round(255 * (d / 255) ** gama) for d in range(256)] * 3)


def kayit_oku(yol):
    try:
        return json.loads(yol.with_suffix(".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def cihaz_sec(kayit):
    """(profil, tohum); kaydı olmayan görsel gündüz dış mekân sayılır."""
    istem, kisi = str(kayit.get("prompt") or ""), kayit.get("kisi") or {}
    durum = kisi.get("isik_adi") or isik.adi(istem)
    tohum = int(kayit.get("tohum") or 0)
    if "selfie" in istem or kisi.get("selfie"):
        mekan = "selfie"
    elif durum in GECE_ISIGI:
        mekan = "gece"
    else:
        mekan = "ic" if durum in isik.ODA_ISIGI else "dis"
    anahtar = f"{tohum}|{zlib.crc32(istem.encode())}|{kisi.get('id')}"
    return kamera.profil_sec(mekan, anahtar, durum == "flas"), tohum, durum


def dogallastir(kaynak, hedef):
    """Ham üretimi o karenin telefonundan çıkmış hale getirir; kullanılan görünümü döndürür."""
    kaynak = Path(kaynak)
    kayit = kayit_oku(kaynak)
    profil, tohum, durum = cihaz_sec(kayit)
    with Image.open(kaynak) as ac:
        resim = ac.convert("RGB")
    if durum not in GECE_ISIGI:
        resim = pozla(resim)
    yuzler = [tuple(float(v) for v in y[:4]) for y in yuz.ayri_yuzler(cv2.cvtColor(np.asarray(resim), cv2.COLOR_RGB2BGR))]
    son = kamera.bitir(resim, profil, tohum, yuzler, GUC)
    tampon = io.BytesIO()
    son.save(tampon, "JPEG", quality=son.info["kalite"], subsampling=2, exif=sentetik_exif())
    Path(hedef).write_bytes(tampon.getvalue())
    return profil


if __name__ == "__main__":
    for ad in sys.argv[1:]:
        yol = Path(ad)
        klasor = yol.parent / "dogal"
        klasor.mkdir(exist_ok=True)
        dogallastir(yol, klasor / f"{yol.stem}.jpg")
