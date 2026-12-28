import io
import math
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageStat

from kurallar import SENTETIK_ISARETI

BULANIKLIK = 0.42
DOYGUNLUK = 1.04
GAMA = 1.12
SIYAH = 5
KALITE = 95
TON = [round(SIYAH + (255 - SIYAH) * (deger / 255) ** GAMA) for deger in range(256)]
PARLAKLIK_UST, PARLAKLIK_HEDEF = 112, 108
BEYAZ_UST, BEYAZ_HEDEF = 242, 237
DOYGUNLUK_ALT, DOYGUNLUK_HEDEF = 50, 58


def pozla(resim):
    """Parlak ve solgun kareyi sıradan telefon pozuna çeker; loş kareye dokunmaz."""
    parlaklik = ImageStat.Stat(resim.convert("L")).mean[0]
    if parlaklik > PARLAKLIK_UST:
        gama = min(1.6, math.log(PARLAKLIK_HEDEF / 255) / math.log(parlaklik / 255))
        resim = resim.point([round(255 * (d / 255) ** gama) for d in range(256)] * 3)
    histogram, sayac = resim.convert("L").histogram(), 0
    esik = resim.width * resim.height * 0.01
    beyaz = next(d for d in range(255, -1, -1) if (sayac := sayac + histogram[d]) >= esik)
    if beyaz > BEYAZ_UST:
        diz = 200
        egim = (BEYAZ_HEDEF - diz) / (beyaz - diz)
        resim = resim.point([d if d <= diz else min(255, round(diz + (d - diz) * egim)) for d in range(256)] * 3)
    doygunluk = ImageStat.Stat(resim.convert("HSV")).mean[1]
    if 1 < doygunluk < DOYGUNLUK_ALT:
        resim = ImageEnhance.Color(resim).enhance(min(1.25, DOYGUNLUK_HEDEF / doygunluk))
    return resim


def dogallastir(kaynak, hedef):
    """Fazla keskin üretimi sıradan telefon fotoğrafına yaklaştırır."""
    with Image.open(kaynak) as ac:
        resim = ac.convert("RGB")
    resim = resim.filter(ImageFilter.GaussianBlur(BULANIKLIK))
    resim = pozla(ImageEnhance.Color(resim).enhance(DOYGUNLUK).point(TON * 3))
    bilgi = Image.Exif()
    bilgi[0x010E] = SENTETIK_ISARETI.encode("ascii", "replace").decode()
    tampon = io.BytesIO()
    resim.save(tampon, "JPEG", quality=KALITE, exif=bilgi)
    Path(hedef).write_bytes(tampon.getvalue())


if __name__ == "__main__":
    for ad in sys.argv[1:]:
        yol = Path(ad)
        klasor = yol.parent / "dogal"
        klasor.mkdir(exist_ok=True)
        dogallastir(yol, klasor / f"{yol.stem}.jpg")
