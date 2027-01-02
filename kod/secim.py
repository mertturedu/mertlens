"""Sohbetten seçilen yer, kişi sayısı, uzaklık ve 'son resim' sözü. 'oto' hiçbir şeye karışmaz."""

import re

import eslik
import sartlar
from kurallar import sade

MESAFELER = {
    "yakin": "a close-up shot",
    "bel": "a waist-up shot from a few steps away",
    "boydan": "a full-length shot, head to toe",
    "uzak": "a wide shot from about six metres away, the whole body small in the frame with the place all around",
}
_MESAFE_SOZU = re.compile(r"\b(?:yakin cekim|yakindan|selfie|ozcekim)")
_SON_RESIM = re.compile(r"\b(?:(?:en )?son|az onceki|onceki) (?:cizilen )?(?:resim|resm|foto|fotograf|kare)\w*")
_YENILE = re.compile(r"\b(?:yeniden|tekrar|yenile|bastan)\b")
_DEGISIKLIK = re.compile(r"\b(?:duzenle\w*|degistir\w*|olsun|olmasin|sil|kaldir|rengi\w*)\b")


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


MEKANLAR = (("kafede", "a small cafe"), ("parkta", "a city park"), ("evde", "a living room at home"), ("sahilde", "a seaside promenade"))
RENKLER = {"siyah": "black", "beyaz": "white", "kırmızı": "red", "mavi": "blue", "yeşil": "green"}
BOYLAR = {"diz üstü": "above the knee", "diz boyu": "knee length", "diz altı": "below the knee", "uzun": "ankle length"}
# sözün kökü: boyu da sorulsun mu
GIYSILER = {
    "elbise": True, "etek": True, "tisort": False, "gomlek": False, "kazak": False, "mont": False, "ceket": False,
    "pantolon": False, "palto": False, "hirka": False, "sweatshirt": False,
}
_RENK_SOZU = re.compile(
    r"\b(?:kirmizi|mavi|siyah|beyaz|yesil|sari|mor|pembe|turuncu|gri|kahverengi|lacivert|bordo|bej|krem|haki|turkuaz"
    r"|desenli|cizgili|cicekli|kareli|renkli|kot)\b"
)
_BOY_SOZU = re.compile(r"\b(?:kisa|uzun|mini|midi|maksi|maxi|diz|bilek)")


def giysi(metin):
    duz = sade(metin)
    return next((ad for ad in GIYSILER if re.search(rf"\b{ad}", duz)), None)


def giysiyi_isle(plan, renk="", boy=""):
    """Sorulan renk ve boy her karenin giysisine eklenir (İngilizce söz bekler)."""
    sozler = [(renk, f"{renk} in colour"), (boy, boy)]

    def ekle(kare):
        giysi = kare.get("kiyafet") or "clothes"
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
    kalan = re.sub(r"(?i)^(?:de|da|deki|daki)\b\s*", "", kalan)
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
