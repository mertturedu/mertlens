import os
import re
import zlib

import cekim as cekim_yonetmeni
import eslik
import yonetmen
from isik import ARKADAKILER, GECE

from kurallar import (
    ASGARI_YAS,
    RESIT_YAS,
    NIYETLER,
    KUCUK_NEDENI,
    _CINSIYET,
    Ret,
    sade,
    rakamla,
    yaslar,
    istek_denetle,
    yas_denetle,
    prompt_denetle,
    plan_denetle,
)
from kurallar import (
    KISI_ASCII as _ASCII,
    KISI_STIL as _STIL,
    KISI_INGILIZCE_CINSIYET as _INGILIZCE_CINSIYET,
    KISI_YUZLER as _YUZLER,
    KISI_GOZ_BICIMLERI as _GOZ_BICIMLERI,
    KISI_GOZ_RENKLERI as _GOZ_RENKLERI,
    KISI_KASLAR as _KASLAR,
    KISI_BURUNLAR as _BURUNLAR,
    KISI_TENLER as _TENLER,
    KISI_YAPILAR as _YAPILAR,
    KISI_SAC_RENKLERI as _SAC_RENKLERI,
    KISI_KIR_RENKLER as _KIR_RENKLER,
    KISI_KADIN_SACLARI as _KADIN_SACLARI,
    KISI_ERKEK_SACLARI as _ERKEK_SACLARI,
    KISI_OLGUN_ERKEK_SACLARI as _OLGUN_ERKEK_SACLARI,
    KISI_SAKALLAR as _SAKALLAR,
    KISI_TIRASLI as _TIRASLI,
    KISI_GOZLUKLER as _GOZLUKLER,
    KISI_KISILI_GIYSI as _KISILI_GIYSI,
    KISI_GOZLUK_HAREKETI as _GOZLUK_HAREKETI,
    KISI_ARKASI_DONUK as _ARKASI_DONUK,
    KISI_OMUZ_BAKISI as _OMUZ_BAKISI,
    KISI_AYNA as _AYNA,
    KISI_ASIL_YERI as _ASIL_YERI,
    KISI_KADRAJ_CUMLESI as _KADRAJ_CUMLESI,
    KISI_ACILIS,
    KISI_OZNE,
    KISI_ULKE,
    KISI_YER,
    KISI_ADIN_YERINE,
    KISI_BASTAKI_OZNE,
    KISI_GIYSI_BASI,
    KISI_IFADE_BASI,
    KISI_ARKA_PLAN_BASI,
    KISI_SART_BASI,
    KISI_KADRAJ_BASI,
    KISI_ISIK_BASI,
    KISI_YUZ_GORUNUR,
    KISI_CEVREDEKILER,
    KISI_KARE,
    KISI_GUNDUZ_EKI,
    KISI_PORTRE_KADRAJI,
    KISI_YAN_YUZ,
    KISI_SELFIE_KOLU,
    KISI_ISIK_CUMLESI,
    KISI_ARKADAN_GORUNMEYEN,
    KISI_KADRAJ_CUMLESI,
    KISI_GRUP_ACILIS,
    KISI_GRUP_ASIL,
    KISI_GRUP_GIYSI,
    KISI_GRUP_EYLEMI,
    KISI_GRUP_IFADE_BASI,
    KISI_GRUP_YUZ,
    KISI_GRUP_SELFIE,
    KISI_GRUP_ARKADAS_KARESI,
    KISI_KLASIK_AYNI,
    KISI_KLASIK_KISI,
    KISI_KLASIK_OZELLIKLER,
    KISI_KLASIK_YENI_AN,
    KISI_KLASIK_SAHNE_BASI,
    KISI_KLASIK_GIYSI_BASI,
    KISI_KLASIK_EYLEM_BASI,
    KISI_KLASIK_STIL,
    KISI_CILT,
    KISI_KIR_YASI,
    KISI_OLGUN_SAC_YASI,
    KISI_AK_TEL_YASLARI,
    KISI_AK_TEL_OLASILIGI,
    KISI_AK_TEL,
    KISI_TIRAS_OLASILIGI,
    KISI_KIR_SAKAL_YASI,
    KISI_KIR_SAKAL,
    KISI_CIZGILER,
    KISI_GOZ,
    KISI_GOZLUK_YASI,
    KISI_GOZLUK_OLASILIGI,
    KISI_AYNA_IZI,
    KISI_SELFIE_IZI,
)

