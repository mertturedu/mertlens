"""Türkçe poz sözünü kütüphanedeki poz adına bağlar; iskeleti deney/poz/kutuphane.py ve grup.py kurar."""

import random
import re

import sartlar
import yonetmen
from kurallar import kucult, sade
from kurallar import (
    POZ_TEKLI as TEKLI,
    POZ_GRUPLAR as GRUPLAR,
    POZ_SORULAN as SORULAN,
    POZ_BOYDAN as BOYDAN,
    POZ_YUZSUZ as YUZSUZ,
    POZ_OTURMA_ALANI as _OTURMA_ALANI,
    POZ_SOZLER as _SOZLER,
    POZ_EK_OLUMSUZ as _EK_OLUMSUZ,
    POZ_SONRA_OLUMSUZ as _SONRA_OLUMSUZ,
    POZ_HUY as _HUY,
    POZ_SEHIRLER as _SEHIRLER,
    POZ_IKAMET as _IKAMET,
    POZ_GOVDE as _GOVDE,
    POZ_EL as _EL,
    POZ_BIRLESIK as _BIRLESIK,
    POZ_KAPSAR as _KAPSAR,
    POZ_OTURUS as _OTURUS,
    POZ_DIKILIS as _DIKILIS,
    POZ_KAFILE as _KAFILE,
    POZ_OTURMA as _OTURMA,
    POZ_DURGUN as _DURGUN,
    POZ_DURGUN_OTURAN as _DURGUN_OTURAN,
    POZ_YASLANILAN,
    POZ_OTURMA_YERI_SOZLERI,
    POZ_AILELERI,
    POZ_GRUP_KARSILIKLARI,
    POZ_AYAKTA_SOZU,
    POZ_DURUSTAKI_YER,
    POZ_KADRAJ_IZLERI,
    POZ_OTURAN,
    POZ_OTURMA_YERI,
    POZ_AYAKTA,
    POZ_GRUP,
    POZ_EN_COK_KISI,
    POZ_IKAMET_PENCERESI,
    POZ_KUYRUK_AYIRICI,
    POZ_PARCA_AYIRICI,
    POZ_YASLILIK_SOZU,
)

# "omuz_ustunden" iki kütüphanede de var: tek kişide geriye bakış, iki kişide sohbet
ADLAR = frozenset(TEKLI) | frozenset(GRUPLAR)
ETIKETLER = GRUPLAR | {ad: etiket for ad, (etiket, _) in TEKLI.items()}
INGILIZCE = {ad: ingilizce for ad, (_, ingilizce) in TEKLI.items()}


def _yaslanma_mi(metin, duz, uyan):
    """sade() 'yaşlanmış' ile 'yaslanmış'ı aynılaştırır; ayrımı asıl yazı yapar."""
    if not uyan[0].startswith("yasl"):
        return True
    if POZ_YASLILIK_SOZU in kucult(metin)[uyan.start() : uyan.start() + len(POZ_YASLILIK_SOZU)]:
        return False
    if not metin.isascii():
        return True
    return bool(re.search(POZ_YASLANILAN, duz))


def _sozler(metin):
    """(istenen sözler, istemediği söylenen sözler)"""
    metin = sartlar.son_hali(metin)
    duz = sade(metin)
    evet, hayir = set(), set()
    for ad, iz in _SOZLER.items():
        for uyan in iz.finditer(duz):
            if ad in ("yaslanan", "geriye") and not _yaslanma_mi(metin, duz, uyan):
                continue
            if ad == "oturan" and _IKAMET.search(duz[: uyan.end()], max(0, uyan.start() - POZ_IKAMET_PENCERESI)):
                continue
            son = uyan.end()
            if _HUY.match(duz, son):
                continue
            olumsuz = _EK_OLUMSUZ.match(duz, son) or _SONRA_OLUMSUZ.match(duz, son)
            (hayir if olumsuz else evet).add(ad)
    return evet - hayir, hayir


