"""Çekim yönetmeni: önce kare türü seçilir; bakış ve ağız onunla birlikte gelir. Dayanak: arastirma/tur5-cekim."""

import re
import zlib
from kurallar import (
    CEKIM_BAKIS as BAKIS,
    CEKIM_LENS_ORANI as LENS_ORANI,
    CEKIM_IFADELER as IFADELER,
    CEKIM_SICAK_IFADELER as SICAK_IFADELER,
    CEKIM_IS_IFADELERI as IS_IFADELERI,
    CEKIM_IS_IZI as _IS_IZI,
    CEKIM_YURUME_IZI as _YURUME_IZI,
    CEKIM_OTURMA_IZI as _OTURMA_IZI,
    CEKIM_POZ_IFADELERI as POZ_IFADELERI,
    KISI_SELFIE_IZI,
)


def _sayi(*anahtar):
    return zlib.crc32("|".join(map(str, anahtar)).encode())


def tur(hareket, kadraj, yakin, kimlik=False):
    """Ham eylemden okunur; duruş dolgusu eklenmeden önceki hal."""
    if kimlik:
        return "kimlik"
    if KISI_SELFIE_IZI in kadraj:
        return "selfie"
    if _IS_IZI.search(hareket):
        return "is"
    if _YURUME_IZI.search(hareket):
        return "yuruyus"
    if _OTURMA_IZI.search(hareket):
        return "oturma"
    return "portre" if yakin else "poz"


def sec(kare_turu, anahtar, sira):
    """(bakış, ağız, objektife bakıyor mu)"""
    k = _sayi(anahtar, sira, "bakis")
    lens, diger = BAKIS[kare_turu]
    objektif = not diger or k % 100 < LENS_ORANI[kare_turu]
    havuz = lens if objektif else diger
    ifadeler = {"is": IS_IFADELERI, "poz": POZ_IFADELERI}.get(kare_turu, IFADELER)
    return havuz[(k // 100) % len(havuz)], ifadeler[_sayi(anahtar, sira, "agiz") % len(ifadeler)], objektif


def kimlik_ifadesi(anahtar):
    """Kimlik portresi objektife bakar; ağız ve baş kişiden kişiye değişir."""
    bakis = sec("kimlik", anahtar, 0)[0]
    return f"{bakis}, {SICAK_IFADELER[_sayi(anahtar, 'kimlik') % len(SICAK_IFADELER)]}"
