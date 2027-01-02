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

ALANLAR = ("yuz", "gozler", "kaslar", "burun", "ten", "sac", "sakal", "gozluk", "yapi", "belirgin")
KARE_ALANLARI = ("baslik", "sahne", "kiyafet", "hareket")
SART_ALANLARI = ("sart", "eylem", "ifade", "kadraj", "isik", "eslik", "cekim")


_ASCII = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")


_STIL = (
    "Unremarkable everyday phone snapshot from a friend's camera roll, casually framed and slightly off level, "
    "true-to-life colors, gentle natural detail"
)
_INGILIZCE_CINSIYET = {"kadin": "woman", "erkek": "man"}

_YUZLER = (
    "oval face",
    "round face with full cheeks",
    "slightly long face",
    "square face with a soft jaw",
    "heart-shaped face with a small chin",
    "broad face with soft cheeks",
    "rectangular face with a wide forehead",
    "small face with a short rounded chin",
    "face with a soft double chin line",
    "pear-shaped face with a soft full jaw",
)  # fmt: skip
_GOZ_BICIMLERI = ("almond-shaped", "round", "deep-set", "slightly hooded", "slightly downturned", "small", "narrow")
_GOZ_RENKLERI = (
    *("dark brown",) * 11, *("medium brown",) * 6, *("light brown",) * 2, "hazel", "green",
)  # fmt: skip
_KASLAR = (
    "straight dark brows",
    "softly arched brows",
    "light uneven brows",
    "full natural brows",
    "short flat brows",
    "gently rounded brows",
    "medium brows with stray hairs",
    "soft ungroomed brows",
)  # fmt: skip
_BURUNLAR = (
    "straight nose",
    "slightly upturned nose",
    "nose with a small bump on the bridge",
    "wide nose with a rounded tip",
    "small rounded nose",
    "long nose with a low tip",
    "slightly crooked nose",
    "broad soft nose",
)  # fmt: skip
_TENLER = (
    "fair skin",
    "light olive skin",
    "light olive skin",
    "medium olive skin",
    "medium olive skin",
    "warm wheat-toned skin",
    "warm wheat-toned skin",
    "sun-tanned skin",
)  # fmt: skip
_YAPILAR = (
    "slim build",
    "average build",
    "average build",
    "average build",
    "soft plump build",
    "slightly stocky build",
    "heavyset build",
    "short compact build",
    "tall build",
)  # fmt: skip
_SAC_RENKLERI = (
    *("dark brown",) * 5, *("black",) * 3, *("medium brown",) * 2, "chestnut brown", "light brown",
)  # fmt: skip
_KIR_RENKLER = ("grey", "salt-and-pepper", "white-streaked dark")
_KADIN_SACLARI = (
    "chin-length {} bob with uneven bangs", "long straight {} hair", "shoulder-length wavy {} hair",
    "long dense {} curls", "{} hair in a low messy bun", "{} hair in a high ponytail", "short {} pixie cut",
    "{} hair in a thick single braid", "mid-length layered {} hair with curtain bangs",
    "{} hair under a loosely tied plain headscarf with a few strands showing",
)  # fmt: skip
_ERKEK_SACLARI = (
    "short side-parted {} hair", "close-cropped {} hair", "{} buzz cut", "thick wavy {} hair",
    "tight curly {} hair", "medium-length swept-back {} hair", "short tousled {} hair",
)  # fmt: skip
_OLGUN_ERKEK_SACLARI = ("thinning {} hair with a receding hairline", "shaved head with {} stubble")
_SAKALLAR = (
    "three-day stubble", "short trimmed beard", "full beard", "thick moustache with a shaved chin",
    "patchy light stubble", "neat goatee",
)  # fmt: skip
_TIRASLI = "clean-shaven chin and jaw"
_GOZLUKLER = (
    "thin rectangular metal glasses", "round wire-rimmed glasses", "thick dark-framed glasses",
    "clear acetate glasses",
)  # fmt: skip


def _sac(yas, kadin, rastgele):
    renk = rastgele.choice(_KIR_RENKLER if yas >= 55 else _SAC_RENKLERI)
    olgun = () if kadin or yas < 32 else _OLGUN_ERKEK_SACLARI
    sac = rastgele.choice((_KADIN_SACLARI if kadin else _ERKEK_SACLARI) + olgun).format(renk)
    if 42 <= yas < 55 and "shaved" not in sac and rastgele.random() < 0.5:
        sac += " with a few grey strands"
    return sac


