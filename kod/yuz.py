import argparse
from functools import lru_cache

import cv2

import ortak
import platform_
from kurallar import (
    YUZ_ESIK as ESIK,
    YUZ_KOPYA_ESIGI as KOPYA_ESIGI,
    YUZ_KONUM_FARKI as KONUM_FARKI,
    YUZ_BULMA_ESIGI as BULMA_ESIGI,
    YUZ_ARAMA_KENARLARI as ARAMA_KENARLARI,
    YUZ_AYNI_ORTUSME,
    YUZ_BUYUK_ORANI,
)

BULMA_MODELI = ortak.MODELLER / "yuz-bul" / "face_detection_yunet_2023mar.onnx"
TANIMA_MODELI = ortak.MODELLER / "yuz-tani" / "face_recognition_sface_2021dec.onnx"

cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)


@lru_cache
def bulucu():
    return cv2.FaceDetectorYN.create(str(BULMA_MODELI), "", (320, 320), BULMA_ESIGI)


@lru_cache
def tanici():
    return cv2.FaceRecognizerSF.create(str(TANIMA_MODELI), "")


def oku(yol):
    resim = platform_.resim_oku(yol)
    if resim is None:
        raise ValueError(f"Görsel okunamadı: {yol}")
    return resim


def yuzler(resim, kenar):
    olcek = min(1, kenar / max(resim.shape[:2]))
    kucuk = cv2.resize(resim, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA)
    bulucu().setInputSize((kucuk.shape[1], kucuk.shape[0]))
    _, bulunan = bulucu().detect(kucuk)
    if bulunan is None:
        return []
    bulunan[:, :14] /= olcek
    return list(bulunan)


def butun_yuzler(resim):
    return [yuz for kenar in ARAMA_KENARLARI for yuz in yuzler(resim, kenar)]


def en_buyuk_yuz(resim):
    return max(butun_yuzler(resim), key=lambda yuz: yuz[2] * yuz[3], default=None)


def _ortusme(a, b):
    sol, ust = max(a[0], b[0]), max(a[1], b[1])
    sag, alt = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    kesisim = max(0, sag - sol) * max(0, alt - ust)
    return kesisim / max(a[2] * a[3] + b[2] * b[3] - kesisim, 1e-6)


def ayri_yuzler(resim):
    """İki arama ölçeğinde bulunan aynı yüz bir kez sayılır."""
    secilen = []
    for yuz in sorted(butun_yuzler(resim), key=lambda y: y[2] * y[3], reverse=True):
        if all(_ortusme(yuz, onceki) < YUZ_AYNI_ORTUSME for onceki in secilen):
            secilen.append(yuz)
    return secilen


def _puan(ilk, resim, yuz):
    return float(tanici().match(ilk, tanici().feature(tanici().alignCrop(resim, yuz)), cv2.FaceRecognizerSF_FR_COSINE))


def konum_yuzu(buyukler, konum, adet):
    """İstemde asıl kişiye verilen yerdeki yüz; büyük yüzler alana göre sıralı gelir."""
    if (konum, adet) not in (("sol", 2), ("orta", 3)) or len(buyukler) < adet:
        return None
    return sorted(buyukler[:adet], key=lambda y: y[0] + y[2] / 2)[0 if konum == "sol" else 1]


def asil_yuz(resim, kimlik, konum="", adet=0):
    """Kalabalık karede asıl kişinin yüzü: yeri biliniyorsa oradaki, yoksa portreye en çok benzeyen.
    Yan yana iki kaba yüzün benzerliği şansa kalır; bu yüzden küçük fark yeri değiştirmez."""
    bulunan = ayri_yuzler(resim)
    if not bulunan:
        return None
    buyukler = [y for y in bulunan if y[3] >= YUZ_BUYUK_ORANI * bulunan[0][3]]
    ilk = ozellik(kimlik)
    if ilk is None or len(buyukler) == 1:
        return buyukler[0]
    en_benzer = max(buyukler, key=lambda y: _puan(ilk, resim, y))
    yerdeki = konum_yuzu(buyukler, konum, adet)
    if yerdeki is None or _puan(ilk, resim, en_benzer) - _puan(ilk, resim, yerdeki) >= KONUM_FARKI:
        return en_benzer
    return yerdeki


def grup_kusuru(kimlik, yol, kisi_sayisi, konum=""):
    """Grup karesinde eksik kişi, asıl kişinin kopyası ya da yanlış kişiye giden yüz varsa nedenini döndürür."""
    resim = oku(yol)
    bulunan = ayri_yuzler(resim)
    if len(bulunan) < kisi_sayisi:
        return "eksik kişi"
    ilk = ozellik(kimlik)
    puanlar = [_puan(ilk, resim, y) for y in bulunan] if ilk is not None else []
    sirali = sorted(puanlar, reverse=True)
    if len(sirali) > 1 and sirali[1] > KOPYA_ESIGI:
        return "yanındaki kopya"
    yerdeki = konum_yuzu(bulunan, konum, kisi_sayisi)
    # aynı yüz ikinci kez puanlanınca son hanede oynuyor; ilk puan kullanılır
    if puanlar and yerdeki is not None and next(p for y, p in zip(bulunan, puanlar) if y is yerdeki) < sirali[0]:
        return "yüz yanındakine gitmiş"
    return None


def yuz_bul(yol):
    yuz = en_buyuk_yuz(oku(yol))
    return None if yuz is None else tuple(round(float(deger)) for deger in yuz[:4])


def ozellik(yol):
    resim = oku(yol)
    yuz = en_buyuk_yuz(resim)
    if yuz is None:
        return None
    return tanici().feature(tanici().alignCrop(resim, yuz)).copy()


def benzerlik(a, b):
    """a'daki ana yüzün b'deki en yakın yüze benzerliği; b kalabalık olabilir."""
    ilk = ozellik(a)
    resim = oku(b)
    adaylar = butun_yuzler(resim)
    if ilk is None or not adaylar:
        return None
    return max(
        float(tanici().match(ilk, tanici().feature(tanici().alignCrop(resim, yuz)), cv2.FaceRecognizerSF_FR_COSINE))
        for yuz in adaylar
    )


def main():
    ayristirici = argparse.ArgumentParser(description="Görsellerdeki yüzün ilk görseldekine benzerliğini yazar.")
    ayristirici.add_argument("ilk")
    ayristirici.add_argument("digerleri", nargs="+")
    secenek = ayristirici.parse_args()

    for yol in secenek.digerleri:
        puan = benzerlik(secenek.ilk, yol)
        if puan is None:
            print(f"{yol}: yüz bulunamadı")
        else:
            print(f"{yol}: {puan:.3f} ({'aynı kişi' if puan >= ESIK else 'farklı'})")


if __name__ == "__main__":
    main()
