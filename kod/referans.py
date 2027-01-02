"""Sahne karelerine portrenin yalnız baş-omuz kırpımını verir; kıyafet ve poz kopyalanmasın."""

import json
import os
from pathlib import Path

from PIL import Image

import kurallar
import ortak
import yuz
from kurallar import sentetik_exif
from kurallar import (
    REFERANS_KENAR as KENAR,
    REFERANS_DIKEY,
    REFERANS_BOYU,
)

AD = "kimlik.png"


def kirpim(portre):
    if os.environ.get("STUDYO_KIRPIM") == "0":
        return portre
    try:
        asil = kurallar.referans_denetle(str(portre))
        bulunan = yuz.yuz_bul(asil)
    except (ValueError, OSError):
        return portre
    if bulunan is None:
        return portre
    x, y, gen, yuk = bulunan
    hedef = Path(asil).with_name(AD)
    with Image.open(asil) as ac:
        kenar = min(round(KENAR * max(gen, yuk)), ac.width, ac.height)
        sol = min(max(x + gen // 2 - kenar // 2, 0), ac.width - kenar)
        ust = min(max(y + round(yuk * REFERANS_DIKEY) - kenar // 2, 0), ac.height - kenar)
        ac.convert("RGB").crop((sol, ust, sol + kenar, ust + kenar)).resize((REFERANS_BOYU, REFERANS_BOYU), Image.LANCZOS).save(hedef, exif=sentetik_exif())
    bilgi = json.loads(Path(asil).with_suffix(".json").read_text(encoding="utf-8"))
    bilgi |= {"sha256": ortak.sha256(hedef), "genislik": REFERANS_BOYU, "yukseklik": REFERANS_BOYU, "kaynak": Path(asil).name}
    hedef.with_suffix(".json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=2), encoding="utf-8")
    return hedef