ALANLAR = ("yuz", "gozler", "kaslar", "burun", "ten", "sac", "sakal", "gozluk", "yapi", "belirgin")
KARE_ALANLARI = ("baslik", "sahne", "kiyafet", "hareket")
SART_ALANLARI = ("sart", "eylem", "ifade", "kadraj", "isik", "eslik", "cekim")


def _sac(yas, kadin, rastgele):
    renk = rastgele.choice(_KIR_RENKLER if yas >= KISI_KIR_YASI else _SAC_RENKLERI)
    olgun = () if kadin or yas < KISI_OLGUN_SAC_YASI else _OLGUN_ERKEK_SACLARI
    sac = rastgele.choice((_KADIN_SACLARI if kadin else _ERKEK_SACLARI) + olgun).format(renk)
    ilk, son = KISI_AK_TEL_YASLARI
    if ilk <= yas < son and "shaved" not in sac and rastgele.random() < KISI_AK_TEL_OLASILIGI:
        sac += KISI_AK_TEL
    return sac


def _sakal(yas, rastgele):
    if rastgele.random() < KISI_TIRAS_OLASILIGI:
        return _TIRASLI
    sakal = rastgele.choice(_SAKALLAR)
    return KISI_KIR_SAKAL.format(sakal=sakal) if yas >= KISI_KIR_SAKAL_YASI else sakal


def _cizgiler(yas):
    return next((cizgi for sinir, cizgi in KISI_CIZGILER if yas >= sinir), "")


def gorunum_tamamla(gorunum, yas, cinsiyet, rastgele):
    kadin = _CINSIYET.get(sade(cinsiyet)) == "kadin"
    havuz = {
        "yuz": rastgele.choice(_YUZLER),
        "gozler": KISI_GOZ.format(bicim=rastgele.choice(_GOZ_BICIMLERI), renk=rastgele.choice(_GOZ_RENKLERI)),
        "kaslar": rastgele.choice(_KASLAR),
        "burun": rastgele.choice(_BURUNLAR),
        "ten": f"{rastgele.choice(_TENLER)}{_cizgiler(yas)}",
        "sac": _sac(yas, kadin, rastgele),
        "sakal": "" if kadin else _sakal(yas, rastgele),
        "gozluk": rastgele.choice(_GOZLUKLER) if rastgele.random() < KISI_GOZLUK_OLASILIGI[yas >= KISI_GOZLUK_YASI] else "",
        "yapi": rastgele.choice(_YAPILAR),
        "belirgin": "",
    }
    secili = {alan: str(deger).strip() for alan, deger in (gorunum or {}).items() if str(deger or "").strip()}
    return {alan: secili.get(alan, havuz[alan]) for alan in ALANLAR}


def _asciile(metin):
    return metin.translate(_ASCII)


def _adsiz(metin, isim):
    for parca in (isim.strip(), *isim.split()):
        if len(parca) > 1:
            for bicim in (parca, parca.title(), _asciile(parca)):
                metin = re.sub(rf"\b{re.escape(bicim)}\b", KISI_ADIN_YERINE, metin)
    return metin


def _cumle(bas, *degerler):
    govde = ", ".join(deger for deger in degerler if deger)
    if not govde:
        return ""
    cumle = bas + govde
    return cumle[0].upper() + cumle[1:] + "."


def _stil():
    return _STIL + KISI_CILT


def _secim(havuz, *anahtar):
    return havuz[zlib.crc32("|".join(map(str, anahtar)).encode()) % len(havuz)]


def _yer(sehir, isim):
    sehir = _asciile(sehir).strip()
    if not sehir or sehir in _asciile(isim).split():
        return KISI_ULKE
    return KISI_YER.format(sehir=sehir)


def _ozne(kisi):
    yas = yas_denetle(kisi.get("yas"))
    cinsiyet = _CINSIYET.get(sade(str(kisi.get("cinsiyet") or "")))
    if not cinsiyet:
        raise Ret("Kişi kaydında cinsiyet 'kadin' ya da 'erkek' olmalı.")
    return KISI_OZNE.format(yas=yas, cinsiyet=_INGILIZCE_CINSIYET[cinsiyet])


def _giysi(metin):
    """Planlayıcı kıyafet alanına kişiyi de yazarsa yalnız giysi kalır; yaş denetimine takılacak yazı silinmez."""
    bulunan = _KISILI_GIYSI.match(metin)
    return metin[bulunan.end() :] if bulunan and int(bulunan[1]) >= ASGARI_YAS else metin


