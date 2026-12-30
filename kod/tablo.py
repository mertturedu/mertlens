import argparse
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from kurallar import sentetik_exif

KOK = Path(__file__).resolve().parents[1]
UZANTILAR = {".jpg", ".jpeg", ".png", ".webp"}
HUCRE = 512
ETIKET = 40
YAZI_TIPI = "/System/Library/Fonts/Supplemental/Arial.ttf"


def ac(yol):
    with Image.open(yol) as resim:
        return ImageOps.exif_transpose(resim).convert("RGB")


def tablo_yaz(ogeler, hedef, isaretli=True):
    sutun = math.ceil(math.sqrt(len(ogeler)))
    satir = math.ceil(len(ogeler) / sutun)
    tuval = Image.new("RGB", (sutun * HUCRE, satir * (HUCRE + ETIKET)), "white")
    cizim = ImageDraw.Draw(tuval)
    yazi = ImageFont.truetype(YAZI_TIPI, 26) if Path(YAZI_TIPI).exists() else ImageFont.load_default(size=26)
    for sira, (etiket, yol) in enumerate(ogeler):
        x = sira % sutun * HUCRE
        y = sira // sutun * (HUCRE + ETIKET)
        kucuk = ImageOps.contain(ac(yol), (HUCRE, HUCRE), Image.Resampling.LANCZOS)
        tuval.paste(kucuk, (x + (HUCRE - kucuk.width) // 2, y + (HUCRE - kucuk.height) // 2))
        cizim.text((x + 8, y + HUCRE + 6), etiket, fill="black", font=yazi)
    tuval.save(hedef, "JPEG", quality=90, **({"exif": sentetik_exif()} if isaretli else {}))


def kor_hazirla(yeniler, referans_klasoru, tohum):
    adaylar = sorted(y for y in referans_klasoru.iterdir() if y.suffix.lower() in UZANTILAR)
    if len(adaylar) < len(yeniler):
        sys.exit(f"Referans klasöründe en az {len(yeniler)} görsel olmalı, {len(adaylar)} var.")
    rastgele = random.Random(tohum)
    karisik = [("yeni", y) for y in yeniler]
    karisik += [("referans", y) for y in rastgele.sample(adaylar, len(yeniler))]
    rastgele.shuffle(karisik)

    olculer = []
    for _, yol in karisik:
        olculer.extend(ac(yol).size)
    kenar = min(olculer)

    klasor = KOK / "denetim" / "kor"
    klasor.mkdir(parents=True, exist_ok=True)
    for eski in klasor.glob("*.jpg"):
        if eski.stem.isdigit() or eski.name == "tablo.jpg":
            eski.unlink()

    anahtar, ogeler = {}, []
    for no, (kaynak, yol) in enumerate(karisik, 1):
        temiz = Image.new("RGB", (kenar, kenar))
        temiz.paste(ImageOps.fit(ac(yol), (kenar, kenar), Image.Resampling.LANCZOS))
        hedef = klasor / f"{no}.jpg"
        temiz.save(hedef, "JPEG", quality=90)
        ogeler.append((str(no), hedef))
        anahtar[str(no)] = {"kaynak": kaynak, "dosya": str(yol.resolve())}

    tablo_yaz(ogeler, klasor / "tablo.jpg", isaretli=False)
    anahtar_yolu = klasor.parent / "kor-anahtar.json"
    anahtar_yolu.write_text(
        json.dumps({"tohum": tohum, "gorseller": anahtar}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Kör test: {klasor} ({len(karisik)} görsel, {kenar}x{kenar}); anahtar: {anahtar_yolu}")


def main():
    ayristirici = argparse.ArgumentParser(description="Görsel tablosu ve kör test hazırlar.")
    ayristirici.add_argument("klasor", type=Path)
    ayristirici.add_argument("--kor", type=Path, metavar="REFERANS_KLASORU")
    ayristirici.add_argument("--tohum", type=int, default=1)
    secenek = ayristirici.parse_args()

    if not secenek.klasor.is_dir():
        sys.exit(f"Klasör yok: {secenek.klasor}")
    if secenek.kor and not secenek.kor.is_dir():
        sys.exit(f"Referans klasörü yok: {secenek.kor}")
    yeniler = sorted(secenek.klasor.glob("*.png"))
    if not yeniler:
        sys.exit(f"PNG bulunamadı: {secenek.klasor}")

    hedef = secenek.klasor / "tablo.jpg"
    tablo_yaz([(y.stem, y) for y in yeniler], hedef)
    print(f"Tablo: {hedef} ({len(yeniler)} görsel)")
    if secenek.kor:
        kor_hazirla(yeniler, secenek.kor, secenek.tohum)


if __name__ == "__main__":
    main()
