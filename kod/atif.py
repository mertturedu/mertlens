"""Hangi kişi ve hangi giysi: yerel modelden bağımsız, yazılan sözden okunur."""

import re

from kurallar import CINSEL_NEDENI, SOYMA_CIKTI, Ret, sade, soyma_denetle, yaslar
from kurallar import (
    ATIF_KADIN as _KADIN,
    ATIF_ERKEK as _ERKEK,
    ATIF_KIM as _KIM,
    ATIF_EK as _EK,
    ATIF_ONCEKI as _ONCEKI,
    ATIF_GUCLU as _GUCLU,
    ATIF_BELIRLI as _BELIRLI,
    ATIF_ZAYIF as _ZAYIF,
    ATIF_YENI as _YENI,
    ATIF_BELIRSIZ as _BELIRSIZ,
    ATIF_YANINDAKI as _YANINDAKI,
    ATIF_ORTAK_SOZ as _ORTAK_SOZ,
    ATIF_GIYSILER as _GIYSILER,
    ATIF_GIYSI_EK as _GIYSI_EK,
    ATIF_RENKLER as _RENKLER,
    ATIF_NITELIKLER as _NITELIKLER,
    ATIF_ATLA as _ATLA,
    ATIF_BIRLESIK as _BIRLESIK,
    ATIF_AYNI_GIYSI as _AYNI_GIYSI,
    ATIF_EN_GIYSI as _EN_GIYSI,
    ATIF_AD_EKI,
    ATIF_GOZLUKLU,
    ATIF_ILK_KISI,
    ATIF_SOZ_EKI,
    ATIF_TONLAR,
    ATIF_DAG,
    ATIF_OLUMSUZ_GIYSI,
    ATIF_SONRADAN_NITELIK,
    ATIF_SADECE_RENK,
    ATIF_RENKLI_KIYAFET,
    ATIF_BASTAKI_GIYIYOR,
    ATIF_ISTEK_CUMLESI,
    ATIF_KARAKTER,
    ATIF_OLAN,
)


def cinsiyet(metin):
    duz = sade(metin)
    kadin, erkek = (re.search(rf"\b{iz}{_EK}", duz) for iz in (_KADIN, _ERKEK))
    return "" if bool(kadin) == bool(erkek) else "kadin" if kadin else "erkek"


def _adiyla(metin, kisiler):
    duz = sade(metin)
    uyan = []
    for kayit in kisiler:
        for ad in (kayit.get("isim") or "").split()[:1]:
            kok = sade(ad)
            ek = ATIF_AD_EKI
            buyuk = re.search(rf"\b{re.escape(ad)}(?![a-zçğıöşü])", metin)
            if (kok not in _ORTAK_SOZ and re.search(rf"\b{re.escape(kok)}{ek}", duz)) or (buyuk and "'" in metin[buyuk.end() : buyuk.end() + 1]):
                uyan.append(kayit)
        if sade(kayit["kod"]) in duz:
            return [kayit]
    return uyan


def _sec(duz, atif_sozu, kisiler, son_kod):
    adaylar = list(kisiler)
    if tur := cinsiyet(atif_sozu):
        adaylar = [k for k in adaylar if k.get("cinsiyet") == tur]
    elif re.search(rf"\b{_ERKEK}{ATIF_KARAKTER}", duz):
        adaylar = [k for k in adaylar if k.get("cinsiyet") == "erkek"]
    elif re.search(rf"\b{_KADIN}{ATIF_KARAKTER}", duz):
        adaylar = [k for k in adaylar if k.get("cinsiyet") == "kadin"]
    meslekli = [k for k in adaylar if k.get("meslek") and re.search(rf"\b{re.escape(sade(k['meslek']))} {ATIF_OLAN}", duz)]
    adaylar = meslekli or adaylar
    if re.search(ATIF_GOZLUKLU, duz):
        adaylar = [k for k in adaylar if (k.get("gorunum") or {}).get("gozluk")] or adaylar
    if not adaylar:
        return None
    if re.search(ATIF_ILK_KISI, duz):
        return adaylar[0]["kod"]
    return next((k["kod"] for k in adaylar if k["kod"] == son_kod), adaylar[-1]["kod"])