def _sadelestir(sozler):
    t = set(sozler)
    for ad, icerdigi in _KAPSAR.items():
        if ad in t:
            t -= set(icerdigi)
    if "ayna" in t:
        t -= {"selfie", "foto_ceken"}
    if "geriye" in t:
        t.discard("yaslanan")
        t.add("oturan")
    if "merdiven" in t:
        t.discard("basamak")
    if "cene" in t and "yaslanan" in t:
        t.discard("yaslanan")
    if "omuz" in t:
        t -= {"sirt", "kameraya"}
        if "yan" in t:
            t = t - {"yan", "omuz"} | {"donup"}
    if "yan" in t and "kameraya" in t:
        t = t - {"yan"} | {"donup"}
    if "yaslanan" in t:
        if "sirt_dayali" in t:
            t = t - {"yaslanan"} | {"korkuluk_sirt" if "korkuluk" in t else "duvar_sirt"}
        elif "korkuluk" in t:
            t = t - {"yaslanan"} | {"korkuluk_on"}
        elif "tezgah" in t:
            t = t - {"yaslanan"} | {"tezgah_yan"}
    if "oturan" in t:
        for yer, yeni in POZ_OTURMA_YERI_SOZLERI:
            if yer in t:
                t = t - {yer} | {yeni}
        if t & set(_OTURUS):
            t.discard("oturan")
    if t & (set(_DIKILIS) | {"korkuluk_on", "korkuluk_sirt", "duvar_sirt", "tezgah_yan"}):
        t.discard("ayakta")
    return t


def _tekli(sozler):
    t = _sadelestir(sozler)
    if "ayna" in t:
        return "ayna_selfie"
    if "selfie" in t:
        return "selfie_oturan" if t & ({"oturan"} | set(_OTURUS)) else "selfie"
    if "omuz" in t and "oturan" in t:
        return "oturup_geriye_bakan" if not t - {"omuz", "oturan"} & (set(_GOVDE) | set(_EL)) else None
    govde = [s for s in t if s in _GOVDE]
    eller = [s for s in t if s in _EL]
    if len(eller) > 1 or len(govde) > 1:
        return None
    if not govde:
        return _EL[eller[0]] if eller else None
    govde = govde[0]
    if not eller:
        return _GOVDE[govde]
    el = eller[0]
    if (govde, el) in _BIRLESIK:
        return _BIRLESIK[govde, el]
    return _EL[el] if govde == "ayakta" else None


def _cogul(sozler, kac):
    t = set(sozler)
    if t & {"selfie", "ayna"}:
        return _KAFILE["selfie"].get(kac)
    if "bagdas" in t:
        t.add("yerde")
    if "oturan" in t and "sohbet" in t and not t & {"bank", "basamak", "yerde"}:
        t.add("masada")
    for soz, duzenler in _KAFILE.items():
        if soz in t:
            return duzenler.get(kac)
    return None


def istekten_poz(metin, kac_kisi=1):
    """Poz adı; söz yoksa, olumsuzsa ya da sözler tek iskelete sığmıyorsa None."""
    sozler, _ = _sozler(metin)
    return _tekli(sozler) if kac_kisi < 2 else _cogul(sozler, min(kac_kisi, POZ_EN_COK_KISI))


def poz_sozu_var(metin):
    """İstekte duruş söylenmişse (olumsuz da olsa) soru sorulmaz, kayıtlı seçim eklenmez."""
    evet, hayir = _sozler(metin)
    return any(s in _GOVDE or s in _EL for s in evet | hayir)


def istenmeyen_pozlar(metin):
    _, hayir = _sozler(metin)
    kokler = {_GOVDE.get(s) or _EL.get(s) for s in hayir} - {None}
    return kokler | {ad for kok in kokler for ad in TEKLI if ad.startswith(POZ_AILELERI.get(kok, (kok,)))}


def kare_pozlari(metin, kisiler):
    """Her karenin istenen pozu; kisiler karelerdeki kişi sayılarıdır ('ilk fotoğrafta', mekân sayımı ayrılır)."""
    adet = len(kisiler)
    metin = sartlar.son_hali(metin)
    yerler = sartlar.mekan_listesi(metin)
    ozel = {}
    if yerler and adet >= len(yerler):
        ilk = 1 if adet > len(yerler) else 0
        bas, kuyruk = metin.split(":", 1)
        parcalar = [p for p in re.split(POZ_KUYRUK_AYIRICI, kuyruk) if p.strip(" .!")]
        ozel = {ilk + i: p for i, (_, p) in enumerate(zip(yerler, parcalar))}
        genel = bas
    else:
        genel = []
        for parca in re.split(POZ_PARCA_AYIRICI, metin):
            if uyan := sartlar._SIRA_IZI.search(sade(parca)):
                sira = sartlar._SIRA[uyan[1]]
                no = adet - 1 if sira == -1 else min(sira, adet) - 1
                ozel[no] = f"{ozel[no]}, {parca}" if no in ozel else parca
            else:
                genel.append(parca)
        genel = ", ".join(genel)
    return [
        istekten_poz(ozel[no], kac) if no in ozel and poz_sozu_var(ozel[no]) else istekten_poz(genel, kac)
        for no, kac in enumerate(kisiler)
    ]


