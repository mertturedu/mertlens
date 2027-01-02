"""Kullanıcının istediği ayrıntıları ayıklar ve karelere kodla işler."""

import re

from kurallar import arka_plan_temizle, sade
from kurallar import (
    SART_TURLER as TURLER,
    SART_SEMA as SEMA,
    SART_KURAL as KURAL,
    SART_HAVA as _HAVA,
    SART_ISIK_SOZU as _ISIK_SOZU,
    SART_SAYAC as _SAYAC,
    SART_ISTEGIN_KENDISI as _ISTEGIN_KENDISI,
    SART_KESIN as _KESIN,
    SART_INSAN as INSAN,
    SART_UZAK_SOZU as UZAK_SOZU,
    SART_UZAK_KADRAJ as _UZAK_KADRAJ,
    SART_YAKIN_KADRAJ as _YAKIN_KADRAJ,
    SART_SADE_ISTEK as _SADE_ISTEK,
    SART_TERS as _TERS,
    SART_SIRA as _SIRA,
    SART_SIRA_IZI as _SIRA_IZI,
    SART_YASADIGI_YER as _YASADIGI_YER,
    SART_YALNIZ_ESLIK as _YALNIZ_ESLIK,
    SART_OLUMSUZ as _OLUMSUZ,
    SART_SOZ_OLUMSUZ as _SOZ_OLUMSUZ,
    SART_VAZGECILEN as _VAZGECILEN,
    SART_ISTENMEYEN as _ISTENMEYEN,
    SART_GIYSI as _GIYSI,
    SART_KAMERAYA_BAKMAYAN,
    SART_SIRA_ONU,
    SART_SOZ_AYIRICI,
    SART_ADET_KUYRUGU,
    SART_YER_AYIRICI,
    SART_YER_EKI,
    SART_YER_EN_COK_SOZ,
    SART_PARCA,
    SART_BASTAKI_HEP,
    SART_BASTAKI_GIYIYOR,
    SART_GIYSI_SOZU,
    SART_YAS_SOZU,
    SART_MESLEK_CINSIYETI,
)


def uzak_mi(kadraj):
    return bool(_UZAK_KADRAJ.search(kadraj or ""))


def yakin_mi(kadraj):
    return bool(_YAKIN_KADRAJ.search(kadraj or ""))


def sade_istek(metin):
    """('sadece resim' sözü var mı, o söz çıkarılmış istek)"""
    kalan, kac = _SADE_ISTEK.subn(" ", metin)
    return bool(kac), " ".join(kalan.split()).strip(" ,:")


def _olumlu(ingilizce):
    """Görsel modeli olumsuzu tersine çizebildiği için yalnız istenen kısım kalır."""
    ingilizce = re.sub(*SART_KAMERAYA_BAKMAYAN, ingilizce)
    ingilizce = re.sub(SART_SIRA_ONU, "", ingilizce)
    parcalar = re.split(SART_SOZ_AYIRICI, ingilizce)
    return ", ".join(p for p in parcalar if p and not _OLUMSUZ.match(p))


def son_hali(metin):
    """Vazgeçilen ve istenmeyen sözler modele hiç gitmez; güvenlik denetimi asıl metinde yapılır."""
    return " ".join(_ISTENMEYEN.sub(" ", _VAZGECILEN.sub(" ", metin)).split()) or metin


def mekan_listesi(metin):
    """'...: kafede, parkta, evde' biçimindeki mekân sayımı."""
    if ":" not in metin:
        return []
    kuyruk = re.sub(SART_ADET_KUYRUGU, "", metin.split(":", 1)[1])
    parcalar = [p.strip(" .!") for p in re.split(SART_YER_AYIRICI, kuyruk)]
    yerler = [p for p in parcalar if p and len(p.split()) <= SART_YER_EN_COK_SOZ]
    return yerler if all(re.search(SART_YER_EKI, sade(p)) for p in yerler) else []


def _kare_no(metin, soz, adet):
    """Sözün geçtiği parçada 'ilk fotoğrafta', 'ikincide' gibi bir sıra varsa o kare."""
    for parca in re.split(SART_PARCA, sade(metin)):
        if sade(soz) in parca and (uyan := _SIRA_IZI.search(parca)):
            no = _SIRA[uyan[1]]
            return adet if no == -1 else min(no, adet)
    return 0