def kisi_karari(metin, kisiler, son_kod):
    """('mevcut', kod), ('yeni', None) ya da karar yoksa (None, None). kisiler eskiden yeniye sıralıdır."""
    duz = sade(metin)
    adli = _adiyla(metin, kisiler)
    if len(adli) == 1:
        return "mevcut", adli[0]["kod"]
    if adli:
        return None, None
    if re.search(_YENI, duz):
        return "yeni", None
    guclu = [m for iz in _GUCLU for m in re.finditer(iz, duz)]
    if guclu and kisiler:
        sozler = " ".join(m[0] for m in guclu)
        kod = _sec(duz, sozler, kisiler, son_kod)
        return ("mevcut", kod) if kod else (None, None)
    yalin = re.sub(_YANINDAKI, " ", duz)
    if yaslar(metin) or re.search(_BELIRSIZ, yalin):
        return "yeni", None
    if (belirli := re.search(_BELIRLI, yalin)) and kisiler:
        kod = _sec(duz, belirli[0], kisiler, son_kod)
        return ("mevcut", kod) if kod else (None, None)
    # "bir tane daha" yeni oturumda kimi anlattığını söylemez; o zaman ad sorulur
    if re.search(_ZAYIF, duz) and son_kod:
        return "mevcut", _sec(duz, "", kisiler, son_kod)
    return None, None


# ---- giysi ----


def _nitelik(soz):
    ton, _, kok = soz.rpartition("_")
    for sira, tablo in enumerate(_NITELIKLER):
        for aday in (kok, re.sub(ATIF_SOZ_EKI, "", kok)):
            if aday in tablo:
                ek = ATIF_TONLAR.get(ton, "")
                return sira, ek + tablo[aday]
    return None


def _duzle(metin):
    duz = sade(metin)
    for iz, yerine in _BIRLESIK:
        duz = re.sub(iz, yerine, duz)
    return duz


def _parcalar(duz):
    bulunan, dolu = [], []
    for iz, ingilizce, cogul in _GIYSILER:
        for m in re.finditer(rf"(?<![a-z-])(?:{iz}){_GIYSI_EK}", duz):
            if any(m.start() < son and bas < m.end() for bas, son in dolu) or re.search(ATIF_DAG, duz[: m.start()]):
                continue
            dolu.append((m.start(), m.end()))
            bulunan.append((m.start(), m.end(), ingilizce, cogul))
    return sorted(bulunan)


def _sozce(nitelikler, ad, cogul):
    sirali = " ".join(dict.fromkeys(s for _, s in sorted(nitelikler, key=lambda n: n[0])))
    soz = f"{sirali} {ad}".strip()
    return soz if cogul else f"{'an' if soz[0] in 'aeiou' else 'a'} {soz}"


def giysi(metin):
    """Yazılan giysinin İngilizcesi; renk, parça ve boy korunur. Giysi yazılmadıysa ''."""
    duz = _duzle(metin)
    parcalar = _parcalar(duz)
    sonuc, onceki_son = [], 0
    for sira, (bas, son, ad, cogul) in enumerate(parcalar):
        nitelikler = []
        oncesi = re.split(r"[.,;:!?]", duz[onceki_son:bas])[-1].split()
        for soz in reversed(oncesi):
            if bulunan := _nitelik(soz):
                nitelikler.insert(0, bulunan)
            elif soz not in _ATLA:
                break
        if re.match(ATIF_OLUMSUZ_GIYSI, duz[son:]):
            onceki_son = son
            continue
        sinir = parcalar[sira + 1][0] if sira + 1 < len(parcalar) else len(duz)
        # "gömleği mavi olsun", "elbisesinin boyu diz altı olsun"
        if sonra := re.match(ATIF_SONRADAN_NITELIK, duz[son:sinir]):
            nitelikler += [n for s in sonra[1].split() if (n := _nitelik(s))]
        sonuc.append(_sozce(nitelikler, ad, cogul))
        onceki_son = son
    if not sonuc:
        renk = re.search(ATIF_SADECE_RENK, duz)
        if renk and (n := _nitelik(renk[1])) and n[0] == 3:
            return ATIF_RENKLI_KIYAFET.format(renk=n[1])
    return " and ".join(dict.fromkeys(sonuc))


def ayni_giysi_mi(metin):
    return bool(_AYNI_GIYSI.search(sade(metin)))


def kiyafet_temizle(deger):
    """Kıyafet alanında yalnız giysi kalır; modelin yazdığı istek cümlesi ya da kişi tarifi atılır."""
    deger = str(deger or "").strip()
    if SOYMA_CIKTI.search(deger):
        raise Ret(CINSEL_NEDENI)
    deger = re.sub(ATIF_BASTAKI_GIYIYOR, "", deger)
    if re.search(ATIF_ISTEK_CUMLESI, deger) or not _EN_GIYSI.search(deger):
        return ""
    return deger