def _sakal(yas, rastgele):
    if rastgele.random() < 0.4:
        return _TIRASLI
    sakal = rastgele.choice(_SAKALLAR)
    return f"greying {sakal}" if yas >= 50 else sakal


def _cizgiler(yas):
    if yas >= 50:
        return " with forehead lines and creases around the mouth"
    if yas >= 38:
        return " with a few smile lines"
    return ""


def gorunum_tamamla(gorunum, yas, cinsiyet, rastgele):
    kadin = _CINSIYET.get(sade(cinsiyet)) == "kadin"
    havuz = {
        "yuz": rastgele.choice(_YUZLER),
        "gozler": f"{rastgele.choice(_GOZ_BICIMLERI)} {rastgele.choice(_GOZ_RENKLERI)} eyes",
        "kaslar": rastgele.choice(_KASLAR),
        "burun": rastgele.choice(_BURUNLAR),
        "ten": f"{rastgele.choice(_TENLER)}{_cizgiler(yas)}",
        "sac": _sac(yas, kadin, rastgele),
        "sakal": "" if kadin else _sakal(yas, rastgele),
        "gozluk": rastgele.choice(_GOZLUKLER) if rastgele.random() < (0.45 if yas >= 45 else 0.2) else "",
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
                metin = re.sub(rf"\b{re.escape(bicim)}\b", "the person", metin)
    return metin


def _cumle(bas, *degerler):
    govde = ", ".join(deger for deger in degerler if deger)
    if not govde:
        return ""
    cumle = bas + govde
    return cumle[0].upper() + cumle[1:] + "."


def _stil():
    return _STIL + ", natural skin texture with visible pores and slightly uneven tone, ordinary lived-in surroundings."


def _secim(havuz, *anahtar):
    return havuz[zlib.crc32("|".join(map(str, anahtar)).encode()) % len(havuz)]


def _yer(sehir, isim):
    sehir = _asciile(sehir).strip()
    if not sehir or sehir in _asciile(isim).split():
        return "Turkey"
    return f"{sehir}, Turkey"


def _ozne(kisi):
    yas = yas_denetle(kisi.get("yas"))
    cinsiyet = _CINSIYET.get(sade(str(kisi.get("cinsiyet") or "")))
    if not cinsiyet:
        raise Ret("Kişi kaydında cinsiyet 'kadin' ya da 'erkek' olmalı.")
    return f"{yas}-year-old Turkish {_INGILIZCE_CINSIYET[cinsiyet]}"


_KISILI_GIYSI = re.compile(r"^(?:an? |the )?(\d{2})[- ]year[- ]old\b.*?\b(?:wearing|dressed in)\s+", re.IGNORECASE)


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
    return _cumle("The photo must clearly show: ", cekim["sart"])


def _isiksiz(sahne):
    """Işık ayrıca söylendiğinde modelin sahneye yazdığı ışık cümlesi çelişmesin."""
    ilk, *kalan = re.split(r"(?<=\.)\s+", sahne)
    return " ".join([ilk, *(c for c in kalan if not re.search(r"(?i)\b(?:day)?light(?:ing)?\b|\bovercast\b", c))])


_GOZLUK_HAREKETI = re.compile(
    r"(?i)sunglasses|eyeglasses|spectacles|(?:wearing|takes? off|taking off|removing|adjusting) (?:\w+ ){0,2}glasses"
)


def _gozluk_yazili(cekim):
    return "glasses" in cekim["kiyafet"].lower() or bool(_GOZLUK_HAREKETI.search(cekim["hareket"]))


_ARKASI_DONUK = re.compile(
    r"(?i)\b(?:back (?:turned )?to (?:the )?(?:camera|viewer)|back to us|back view|back turned|turned away from (?:the )?(?:camera|viewer)"
    r"|facing away|walking away|(?:seen|viewed|photographed|pictured|shot) from (?:directly )?(?:behind|the back))\b"
)
_OMUZ_BAKISI = re.compile(r"(?i)\b(?:look\w*|glanc\w*)\b[\w\s,'-]{0,30}\bover (?:\w+ )?shoulder")
_AYNA = ("A waist-up mirror selfie: the person stands facing a wall mirror holding a dark phone at chest height with its "
         "back toward the mirror, looking down at its screen, the mirror frame around the picture.")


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
        gorunum.update(dict.fromkeys(("yuz", "gozler", "kaslar", "burun", "ten", "sakal", "gozluk", "belirgin"), ""))
    sira = (kisi.get("kod") or isim, kare.get("no") or 0)
    tur, kac = eslik.coz(cekim["eslik"])
    if sahnede and kac:
        return _grup(kisi, cekim, gorunum, tur, kac, sira)
    hareket, bakis, kadraj = cekim["hareket"], cekim["ifade"], cekim["kadraj"]
    hareket = re.sub(r"(?i)^the person(?: is)? ", "", hareket)
    yakin = not sahnede and not cekim["eylem"] and not kadraj
    yonetim = _yonetim(cekim, sira, sahnede)
    if yakin:
        hareket = hareket if yonetmen.ifade_var(hareket) else ""
        yan = "" if not yonetim or yonetim[2] else ", the face in three-quarter view"
        kadraj = f"a close shot of the head and shoulders, taken by a friend about a metre away at eye level{yan}"
    durus_bizden = not yakin and not cekim["eylem"] and not yonetmen.mesafe_var(f"{hareket} {kadraj}")
    if durus_bizden:
        hareket = yonetmen.durus(hareket, cekim["sahne"], *sira, not sahnede)
    if yonetim:
        bakis = yonetim[0] if sahnede else f"{yonetim[0]}, {yonetim[1]}"
    if sahnede:
        kadraj = kadraj or ("" if yonetmen.mesafe_var(hareket) else yonetmen.mesafe_sec(*sira, hareket))
    ayna = sahnede and "mirror selfie" in kadraj
    if ayna:
        bakis = ""
    elif sahnede and "selfie" in kadraj:
        kadraj = f"{kadraj}, one arm reaching toward the camera and holding the phone just outside the picture"
    isik = "" if cekim["isik"] == "-" else cekim["isik"]
    sahne = _isiksiz(cekim["sahne"]) if isik else cekim["sahne"]
    ozne = ", ".join(p for p in (f"A photo of a {_ozne(kisi)} in {_yer(kisi.get('sehir') or '', isim)}", hareket, bakis) if p)
    return _denetlenmis(
        _AYNA if ayna else "",
        f"{ozne}.",
        _cumle("", *gorunum.values()),
        _cumle("Wearing ", cekim["kiyafet"] or yonetmen.kiyafet_sec(*sira)),
        _cumle("Expression: ", yuz_ifadesi(kisi, kare)) if sahnede and not ayna and not cekim["ifade"] and not arkasi_donuk(cekim) else "",
        _cumle("In the background: ", sahne, eslik.yasam(sahne, *sira) if sahnede else ""),
        _cumle("", eslik.onde(*sira, sahne=cekim["sahne"], insanli=not cekim["eylem"]) if sahnede and not cekim["kadraj"] else ""),
        _sart(cekim),
        _cumle("The photo is ", "" if ayna else kadraj),
        ("" if ayna or arkasi_donuk(cekim) else "The face is clearly visible. ") + "Everyone around is over thirty." if sahnede else "",
        ARKADAKILER,
        _cumle("Light: ", isik),
        "An ordinary unedited snapshot." if cekim["isik"] or GECE.search(cekim["sahne"]) else "An ordinary unedited snapshot in daylight.",
    )


_ASIL_YERI = {"sol": "on the left side of the picture", "orta": "in the middle of the group"}


def _konum(cekim, kac):
    """Selfie'de öndeki kişi büyüklüğüyle ayrılır; dört kişide tek bir orta yoktur."""
    return "" if "selfie" in cekim["kadraj"] else {1: "sol", 2: "orta"}.get(kac, "")


def asil_konumu(kisi, kare):
    """(asıl kişinin grup karesindeki yeri, karedeki kişi sayısı); yüz aktarımı ve denetimi için."""
    cekim = _temizle(kare, KARE_ALANLARI + SART_ALANLARI, kisi.get("isim") or "")
    kac = eslik.coz(cekim["eslik"])[1]
    return (_konum(cekim, kac), kac + 1) if kac else ("", 0)


def _grup(kisi, cekim, gorunum, tur, kac, sira):
    """Asıl kişinin özellikleri tek cümlede kalır, yanındakilere bulaşmasın."""
    kiyafet = cekim["kiyafet"] or yonetmen.kiyafet_sec(*sira)
    asil = ", ".join(p for p in (f"a {_ozne(kisi)}", *gorunum.values(), f"wearing {kiyafet}") if p)
    cinsiyet = _CINSIYET[sade(str(kisi.get("cinsiyet")))]
    diger = eslik.yanindakiler(tur, kac, *sira, cinsiyet, " ".join(gorunum.values()), kiyafet)
    selfie = "selfie" in cekim["kadraj"]
    yer = _ASIL_YERI.get(_konum(cekim, kac), "")
    asil = f"{asil}, {yer}" if yer else asil
    hareket = re.sub(r"(?i)^the person(?: is)? ", "", cekim["hareket"]) if cekim["eylem"] else ""
    # eylem ayrı cümlede kalınca model eşyayı yanındakine veriyor
    asil = f"{asil}, who is the one {hareket}," if hareket else asil
    dizilis, ifade, poz = eslik.etkilesim(kac, cekim["sahne"], *sira, selfie)
    if cekim["eylem"] and not selfie:
        dizilis, poz = eslik.KATILIM[kac], False
    dizilis = dizilis.format(asil=asil, **dict(zip("abc", diger))).replace(",.", ".").replace(",,", ",")
    isik = "" if cekim["isik"] == "-" else cekim["isik"]
    sahne = _isiksiz(cekim["sahne"]) if isik else cekim["sahne"]
    cekildi = "An ordinary unedited selfie" if selfie else "An ordinary unedited snapshot taken by a friend"
    return _denetlenmis(
        f"A photo of {kac + 1} adults together in {_yer(kisi.get('sehir') or '', kisi.get('isim') or '')}. The other people are all over thirty.",
        f"{dizilis}.",
        _cumle("The main person's expression: ", cekim["ifade"] or ifade),
        _cumle("In the background: ", sahne, eslik.yasam(sahne, *sira)),
        "" if poz else _cumle("", eslik.onde(*sira, sahne=cekim["sahne"], insanli=not cekim["eylem"])),
        "" if poz or cekim["kadraj"] else eslik.BAKIS_NOKTASI,
        _sart(cekim),
        _cumle("The photo is ", "" if selfie else cekim["kadraj"]),
        "The main person's face is fully visible.",
        _cumle("Light: ", isik),
        f"{cekildi}." if cekim["isik"] or GECE.search(cekim["sahne"]) else f"{cekildi} in daylight.",
    )


def yuz_ifadesi(kisi, kare):
    """Sahne karesinde asıl kişinin yüzünde olması istenen ifade."""
    cekim = _temizle(kare, KARE_ALANLARI + SART_ALANLARI, kisi.get("isim") or "")
    if cekim["ifade"]:
        return cekim["ifade"]
    sira = (kisi.get("kod") or kisi.get("isim") or "", kare.get("no") or 0)
    kac = eslik.coz(cekim["eslik"])[1]
    if kac:
        return eslik.etkilesim(kac, eslik.yetiskin_mekani(cekim["sahne"]), *sira, "selfie" in cekim["kadraj"])[1]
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


_KADRAJ_CUMLESI = re.compile(r"(?:The photo is [^.]*\.|The (?:main person's )?face is (?:clearly|fully) visible\.)\s*")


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
    ozellikler = [gorunum[alan] for alan in ("ten", "gozler", "sac", "sakal", "gozluk", "yapi", "belirgin")]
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
        "Keep the exact same person from the reference image: the same face and facial features, the same eyes, "
        "nose and mouth, the same skin tone, the same hair colour and the same body build.",
        _cumle(f"The person is a {_ozne(kisi)}, ", *ozellikler),
        "Make a candid amateur phone photo of a new moment, with a different scene, clothes, pose and light.",
        _cumle(f"New scene in {_yer(kisi.get('sehir') or '', isim)}: ", sahne),
        _cumle("Now wearing ", cekim["kiyafet"] or yonetmen.kiyafet_sec(kisi.get("kod") or isim, kare.get("no") or 0)),
        _sart(cekim),
        _cumle("Action and expression: ", hareket, "" if yonetmen.ifade_var(hareket) else yon["bakis"]),
        _cumle("The photo is ", cekim["kadraj"] or ("" if yonetmen.mesafe_var(hareket) else yon["kadraj"])),
        _cumle("Light: ", isik),
        _cumle("", yon["cevre"]),
        f"{yonetmen.KAPANIS}." if amator else f"Photo style: {_stil()}",
    )


def tek_prompt(sahne, sart=""):
    sahne = sahne.strip()
    if not sahne:
        raise Ret("Görsel için sahne tarifi boş.")
    return _denetlenmis(sahne[0].upper() + sahne[1:].rstrip(".") + ".", _sart({"sart": sart}), "An ordinary unedited snapshot.")
