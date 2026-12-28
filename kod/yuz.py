import argparse
from functools import lru_cache

import cv2

import ortak

ESIK = 0.363
BULMA_MODELI = ortak.MODELLER / "yuz-bul" / "face_detection_yunet_2023mar.onnx"
TANIMA_MODELI = ortak.MODELLER / "yuz-tani" / "face_recognition_sface_2021dec.onnx"
BULMA_ESIGI = 0.8
# YuNet büyük yüzleri kaçırır; bulma küçültülmüş görselde yapılır.
ARAMA_KENARLARI = (640, 320)

cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)


@lru_cache
def bulucu():
    return cv2.FaceDetectorYN.create(str(BULMA_MODELI), "", (320, 320), BULMA_ESIGI)


@lru_cache
def tanici():
    return cv2.FaceRecognizerSF.create(str(TANIMA_MODELI), "")


def oku(yol):
    resim = cv2.imread(str(yol))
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
