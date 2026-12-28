import os
import re
import zlib

import yonetmen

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
SART_ALANLARI = ("sart", "eylem", "ifade", "kadraj", "isik")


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
_BELIRGINLER = (
    "a small mole above the upper lip",
    "faint freckles across the nose",
    "a dimple in one cheek",
    "a small gap between the front teeth",
    "a little scar through one eyebrow",
    "slightly protruding ears",
    "a mole on the right cheek",
    "slightly tired under-eyes",
    "a small cleft in the chin",
    "slightly uneven front teeth",
    "a mole on the side of the neck",
    "a slightly lopsided smile",
)  # fmt: skip
_SAC_RENKLERI = (
    *("dark brown",) * 5, *("black",) * 3, *("medium brown",) * 2, "chestnut brown", "light brown",
)  # fmt: skip
_IFADELER = (
    "a small closed-mouth smile", "a light laugh with the eyes still open", "a relaxed neutral face, about to speak",
    "a lopsided half smile", "a slightly shy smile with the head tilted", "a calm, slightly distracted look",
)  # fmt: skip
_KADRAJLAR = (
    "chest-up, sitting a little left of centre", "chest-up, standing a little right of centre",
    "waist-up from a few steps away", "an arm's-length selfie with the head slightly tilted",
    "chest-up at a slight three-quarter angle", "from across a small table, leaning on one elbow",
)  # fmt: skip
_ISIKLAR = (
    "slightly uneven light with one side of the face a little shaded", "plain flat available light",
    "light partly from behind, the face a bit dim yet readable", "a mild warm colour cast from the surroundings",
    "a slightly underexposed frame", "soft patchy light falling unevenly",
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
        "belirgin": rastgele.choice(_BELIRGINLER),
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


def _stil(insanli=True):
    return _STIL + (", natural skin texture with visible pores and slightly uneven tone" if insanli else "") + ", ordinary lived-in surroundings."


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


def _temizle(kaynak, alanlar, isim):
    return {alan: _adsiz(str(kaynak.get(alan) or "").strip().rstrip("."), isim) for alan in alanlar}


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


def portre_prompt(kisi, kare):
    isim = kisi.get("isim") or ""
    gorunum = _temizle(kisi.get("gorunum") or {}, ALANLAR, isim)
    cekim = _temizle(kare, KARE_ALANLARI + SART_ALANLARI, isim)
    anahtar = (*gorunum.values(), *(cekim[a] for a in KARE_ALANLARI))
    kadrajlar = [k for k in _KADRAJLAR if not cekim["eylem"] or ("selfie" not in k and "elbow" not in k)]
    return _denetlenmis(
        f"An ordinary-looking {_ozne(kisi)} in {_yer(kisi.get('sehir') or '', isim)}, "
        f"{cekim['kadraj'] or _secim(kadrajlar, 'kadraj', *anahtar)}, the whole face and both eyes clearly visible and in focus, "
        "large enough to recognise, turned mostly toward the camera.",
        _sart(cekim),
        _cumle("Expression: ", cekim["ifade"] or _secim(_IFADELER, "ifade", *anahtar)),
        _cumle("Light: ", "" if cekim["isik"] == "-" else cekim["isik"] or _secim(_ISIKLAR, "isik", *anahtar)),
        _cumle("", *gorunum.values()),
        _cumle("Wearing ", cekim["kiyafet"]),
        _cumle("Background: ", cekim["sahne"]),
        _cumle("Action: ", cekim["eylem"]),
        _stil(),
    )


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


def zemin_prompt(kisi, kare):
    """Sahnenin tamamını metinden çizen model için: kişi tarifi, an, yer ve çekim."""
    isim = kisi.get("isim") or ""
    gorunum = _temizle(kisi.get("gorunum") or {}, ALANLAR, isim)
    cekim = _temizle(kare, KARE_ALANLARI + SART_ALANLARI, isim)
    yon = yonetmen.yonlendir(kisi.get("kod") or isim, kare.get("no") or 0)
    hareket = cekim["hareket"]
    bakis = cekim["ifade"] or ("" if yonetmen.ifade_var(hareket) else yon["bakis"])
    sira = (kisi.get("kod") or isim, kare.get("no") or 0)
    kadraj = cekim["kadraj"] or ("" if yonetmen.mesafe_var(hareket) else _secim(yonetmen.ZEMIN_KADRAJLARI, *sira))
    isik = "" if cekim["isik"] == "-" else cekim["isik"] or _secim(yonetmen.ZEMIN_ISIKLARI, *sira)
    sahne = _isiksiz(cekim["sahne"]) if isik else cekim["sahne"]
    return _denetlenmis(
        _cumle(f"A candid amateur phone photo of an ordinary-looking {_ozne(kisi)} in {_yer(kisi.get('sehir') or '', isim)}, ", hareket, bakis),
        _cumle("", *gorunum.values()),
        _cumle("Wearing ", cekim["kiyafet"] or yonetmen.kiyafet_sec(kisi.get("kod") or isim, kare.get("no") or 0)),
        _cumle("Place: ", sahne),
        _sart(cekim),
        _cumle("The photo is ", kadraj),
        "The face is clearly visible.",
        "Behind the person everything is in daylight and slightly soft, out of focus.",
        _cumle("Light: ", isik),
        _cumle("", yon["cevre"]),
        f"{yonetmen.KAPANIS}.",
    )


def tek_prompt(sahne, sart=""):
    sahne = sahne.strip()
    if not sahne:
        raise Ret("Görsel için sahne tarifi boş.")
    insanli = re.search(r"\b(?:person|people|man|men|woman|women)\b", sahne, re.I)
    return _denetlenmis(_stil(bool(insanli)), sahne[0].upper() + sahne[1:], _sart({"sart": sart}))
