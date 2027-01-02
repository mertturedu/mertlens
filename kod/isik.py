"""Hava, saat ve mekâna göre ışık ve gölge; her kare aynı güneşi almaz. Dayanak: arastirma/tur6-gorunum/01 ve 02."""

import random
import re
import zlib
from kurallar import (
    ISIK_GECE as GECE,
    ISIK_DIS as DIS,
    ISIK_IC as IC,
    ISIK_ARAC as ARAC,
    ISIK_HAVA as HAVA,
    ISIK_TEMASSIZ as TEMASSIZ,
    ISIK_GUNESLI as GUNESLI,
    ISIK_DUZ as DUZ,
    ISIK_YERLER as YERLER,
    ISIK_AGAC as AGAC,
    ISIK_TEMAS as TEMAS,
    ISIK_RUZGAR as RUZGAR,
    ISIK_ODA_ISIGI as ODA_ISIGI,
    ISIK_ODALAR as ODALAR,
    ISIK_ODA_AGIRLIK as ODA_AGIRLIK,
    ISIK_YASANMIS as YASANMIS,
    ISIK_ISTEK_DIS as ISTEK_DIS,
    ISIK_ISTEK_IC as ISTEK_IC,
    ISIK_OZEL as OZEL,
    ISIK_ARKADAKILER as ARKADAKILER,
    ISIK_ARKADAKILER_IC as ARKADAKILER_IC,
    ISIK_SOGUK_GIYSI,
    ISIK_ILIK_GIYSI,
    ISIK_SICAK_GIYSI,
    ISIK_AMPUL_OLASILIGI,
    ISIK_AKSAM_PAYI,
    ISIK_YANLAR,
    ISIK_RUZGAR_SOZU,
    ISIK_GENIS_KARE_IZLERI,
    KISI_GIYSI_BASI,
    KISI_GUNDUZ_EKI,
)


def oda_adi(sahne):
    return next((a for a, iz in ODALAR if re.search(iz, sahne, re.IGNORECASE)), "salon")


def _zar(*anahtar):
    return random.Random(zlib.crc32("|".join(map(str, anahtar)).encode()))


def _agirlikli(zar, agirlik):
    return zar.choices(list(agirlik), list(agirlik.values()))[0]


def _mevsim(giysi):
    """0 ılık, 1 sıcak, 2 soğuk."""
    if re.search(ISIK_SOGUK_GIYSI, giysi):
        return 2
    if re.search(ISIK_ILIK_GIYSI, giysi):
        return 0
    return 1 if re.search(ISIK_SICAK_GIYSI, giysi) else 0


def icerisi(sahne, istek=""):
    metin = f"{sahne} {istek}"
    return bool(ARAC.search(metin)) or (not DIS.search(metin) and bool(IC.search(metin)))


def sec(sahne, istek="", giysi="", anahtar=""):
    """Karenin ışık durumu; None ise istemdeki özel ışığa dokunulmaz."""
    metin = f"{sahne} {istek}"
    zar = _zar(anahtar, "isik")
    aksam = bool(GECE.search(metin))
    if icerisi(sahne, istek):
        ad = next((d for iz, d in ISTEK_IC if re.search(iz, istek, re.IGNORECASE)), None)
        if ad == "tavan":
            return ("ampul" if "bulb" in istek.lower() or zar.random() < ISIK_AMPUL_OLASILIGI else "tavan_gece") if aksam else "tavan_gunduz"
        if ad or OZEL.search(istek):
            return ad
        oda = "arac" if ARAC.search(metin) else oda_adi(sahne)
        return _agirlikli(zar, ODA_AGIRLIK[oda][aksam])
    ad = next((d for iz, d in ISTEK_DIS if re.search(iz, istek, re.IGNORECASE)), None)
    if not ad and OZEL.search(istek):
        return None
    if not ad and aksam:
        ad = "aksam"
    if ad == "aksam":
        return _agirlikli(zar, ISIK_AKSAM_PAYI)
    if ad:
        return ad
    mevsim = _mevsim(giysi)
    pay = {d: a[2 + mevsim] for d, a in HAVA.items() if a[2 + mevsim]}
    if not AGAC.search(sahne):
        pay["acik_golge"] = pay.get("acik_golge", 0) + pay.pop("benek", 0)
    return _agirlikli(zar, pay)


def cumle(ad, sahne="", anahtar="", istek="", genis=True):
    if ad in ODA_ISIGI:
        return ODA_ISIGI[ad].format(a=_zar(anahtar, "yan").choice(ISIK_YANLAR))
    gok, golge = HAVA[ad][:2]
    parcalar = [gok, golge]
    yer = next((y for y in YERLER if re.search(y[0], sahne, re.IGNORECASE)), None)
    if yer and genis:
        if ad in GUNESLI:
            parcalar.append(yer[1])
        elif ad in DUZ:
            parcalar.append(yer[2])
        elif ad == "islak":
            parcalar.append(yer[3])
        if ad not in TEMASSIZ:
            parcalar.append(TEMAS.format(yer[4]))
    if re.search(ISIK_RUZGAR_SOZU, istek):
        parcalar.append(RUZGAR)
    return " ".join(parcalar)


def adi(istem):
    """İstemde yazılı ışık durumunun adı; son işlem buna göre pozlar."""
    for ad, metin in ODA_ISIGI.items():
        if metin.split(" {a}")[0] in istem:
            return ad
    return next((ad for ad, (gok, *_) in HAVA.items() if gok in istem), "")


def ekle(istem, sahne, isik="", anahtar=""):
    giysi = re.search(re.escape(KISI_GIYSI_BASI) + r"([^.]*)", istem)
    istek = isik.strip()
    if not istek and (bulunan := OZEL.search(istem)):
        return istem if not GECE.search(sahne) else _bagla(istem, sahne, bulunan.group(), anahtar)
    return _bagla(istem, sahne, istek, anahtar, giysi.group(1) if giysi else "")


def _bagla(istem, sahne, istek, anahtar, giysi=""):
    ad = sec(sahne, istek, giysi, anahtar)
    if not ad:
        return istem
    if ad in ODA_ISIGI:
        istem = istem.replace(ARKADAKILER, ARKADAKILER_IC)
    if ad in ("mavi_saat", "gece") or (ad in ODA_ISIGI and GECE.search(f"{sahne} {istek}")) or ad == "flas":
        istem = istem.replace(f"{KISI_GUNDUZ_EKI}.", ".")
    genis = any(iz in istem for iz in ISIK_GENIS_KARE_IZLERI)
    yasanmis = YASANMIS.get(oda_adi(sahne)) if ad in ODA_ISIGI and not ARAC.search(sahne) else None
    return " ".join(filter(None, (istem, cumle(ad, sahne, anahtar, istek, genis), yasanmis)))