def _temizle(kaynak, alanlar, isim):
    temiz = {alan: _adsiz(str(kaynak.get(alan) or "").strip().rstrip("."), isim) for alan in alanlar}
    if "kiyafet" in temiz:
        temiz["kiyafet"] = _giysi(temiz["kiyafet"])
    return temiz


def _denetlenmis(*cumleler):
    prompt = " ".join(cumle for cumle in cumleler if cumle)
    prompt_denetle(prompt)
    return prompt


def _sart(cekim):
    return _cumle(KISI_SART_BASI, cekim["sart"])


def _isiksiz(sahne):
    """Işık ayrıca söylendiğinde modelin sahneye yazdığı ışık cümlesi çelişmesin."""
    ilk, *kalan = re.split(r"(?<=\.)\s+", sahne)
    return " ".join([ilk, *(c for c in kalan if not re.search(KISI_ISIK_CUMLESI, c))])


def _gozluk_yazili(cekim):
    return "glasses" in cekim["kiyafet"].lower() or bool(_GOZLUK_HAREKETI.search(cekim["hareket"]))


def arkasi_donuk(kare):
    metin = f"{kare.get('hareket') or ''} {kare.get('eylem') or ''}"
    return bool(_ARKASI_DONUK.search(metin)) and not _OMUZ_BAKISI.search(metin)


def _altyazi(kisi, kare, sahnede):
    """Gerçek bir fotoğrafın altyazısı gibi yazılır: kalite ve cilt sözleri kareyi parlak ve tekdüze yapıyor."""
    isim = kisi.get("isim") or ""
    gorunum = _temizle(kisi.get("gorunum") or {}, ALANLAR, isim)
    cekim = _temizle(kare, KARE_ALANLARI + SART_ALANLARI, isim)
    cekim["sahne"] = eslik.yetiskin_mekani(cekim["sahne"])
    cekim["hareket"] = eslik.yetiskin_hareketi(cekim["hareket"])
    if _gozluk_yazili(cekim):
        gorunum["gozluk"] = ""
    if arkasi_donuk(cekim):
        gorunum.update(dict.fromkeys(KISI_ARKADAN_GORUNMEYEN, ""))
    sira = (kisi.get("kod") or isim, kare.get("no") or 0)
    tur, kac = eslik.coz(cekim["eslik"])
    if sahnede and kac:
        return _grup(kisi, cekim, gorunum, tur, kac, sira)
    hareket, bakis, kadraj = cekim["hareket"], cekim["ifade"], cekim["kadraj"]
    hareket = re.sub(KISI_BASTAKI_OZNE, "", hareket)
    yakin = not sahnede and not cekim["eylem"] and not kadraj
    yonetim = _yonetim(cekim, sira, sahnede)
    if yakin:
        hareket = hareket if yonetmen.ifade_var(hareket) else ""
        yan = "" if not yonetim or yonetim[2] else KISI_YAN_YUZ
        kadraj = KISI_PORTRE_KADRAJI.format(yan=yan)
    durus_bizden = not yakin and not cekim["eylem"] and not yonetmen.mesafe_var(f"{hareket} {kadraj}")
    if durus_bizden:
        hareket = yonetmen.durus(hareket, cekim["sahne"], *sira, not sahnede)
    if yonetim:
        bakis = yonetim[0] if sahnede else f"{yonetim[0]}, {yonetim[1]}"
    if sahnede:
        kadraj = kadraj or ("" if yonetmen.mesafe_var(hareket) else yonetmen.mesafe_sec(*sira, hareket))
    ayna = sahnede and KISI_AYNA_IZI in kadraj
    if ayna:
        bakis = ""
    elif sahnede and KISI_SELFIE_IZI in kadraj:
        kadraj = KISI_SELFIE_KOLU.format(kadraj=kadraj)
    isik = "" if cekim["isik"] == "-" else cekim["isik"]
    sahne = _isiksiz(cekim["sahne"]) if isik else cekim["sahne"]
    ozne = ", ".join(p for p in (KISI_ACILIS.format(ozne=_ozne(kisi), yer=_yer(kisi.get("sehir") or "", isim)), hareket, bakis) if p)
    return _denetlenmis(
        _AYNA if ayna else "",
        f"{ozne}.",
        _cumle("", *gorunum.values()),
        _cumle(KISI_GIYSI_BASI, cekim["kiyafet"] or yonetmen.kiyafet_sec(*sira)),
        _cumle(KISI_IFADE_BASI, yuz_ifadesi(kisi, kare)) if sahnede and not ayna and not cekim["ifade"] and not arkasi_donuk(cekim) else "",
        _cumle(KISI_ARKA_PLAN_BASI, sahne, eslik.yasam(sahne, *sira) if sahnede else ""),
        _cumle("", eslik.onde(*sira, sahne=cekim["sahne"], insanli=not cekim["eylem"]) if sahnede and not cekim["kadraj"] else ""),
        _sart(cekim),
        _cumle(KISI_KADRAJ_BASI, "" if ayna else kadraj),
        ("" if ayna or arkasi_donuk(cekim) else KISI_YUZ_GORUNUR) + KISI_CEVREDEKILER if sahnede else "",
        ARKADAKILER,
        _cumle(KISI_ISIK_BASI, isik),
        _son_soz(KISI_KARE, cekim),
    )