def ayikla(metin, ham, adet):
    """Yalnız istekte gerçekten geçen sözler kalır."""
    duz = sade(metin)
    mekanlar = mekan_listesi(metin)
    sonuc = []
    for oge in ham if isinstance(ham, list) else []:
        if not isinstance(oge, dict):
            continue
        soz = str(oge.get("soz") or "").strip()
        ingilizce = arka_plan_temizle(str(oge.get("ingilizce") or "")).strip().rstrip(".")
        tur = oge.get("tur")
        ingilizce = " ".join(_SAYAC.sub("", ingilizce).split()).strip(" ,")
        ingilizce = re.sub(SART_BASTAKI_HEP, "", _olumlu(ingilizce))
        if tur == "kiyafet":
            ingilizce = re.sub(SART_BASTAKI_GIYIYOR, "", ingilizce)
        if not soz or not ingilizce or not ingilizce.isascii() or tur not in TURLER or sade(soz) not in duz:
            continue
        # "female architect" gibi bir söz giysi sayılırsa kişi giysisiz çiziliyor
        if tur == "kiyafet" and not (_GIYSI.search(ingilizce) or re.search(SART_GIYSI_SOZU, sade(soz))):
            continue
        if tur in ("mekan", "ozellik", "esya") and re.search(SART_YAS_SOZU, sade(soz)):
            continue
        if _ISTEGIN_KENDISI.search(ingilizce) or sum(sade(yer) in sade(soz) for yer in mekanlar) > 1:
            continue
        if tur == "isik" and not _ISIK_SOZU.search(sade(soz)):
            continue
        if _YALNIZ_ESLIK.match(ingilizce.strip(" .")) or _YASADIGI_YER.search(sade(soz)):
            continue
        sonuc.append({"soz": soz, "ingilizce": ingilizce, "tur": tur, "kare": _kare_no(metin, soz, adet)})
    for iz, ingilizce, tur in _KESIN:
        uyan = re.search(rf"(?:{iz}){_SOZ_OLUMSUZ}", duz)
        if uyan and not any(o["tur"] == tur and (uyan[0] in sade(o["soz"]) or uzak_mi(ingilizce) and uzak_mi(o["ingilizce"])) for o in sonuc):
            sonuc.append({"soz": uyan[0], "ingilizce": ingilizce, "tur": tur, "kare": _kare_no(metin, uyan[0], adet)})
    for iz, ingilizce in _TERS:
        if uyan := re.search(iz, duz):
            sonuc = [
                o for o in sonuc
                if not (o["tur"] == "ifade" and (sade(o["soz"]) in uyan[0] or uyan[0] in sade(o["soz"])))
            ]
            sonuc.append({"soz": uyan[0], "ingilizce": ingilizce, "tur": "ifade", "kare": _kare_no(metin, uyan[0], adet)})
    ilk = 2 if adet > len(mekanlar) else 1
    for oge in sonuc:
        gecen = [sira for sira, yer in enumerate(mekanlar) if sade(oge["soz"]) in sade(yer)]
        if len(gecen) == 1 and adet >= len(mekanlar):
            oge["kare"] = gecen[0] + ilk
    return sonuc


def meslek_disi(istenenler, meslek):
    """Yalnız mesleği söyleyen söz mekân değildir."""
    if not meslek:
        return istenenler
    yalniz = re.compile(rf"{re.escape(sade(meslek))}{SART_MESLEK_CINSIYETI}")
    return [o for o in istenenler if not yalniz.fullmatch(sade(o["soz"]).strip())]


def _birlestir(ogeler, *turler):
    return ", ".join(dict.fromkeys(o["ingilizce"] for o in ogeler if o["tur"] in turler))


def isle(metin, kareler, istenenler, kimlik=False):
    """Her kareye kendisine düşen şartları yazar; çelişen model metnini kullanıcınınkiyle değiştirir."""
    yeni = []
    for no, kare in enumerate(kareler, 1):
        benim = [o for o in istenenler if o["kare"] in (0, no)]
        if kimlik and no == 1:
            benim = [o for o in benim if o["kare"] == 1 or o["tur"] not in ("eylem", "kadraj")]
        kare = dict(kare)
        if giysi := _birlestir(benim, "kiyafet"):
            kare["kiyafet"] = giysi
        if yer := _birlestir(benim, "mekan"):
            kare["sahne"] = yer
            if kendi := [o["soz"] for o in benim if o["tur"] == "mekan" and o["kare"] == no]:
                kare["baslik"] = kendi[0]
        kare["eylem"] = _birlestir(benim, "eylem")
        if kare["eylem"]:
            kare["hareket"] = kare["eylem"]
        kare["sart"] = _birlestir(benim, "ozellik", "esya")
        kare["ifade"] = _birlestir(benim, "ifade")
        kare["kadraj"] = _birlestir(benim, "kadraj")
        hava = _birlestir(benim, "isik")
        kare["isik"] = hava or ("-" if _HAVA.search(sade(metin)) else "")
        yeni.append(kare)
    return yeni
