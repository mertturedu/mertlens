"""Karede asıl kişinin yanında kim var, nasıl duruyorlar ve ortam ne kadar canlı."""

import re
import zlib

from kurallar import rakamla, sade
from kurallar import (
    ESLIK_DAGILIM as DAGILIM,
    ESLIK_GULUS as _GULUS,
    ESLIK_HAFIF as _HAFIF,
    ESLIK_KONUSUR as _KONUSUR,
    ESLIK_DALGIN as _DALGIN,
    ESLIK_TEK_IFADELER as TEK_IFADELER,
    ESLIK_POZ as _POZ,
    ESLIK_IS as _IS,
    ESLIK_SELFIE as SELFIE,
    ESLIK_KADINLAR as _KADINLAR,
    ESLIK_ERKEKLER as _ERKEKLER,
    ESLIK_SAKALLI as _SAKALLI,
    ESLIK_BUYUKLER as _BUYUKLER,
    ESLIK_GIYSILER as _GIYSILER,
    ESLIK_YASLAR as _YASLAR,
    ESLIK_AYIRT as _AYIRT,
    ESLIK_YASAM as _YASAM,
    ESLIK_YASAM_GENEL as _YASAM_GENEL,
    ESLIK_YALNIZ as _YALNIZ,
    ESLIK_TURLER as _TURLER,
    ESLIK_CEKEN as _CEKEN,
    ESLIK_KIMLE as _KIMLE,
    ESLIK_YANINDA as _YANINDA,
    ESLIK_KATILIM as KATILIM,
    ESLIK_GENC_YERI as _GENC_YERI,
    ESLIK_YETISKIN_YERI as YETISKIN_YERI,
    ESLIK_TEK_MESLEKTAS as TEK_MESLEKTAS,
    ESLIK_ONDE as _ONDE,
    ESLIK_BAKIS_NOKTASI as BAKIS_NOKTASI,
    ESLIK_SAYILI,
    ESLIK_COGUL,
    ESLIK_EN_COK,
    ESLIK_COGUL_DAGILIMI,
    ESLIK_SAKAL_SOZLERI,
    ESLIK_KISI,
    ESLIK_YASI_YAZILI,
    ESLIK_MOBILYALI,
    ESLIK_SAKIN_ONEKI,
)


def _sec(havuz, *anahtar):
    return havuz[zlib.crc32("|".join(map(str, anahtar)).encode()) % len(havuz)]


def istek(metin):
    """('yalniz', 0), (tür, sayı) ya da kullanıcı bir şey demediyse None."""
    duz = _CEKEN.sub(" ", rakamla(sade(metin)))
    if _YALNIZ.search(duz):
        return "yalniz", 0
    for tur, iz in _TURLER:
        uyan = re.search(iz, duz)
        if not uyan:
            continue
        sayi = re.search(rf"\b{ESLIK_SAYILI}", duz)
        cogul = re.search(rf"{iz}\w*(?:lar|ler)|{ESLIK_COGUL}", duz)
        return tur, min(ESLIK_EN_COK, int(sayi[1]) if sayi else 2 if cogul else 1)
    return None


def yanindasiz(hareket):
    """Planlayıcının harekete yazdığı "ailesiyle" sözü modele çocuk da çizdiriyor; yanındakileri program ekler."""
    return _YANINDA.sub("", str(hareket or "")).strip(" ,.")


def _turler(metin):
    duz = _CEKEN.sub(" ", rakamla(sade(metin)))
    return [tur for tur, iz in _TURLER if re.search(iz, duz)]


def dagit(metin, kareler, niyet):
    """Her kareye yanındakileri yazar; yeni kişinin ilk karesi kimlik portresidir ve tek kalır."""
    istenen, turler = istek(metin), _turler(metin)
    sayili = re.search(rf"\b{ESLIK_SAYILI}", rakamla(sade(metin)))
    yeni = []
    for sira, kare in enumerate(kareler):
        # tek karede istenen arkadaş, kimlik portresi diye silinmez
        portre = niyet == "yeni_kisi" and sira == 0 and (len(kareler) > 1 or not istenen)
        if portre or (istenen and istenen[0] == "yalniz"):
            eslik = ""
        elif istenen:
            sirasi = max(0, sira - (niyet == "yeni_kisi"))
            kac = istenen[1] if sayili or istenen[1] == 1 else ESLIK_COGUL_DAGILIMI[sirasi % len(ESLIK_COGUL_DAGILIMI)]
            eslik = f"{turler[sirasi % len(turler)]}:{kac}"
        else:
            kac = DAGILIM[(sira - (niyet == "yeni_kisi")) % len(DAGILIM)]
            eslik = f"arkadas:{kac}" if kac else ""
        temiz = {a: yanindasiz(kare[a]) for a in ("hareket", "eylem") if kare.get(a)}
        yeni.append(kare | temiz | {"eslik": eslik})
    return yeni