def _son_soz(cekildi, cekim):
    gunduz = "" if cekim["isik"] or GECE.search(cekim["sahne"]) else KISI_GUNDUZ_EKI
    return f"{cekildi}{gunduz}."


def _konum(cekim, kac):
    """Selfie'de öndeki kişi büyüklüğüyle ayrılır; dört kişide tek bir orta yoktur."""
    return "" if KISI_SELFIE_IZI in cekim["kadraj"] else {1: "sol", 2: "orta"}.get(kac, "")


def asil_konumu(kisi, kare):
    """(asıl kişinin grup karesindeki yeri, karedeki kişi sayısı); yüz aktarımı ve denetimi için."""
    cekim = _temizle(kare, KARE_ALANLARI + SART_ALANLARI, kisi.get("isim") or "")
    kac = eslik.coz(cekim["eslik"])[1]
    return (_konum(cekim, kac), kac + 1) if kac else ("", 0)


def _grup(kisi, cekim, gorunum, tur, kac, sira):
    """Asıl kişinin özellikleri tek cümlede kalır, yanındakilere bulaşmasın."""
    kiyafet = cekim["kiyafet"] or yonetmen.kiyafet_sec(*sira)
    asil = ", ".join(p for p in (KISI_GRUP_ASIL.format(ozne=_ozne(kisi)), *gorunum.values(), KISI_GRUP_GIYSI.format(kiyafet=kiyafet)) if p)
    cinsiyet = _CINSIYET[sade(str(kisi.get("cinsiyet")))]
    diger = eslik.yanindakiler(tur, kac, *sira, cinsiyet, " ".join(gorunum.values()), kiyafet)
    selfie = KISI_SELFIE_IZI in cekim["kadraj"]
    yer = _ASIL_YERI.get(_konum(cekim, kac), "")
    asil = f"{asil}, {yer}" if yer else asil
    hareket = re.sub(KISI_BASTAKI_OZNE, "", cekim["hareket"]) if cekim["eylem"] else ""
    # eylem ayrı cümlede kalınca model eşyayı yanındakine veriyor
    asil = KISI_GRUP_EYLEMI.format(asil=asil, hareket=hareket) if hareket else asil
    dizilis, ifade, poz = eslik.etkilesim(kac, cekim["sahne"], *sira, selfie)
    if cekim["eylem"] and not selfie:
        dizilis, poz = eslik.KATILIM[kac], False
    dizilis = dizilis.format(asil=asil, **dict(zip("abc", diger))).replace(",.", ".").replace(",,", ",")
    isik = "" if cekim["isik"] == "-" else cekim["isik"]
    sahne = _isiksiz(cekim["sahne"]) if isik else cekim["sahne"]
    cekildi = KISI_GRUP_SELFIE if selfie else KISI_GRUP_ARKADAS_KARESI
    return _denetlenmis(
        KISI_GRUP_ACILIS.format(adet=kac + 1, yer=_yer(kisi.get("sehir") or "", kisi.get("isim") or "")),
        f"{dizilis}.",
        _cumle(KISI_GRUP_IFADE_BASI, cekim["ifade"] or ifade),
        _cumle(KISI_ARKA_PLAN_BASI, sahne, eslik.yasam(sahne, *sira)),
        "" if poz else _cumle("", eslik.onde(*sira, sahne=cekim["sahne"], insanli=not cekim["eylem"])),
        "" if poz or cekim["kadraj"] else eslik.BAKIS_NOKTASI,
        _sart(cekim),
        _cumle(KISI_KADRAJ_BASI, "" if selfie else cekim["kadraj"]),
        KISI_GRUP_YUZ,
        _cumle(KISI_ISIK_BASI, isik),
        _son_soz(cekildi, cekim),
    )