def grup_karsiligi(ad, kac):
    """Tek kişilik poz adı (menü, /poz) grup karesinde hangi düzene düşer; karşılığı yoksa None."""
    if kac < 2 or not ad:
        return ad if kac < 2 and ad in TEKLI else None
    if ad in GRUPLAR and ad not in TEKLI:
        return ad
    for on_ek, soz in POZ_GRUP_KARSILIKLARI:
        if ad.startswith(on_ek):
            return _KAFILE[soz].get(min(kac, POZ_EN_COK_KISI))
    return None


def _oto_izi(*izler):
    return tuple((re.compile(iz), adlar) for iz, adlar in izler)


_OTURAN_IZI = _oto_izi(*POZ_OTURAN)
_OTURMA_YERI = _oto_izi(*POZ_OTURMA_YERI)
_AYAKTA_IZI = _oto_izi(*POZ_AYAKTA)
_GRUP_IZI = _oto_izi(*POZ_GRUP)


def oto_poz(hareket_ingilizce, kac_kisi=1, tohum=0, haric=()):
    """İsteme yazılmış eyleme uyan poz; iskeleti olmayan bir iş anlatılıyorsa None (zorla duruş verilmez)."""
    metin = " ".join(str(hareket_ingilizce or "").lower().split())
    rastgele = random.Random(f"{tohum}")
    if kac_kisi > 1:
        for iz, soz in _GRUP_IZI:
            if iz.search(metin):
                ad = _KAFILE[soz].get(min(kac_kisi, POZ_EN_COK_KISI)) if soz else None
                return None if ad in haric else ad
        return None
    metin = metin.replace(yonetmen.YARIM_AN, "").strip(" ,.")
    oturuyor = bool(_OTURMA.search(metin)) and not re.search(POZ_AYAKTA_SOZU, metin)
    # "standing by a window" durağan sayılsın: yer sözü duruşu değiştirmez
    govde = re.sub(*POZ_DURUSTAKI_YER, metin)
    duragan = not metin or yonetmen.duragan(govde)
    for iz, adlar in (_OTURAN_IZI + (_OTURMA_YERI if duragan else ())) if oturuyor else _AYAKTA_IZI:
        if iz.search(metin):
            ad = rastgele.choice(adlar) if adlar else None
            return None if ad in haric else ad
    if not duragan:
        return None
    havuz = [ad for ad in (_DURGUN_OTURAN if oturuyor else _DURGUN) if ad not in haric]
    return rastgele.choice(havuz) if havuz else None


def kadraj_adi(kadraj_ingilizce):
    """İstemdeki kadraj sözünün kütüphanedeki adı; söz yoksa None."""
    metin = str(kadraj_ingilizce or "").lower()
    if "selfie" in metin:
        return "bel"
    for iz, ad in POZ_KADRAJ_IZLERI:
        if re.search(iz, metin):
            return ad
    return None


def menu():
    """(değer, etiket) listesi: /poz menüsü."""
    return [("oto", "Oto (uygulama seçsin)"), ("kapali", "Kapalı (duruş yalnız yazıyla)")] + [
        (ad, etiket) for ad, (etiket, _) in TEKLI.items()
    ]


def addan(cevap):
    """Ad, menü etiketi ya da Türkçe söz -> 'oto', 'kapali', poz adı ya da None."""
    duz = " ".join(sade(str(cevap)).split())
    if duz in ("oto", "kapali") or duz in ADLAR:
        return duz
    for ad, etiket in ETIKETLER.items():
        if sade(etiket) == duz:
            return ad
    return istekten_poz(str(cevap))
