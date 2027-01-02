"""Sohbetten seçilen yer, kişi sayısı, uzaklık ve 'son resim' sözü. 'oto' hiçbir şeye karışmaz."""

import re

import eslik
import sartlar
from kurallar import sade
from kurallar import (
    SECIM_MESAFELER as MESAFELER,
    SECIM_MESAFE_SOZU as _MESAFE_SOZU,
    SECIM_SON_RESIM as _SON_RESIM,
    SECIM_YENILE as _YENILE,
    SECIM_DEGISIKLIK as _DEGISIKLIK,
    SECIM_MEKANLAR as MEKANLAR,
    SECIM_RENKLER as RENKLER,
    SECIM_BOYLAR as BOYLAR,
    SECIM_GIYSILER as GIYSILER,
    SECIM_RENK_SOZU as _RENK_SOZU,
    SECIM_BOY_SOZU as _BOY_SOZU,
    SECIM_RENGIN_YAZILISI,
    SECIM_GIYSI_YOK,
    SECIM_BASTAKI_EK,
)


def uygula(plan, metin, ayarlar, mekan_ingilizce=""):
    """Kullanıcının bu istekte yazdığı söz, kayıtlı seçimden önce gelir."""
    if plan.get("niyet") not in ("yeni_kisi", "foto_ekle", "tek_gorsel"):
        return plan
    duz = sade(metin)
    ek = {}
    if mekan_ingilizce and not any(o.get("tur") == "mekan" for o in plan.get("istenenler") or ()):
        ek["sahne"] = mekan_ingilizce
    if plan["niyet"] != "tek_gorsel":
        kisi_sayisi = ayarlar.get("kisi", "oto")
        if kisi_sayisi != "oto" and not eslik.istek(metin):
            ek["eslik"] = "" if kisi_sayisi == "1" else f"arkadas:{int(kisi_sayisi) - 1}"
        mesafe = ayarlar.get("mesafe", "oto")
        if mesafe != "oto" and not (sartlar.UZAK_SOZU.search(duz) or _MESAFE_SOZU.search(duz)):
            ek["kadraj"] = MESAFELER[mesafe]
            # söylenmeyen arkadaş uzak kadrajı yeniden yakınlaştırıyor
            if mesafe == "uzak" and kisi_sayisi == "oto" and not eslik.istek(metin):
                ek["eslik"] = ""
    return plan | {"kareler": [k | ek for k in plan["kareler"]]}


def giysi(metin):
    duz = sade(metin)
    return next((ad for ad in GIYSILER if re.search(rf"\b{ad}", duz)), None)


def giysiyi_isle(plan, renk="", boy=""):
    """Sorulan renk ve boy her karenin giysisine eklenir (İngilizce söz bekler)."""
    sozler = [(renk, SECIM_RENGIN_YAZILISI.format(renk=renk)), (boy, boy)]

    def ekle(kare):
        giysi = kare.get("kiyafet") or SECIM_GIYSI_YOK
        duz = giysi.lower().replace("-", " ")
        eksik = [soz for aranan, soz in sozler if aranan and aranan not in duz]
        return kare | {"kiyafet": ", ".join([giysi, *eksik])} if eksik else kare

    if not (renk or boy):
        return plan
    return plan | {"kareler": [ekle(k) for k in plan["kareler"]]}


def son_resim_istegi(metin):
    """(tür, kalan istek); tür: None, 'duzenle' ya da 'yeni'. Yeniden çizim mevcut yoldan gider."""
    duz = sade(metin)
    uyan = _SON_RESIM.search(duz)
    if not uyan or _YENILE.search(duz):
        return None, metin
    sozler = metin.split()
    bas = len(duz[: uyan.start()].split())
    son = bas + len(uyan[0].split())
    kalan = " ".join(sozler[:bas] + sozler[son:]).strip(" ,:.")
    kalan = re.sub(SECIM_BASTAKI_EK, "", kalan)
    return ("duzenle" if _DEGISIKLIK.search(sade(kalan)) else "yeni"), kalan


def son_resim(kisiler_klasoru):
    """En son çizilen kişi karesi: (kod, yol) ya da None."""
    adaylar = [
        y for kalip in ("*/*-t*.png", "*/duzen/*-t*.png") for y in kisiler_klasoru.glob(kalip)
    ]
    if not adaylar:
        return None
    yol = max(adaylar, key=lambda y: y.stat().st_mtime)
    kod = yol.parent.parent.name if yol.parent.name == "duzen" else yol.parent.name
    return kod, yol