def yaz(metin):
    """Kullanıcı yanındakiler için bir şey dediyse kare alanı, demediyse boş sözlük."""
    istenen = istek(metin)
    if not istenen:
        return {}
    return {"eslik": "" if istenen[0] == "yalniz" else f"{istenen[0]}:{istenen[1]}"}


def coz(eslik):
    tur, _, kac = str(eslik or "").partition(":")
    return (tur, int(kac)) if kac.isdigit() and 0 < int(kac) <= ESLIK_EN_COK else ("", 0)


def _sakalli(kisi):
    return any(s in kisi for s in _SAKALLI)


def yanindakiler(tur, kac, anahtar, sira, cinsiyet, asil_gorunum, asil_kiyafet):
    """Asıl kişiden saçı ve giysisi belirgin farklı yetişkinler."""
    ayni_sac = {s for s in _AYIRT if s in asil_gorunum.lower()}
    kisiler, giysiler = [], [g for g in _GIYSILER if not set(g.split()[1:-1]) & set(asil_kiyafet.lower().split())]
    for n in range(kac):
        if tur == "es" and n == 0:
            havuz = _ERKEKLER if cinsiyet == "kadin" else _KADINLAR
        elif tur == "aile" and n == 0:
            havuz = _BUYUKLER
        else:
            havuz = _KADINLAR if (zlib.crc32(f"{anahtar}|{sira}".encode()) + n) % 2 else _ERKEKLER
        sakal_var = any(s in asil_gorunum.lower() for s in ESLIK_SAKAL_SOZLERI) or any(_sakalli(x[0]) for x in kisiler)
        uygun = [k for k in havuz if k not in {x[0] for x in kisiler} and not any(s in k for s in ayni_sac)
                 and not (sakal_var and _sakalli(k))] or list(havuz)
        kalan = [g for g in giysiler if g.split()[-1] not in {x[1].split()[-1] for x in kisiler}] or giysiler
        kisiler.append((_sec(uygun, anahtar, sira, n), _sec(kalan, anahtar, sira, n, "giysi")))
    ekler = []
    for n, (kisi, giysi) in enumerate(kisiler):
        yas = "" if kisi.startswith(ESLIK_YASI_YAZILI) else f" {_sec(_YASLAR, anahtar, sira, n, 'yas')}"
        ekler.append(ESLIK_KISI.format(kisi=kisi, yas=yas, giysi=giysi))
    return ekler


def _gecer(iz, sahne):
    return re.search(rf"(?i)\b(?:{iz})(?:e?s)?\b", sahne or "")


def etkilesim(kac, sahne, anahtar, sira, selfie=False):
    """(diziliş, asıl kişinin ifadesi, poz mu)"""
    if selfie:
        return SELFIE[kac], _GULUS, True
    if zlib.crc32(f"{anahtar}|{sira}|tur".encode()) % 2:
        havuz = next(h for iz, h in _IS if not iz or _gecer(iz, sahne))
        return *_sec(havuz[kac], anahtar, sira), False
    return *_sec(_POZ[kac], anahtar, sira), True


def tek_ifade(anahtar, sira):
    return _sec(TEK_IFADELER, anahtar, sira, "ifade")


def onde(anahtar, sira, sahne="", insanli=True):
    mobilyali = _gecer(ESLIK_MOBILYALI, sahne)
    secilen = _sec(_ONDE if mobilyali else (_ONDE[0], ""), anahtar, sira, "onde")
    return "" if secilen == _ONDE[0] and not insanli else secilen


def yetiskin_mekani(sahne):
    """Okul gibi yerlerde arka plana genç yüzler çiziliyor; yerine yetişkinlerin odası yazılır."""
    return YETISKIN_YERI if _GENC_YERI.search(sahne or "") else sahne


def yetiskin_hareketi(hareket):
    return "" if _GENC_YERI.search(hareket or "") else hareket


def yasam(sahne, anahtar="", sira=0):
    if sahne == YETISKIN_YERI:
        return TEK_MESLEKTAS
    if sahne.startswith(ESLIK_SAKIN_ONEKI):
        return ""
    for iz, havuz in _YASAM:
        if _gecer(iz, sahne):
            return _sec(havuz, anahtar, sira)
    return _YASAM_GENEL[0]