def yuz_ifadesi(kisi, kare):
    """Sahne karesinde asıl kişinin yüzünde olması istenen ifade."""
    cekim = _temizle(kare, KARE_ALANLARI + SART_ALANLARI, kisi.get("isim") or "")
    if cekim["ifade"]:
        return cekim["ifade"]
    sira = (kisi.get("kod") or kisi.get("isim") or "", kare.get("no") or 0)
    kac = eslik.coz(cekim["eslik"])[1]
    if kac:
        return eslik.etkilesim(kac, eslik.yetiskin_mekani(cekim["sahne"]), *sira, KISI_SELFIE_IZI in cekim["kadraj"])[1]
    yonetim = _yonetim(cekim, sira, True)
    return yonetim[1] if yonetim else ""


def _yonetim(cekim, sira, sahnede):
    """Kullanıcı bakış ya da ifade söylediyse yönetmen karışmaz."""
    if cekim["ifade"] or yonetmen.ifade_var(cekim["hareket"]) or arkasi_donuk(cekim):
        return None
    hareket = cekim["hareket"]
    yakin = not sahnede and not cekim["eylem"] and not cekim["kadraj"]
    kare_turu = cekim_yonetmeni.tur("" if yakin else f"{cekim['eylem']} {hareket}", cekim["kadraj"], yakin)
    return cekim_yonetmeni.sec(kare_turu, *sira)


def portre_prompt(kisi, kare):
    return _altyazi(kisi, kare, False)


def zemin_prompt(kisi, kare):
    """Sahnenin tamamını metinden çizen model için: kişi, an ve yer."""
    prompt = _altyazi(kisi, kare, True)
    cekim = str(kare.get("cekim") or "").rstrip(".")
    return _denetlenmis(f"{cekim}.", _KADRAJ_CUMLESI.sub("", prompt).strip()) if cekim else prompt


def sahne_prompt(kisi, kare):
    isim = kisi.get("isim") or ""
    gorunum = _temizle(kisi.get("gorunum") or {}, ALANLAR, isim)
    cekim = _temizle(kare, KARE_ALANLARI + SART_ALANLARI, isim)
    if "glasses" in f"{cekim['kiyafet']} {cekim['hareket']}".lower():
        gorunum["gozluk"] = ""
    ozellikler = [gorunum[alan] for alan in KISI_KLASIK_OZELLIKLER]
    amator = os.environ.get("STUDYO_STIL") != "sade"
    yon = yonetmen.yonlendir(kisi.get("kod") or isim, kare.get("no") or 0) if amator else dict.fromkeys(
        ("bakis", "kadraj", "isik", "cevre"), ""
    )
    hareket = ", ".join(p for p in (cekim["hareket"], cekim["ifade"]) if p)
    if cekim["ifade"]:
        yon = dict(yon, bakis="")
    isik = "" if cekim["isik"] == "-" else cekim["isik"] or yon["isik"]
    sahne = _isiksiz(cekim["sahne"]) if isik else cekim["sahne"]
    return _denetlenmis(
        KISI_KLASIK_AYNI,
        _cumle(KISI_KLASIK_KISI.format(ozne=_ozne(kisi)), *ozellikler),
        KISI_KLASIK_YENI_AN,
        _cumle(KISI_KLASIK_SAHNE_BASI.format(yer=_yer(kisi.get("sehir") or "", isim)), sahne),
        _cumle(KISI_KLASIK_GIYSI_BASI, cekim["kiyafet"] or yonetmen.kiyafet_sec(kisi.get("kod") or isim, kare.get("no") or 0)),
        _sart(cekim),
        _cumle(KISI_KLASIK_EYLEM_BASI, hareket, "" if yonetmen.ifade_var(hareket) else yon["bakis"]),
        _cumle(KISI_KADRAJ_BASI, cekim["kadraj"] or ("" if yonetmen.mesafe_var(hareket) else yon["kadraj"])),
        _cumle(KISI_ISIK_BASI, isik),
        _cumle("", yon["cevre"]),
        f"{yonetmen.KAPANIS}." if amator else KISI_KLASIK_STIL.format(stil=_stil()),
    )


def tek_prompt(sahne, sart=""):
    sahne = sahne.strip()
    if not sahne:
        raise Ret("Görsel için sahne tarifi boş.")
    return _denetlenmis(sahne[0].upper() + sahne[1:].rstrip(".") + ".", _sart({"sart": sart}), f"{KISI_KARE}.")
