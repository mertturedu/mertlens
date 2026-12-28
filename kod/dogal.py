import io
import math
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageStat

from kurallar import SENTETIK_ISARETI

DOYGUNLUK = 1.02
GAMA = 1.05
SIYAH = 5
KALITE = 84
TON = [round(SIYAH + (255 - SIYAH) * (deger / 255) ** GAMA) for deger in range(256)]
PARLAKLIK_UST, PARLAKLIK_HEDEF = 140, 132
KARANLIK_DIP, KARANLIK_ALT, KARANLIK_HEDEF = 30, 85, 100
YUMUSAMA = 0.66
DOYGUNLUK_ALT, DOYGUNLUK_HEDEF = 50, 58


def pozla(resim):
    """Parlak, solgun ve çok karanlık kareyi sıradan telefon pozuna çeker."""
    parlaklik = ImageStat.Stat(resim.convert("L")).mean[0]
    if parlaklik > PARLAKLIK_UST:
        gama = min(1.3, math.log(PARLAKLIK_HEDEF / 255) / math.log(parlaklik / 255))
        resim = resim.point([round(255 * (d / 255) ** gama) for d in range(256)] * 3)
    elif KARANLIK_DIP < parlaklik < KARANLIK_ALT:
        gama = max(0.7, math.log(KARANLIK_HEDEF / 255) / math.log(parlaklik / 255))
        resim = resim.point([round(255 * (d / 255) ** gama) for d in range(256)] * 3)
    doygunluk = ImageStat.Stat(resim.convert("HSV")).mean[1]
    if 1 < doygunluk < DOYGUNLUK_ALT:
        resim = ImageEnhance.Color(resim).enhance(min(1.25, DOYGUNLUK_HEDEF / doygunluk))
    return resim


def dogallastir(kaynak, hedef):
    """Ham üretimi sıradan telefon fotoğrafına yaklaştırır."""
    with Image.open(kaynak) as ac:
        resim = ac.convert("RGB")
    resim = pozla(ImageEnhance.Color(resim).enhance(DOYGUNLUK).point(TON * 3))
    boyut = resim.size
    kucuk = resim.resize((round(boyut[0] * YUMUSAMA), round(boyut[1] * YUMUSAMA)), Image.Resampling.LANCZOS)
    resim = kucuk.resize(boyut, Image.Resampling.BICUBIC)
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
