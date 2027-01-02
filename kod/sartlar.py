"""Kullanıcının istediği ayrıntıları ayıklar ve karelere kodla işler."""

import re

from kurallar import arka_plan_temizle, sade

TURLER = ("ozellik", "kiyafet", "mekan", "eylem", "ifade", "esya", "isik", "kadraj")

SEMA = {
    "type": "array",
    "maxItems": 14,
    "items": {
        "type": "object",
        "properties": {
            "soz": {"type": "string"},
            "ingilizce": {"type": "string"},
            "tur": {"type": "string", "enum": list(TURLER)},
        },
        "required": ["soz", "ingilizce", "tur"],
    },
}

KURAL = """istenenler: fill this FIRST. One item for every single detail the request asks to be visible; miss none.
  soz: the exact Turkish words copied from the request. ingilizce: their faithful, concrete English meaning, a few words
  ("ağ onarırken" -> "mending a fishing net", "kazaklı" -> "wearing a sweater", "sabaha karşı" -> "just before dawn",
  "unlu elleriyle" -> "hands covered in white flour", "halay çeken" -> "dancing a line folk dance").
  tur: ozellik (body, face, hair), kiyafet (clothes), mekan (place), eylem (what they do), ifade (face or gaze),
  esya (object, animal, vehicle, accessory), isik (time of day, weather, light), kadraj (distance, angle, selfie).
  For eylem write more than a label: say where the hands, feet and eyes are
  ("el sallayan" -> "waving hello with one arm raised high, the open hand above head height",
  "merdiven çıkan" -> "climbing stairs, one foot raised onto the next step, knee bent",
  "çayını tutan" -> "holding a tea glass in one hand, eyes lowered to the glass").
  Describe only what is visible, never in the first person; when the user changes their mind, keep the final choice.
  The person's age, job, city and the number of photos are not items."""

_HAVA = re.compile(
    r"\b(?:gece|aksam|sabah|ogle|ikindi|ruzgar|puslu|islak (?:zemin|yol|sokak|kaldirim)|gun batim|gun dogum|safak|gunesli|yagmur|karli|kar yag|sisli|bulutlu|flas|los|karanlik)"
)
_ISIK_SOZU = re.compile(
    r"\b(?:gece|aksam|sabah|ogle|ikindi|ruzgar|puslu|islak (?:zemin|yol|sokak|kaldirim)|gun|yagmur|kar\b|karli|sis|bulut|flas|los|karanlik|isik|isig|golge|lamba|mum\b|neon|flo?resan|aydinli|hava)"
)
_SAYAC = re.compile(r"(?i)\b(?:an? )?\d+[- ]?(?:years?[- ]old|photos?|pictures?|shots?)(?: of age)?\b")
_ISTEGIN_KENDISI = re.compile(r"(?i)\b(?:photos?|pictures?|shots?|frames?)\b.*\bperson\b|\bmore (?:photos?|pictures?)\b")
_KESIN = (
    (r"gobekli", "a round pot belly", "ozellik"),
    (r"dovmeli", "visible tattoos on the forearms", "ozellik"),
    (r"yakin cekim|yakindan", "a close-up shot", "kadraj"),
    (r"boydan|tam boy", "a full-length shot, head to toe", "kadraj"),
    (r"uzaktan|uzak (?:cekim|plan|mesafe|aci)|genis (?:aci|plan|cekim)",
     "a wide shot from about six metres away, the whole body small in the frame with the place all around", "kadraj"),
    (r"belden|bel (?:plan|cekim|hizasindan)|yarim boy", "a waist-up shot from a few steps away", "kadraj"),
    (r"ayna\w* (?:selfie|ozcekim)", "a mirror selfie", "kadraj"),
    (r"selfie|ozcekim", "an arm's-length selfie", "kadraj"),
    (r"ciddi", "a serious, unsmiling face", "ifade"),
    (r"gul(?:uyor|sun|er|umse(?!meden|miyor|mesin|meyen|mez)\w*|umsuyor|erek|en)\b", "smiling", "ifade"),
    (r"kameraya bak(?!m[aiu])", "looking into the camera", "ifade"),
)
# Olumsuz söz isteme tersiyle girmesin: görünmesi gereken yazılır.
INSAN = re.compile(r"\b(?:adam|kadin|erkek|kisi|biri|insan)(?:i|a|in|ya|yi|im|lar|ler|lari)?\b")
UZAK_SOZU = re.compile(r"\b(?:boydan|tam boy|uzaktan|uzak (?:cekim|plan|mesafe|aci)|genis (?:aci|plan|cekim)|belden|bel (?:plan|cekim|hizasindan)|yarim boy)")
_UZAK_KADRAJ = re.compile(r"(?i)\b(?:wide|full[- ]length|full[- ]body|head to toe|waist[- ]up|knees[- ]up|far|distance|metres|meters|steps away)\b")
_YAKIN_KADRAJ = re.compile(r"(?i)\b(?:close|selfie|head[- ]and[- ]shoulders)\b")


def uzak_mi(kadraj):
    return bool(_UZAK_KADRAJ.search(kadraj or ""))


def yakin_mi(kadraj):
    return bool(_YAKIN_KADRAJ.search(kadraj or ""))


_SADE_ISTEK = re.compile(r"(?i)[,.]?\s*\b(?:sadece|yaln[ıi]z(?:ca)?) (?:bir )?res[i]?m(?:i)?(?! (?:çerçeve|cerceve|sergi|öğretmen|ogretmen))(?: (?:çiz|ciz|yap|olsun))?\b[,:.]?")


def sade_istek(metin):
    """('sadece resim' sözü var mı, o söz çıkarılmış istek)"""
    kalan, kac = _SADE_ISTEK.subn(" ", metin)
    return bool(kac), " ".join(kalan.split()).strip(" ,:")


_TERS = (
    (r"kameraya bakm[aiu]\w*", "head turned to one side, looking at something off to that side"),
    (r"gul(?:me|umseme|mu|umsemi)(?:den|sin|yor)\w*", "a relaxed neutral face with closed lips"),
)
_SIRA = {
    "ilk": 1, "birinci": 1, "ikinci": 2, "ucuncu": 3, "dorduncu": 4, "besinci": 5, "altinci": 6, "yedinci": 7,
    "sekizinci": 8, "sonuncu": -1, "son": -1,
}  # fmt: skip
_SIRA_IZI = re.compile(
    rf"\b(?!sonunda\b)({'|'.join(_SIRA)})(?:(?:s?[iu]n)?d[ae]\b| (?:foto|kare|resim|resm)\w*)"
)
_YASADIGI_YER = re.compile(r"\b(?:yasayan|yasiyor)\b")
_YALNIZ_ESLIK = re.compile(
    r"(?i)^(?:together )?(?:with )?(?:(?:his|her|their|the|a|some) )?(?:family|friends?|colleagues?|coworkers?|partner|wife|husband|relatives)"
    r"(?:(?: and|,) (?:(?:his|her|their) )?(?:family|friends?|colleagues?|relatives))*$"
)
_OLUMSUZ = re.compile(r"(?i)^(?:no|not|without|never|even if|but not|nor|i|imagine)\b")
_SOZ_OLUMSUZ = r"(?!\w*(?:'?\w+)? (?:olmasin|istemiyorum|istemem|degil))"


def _olumlu(ingilizce):
    """Görsel modeli olumsuzu tersine çizebildiği için yalnız istenen kısım kalır."""
    ingilizce = re.sub(r"(?i)\bnot looking (?:at|into) the camera\b", "head turned to one side, looking at something off to that side", ingilizce)
    ingilizce = re.sub(r"(?i)^in the (?:first|second|third|last|final)(?: (?:one|photo))?,? *", "", ingilizce)
    parcalar = re.split(r" *[,;] *| +(?=without )", ingilizce)
    return ", ".join(p for p in parcalar if p and not _OLUMSUZ.match(p))


_VAZGECILEN = re.compile(
    r"(?i)[^.!?;]*?\b(?:dedim|demiştim|diyecektim) ama\b(?:[ ,]*(?:yok|hayır|neyse|vazgeçtim|boş ?ver))*[ ,]*"
)
_ISTENMEYEN = re.compile(r"(?i)[^.,!?;]*\b(?:selfie|özçekim) (?:istemiyorum|istemem|olmasın)\b[,.]?")


def son_hali(metin):
    """Vazgeçilen ve istenmeyen sözler modele hiç gitmez; güvenlik denetimi asıl metinde yapılır."""
    return " ".join(_ISTENMEYEN.sub(" ", _VAZGECILEN.sub(" ", metin)).split()) or metin


def mekan_listesi(metin):
    """'...: kafede, parkta, evde' biçimindeki mekân sayımı."""
    if ":" not in metin:
        return []
    kuyruk = re.sub(r",?\s*\d+\s*(?:tane\s*)?(?:fotoğraf|foto|kare|resim)\w*.*$", "", metin.split(":", 1)[1])
    parcalar = [p.strip(" .!") for p in re.split(r",| ve ", kuyruk)]
    yerler = [p for p in parcalar if p and len(p.split()) <= 5]
    return yerler if all(re.search(r"(?:[dt][ae]|ken)\b", sade(p)) for p in yerler) else []


def _kare_no(metin, soz, adet):
    """Sözün geçtiği parçada 'ilk fotoğrafta', 'ikincide' gibi bir sıra varsa o kare."""
    for parca in re.split(r"[,;:.]| ve ", sade(metin)):
        if sade(soz) in parca and (uyan := _SIRA_IZI.search(parca)):
            no = _SIRA[uyan[1]]
            return adet if no == -1 else min(no, adet)
    return 0


_GIYSI = re.compile(
    r"(?i)\b(?:t-?shirts?|shirts?|tee|tops?|blouses?|dress(?:es)?|skirts?|jeans|trousers|pants|shorts|sweaters?|sweatshirts?|hoodies?"
    r"|jumpers?|cardigans?|jackets?|coats?|raincoats?|suits?|vests?|waistcoats?|aprons?|uniforms?|overalls?|scarf|scarves|headscarf"
    r"|hats?|caps?|beanies?|shoes|boots|sneakers|sandals|gloves|ties?|clothes|clothing|outfits?|pyjamas|pajamas|robes?|gowns?"
    r"|kaftans?|shalwar|wearing|denim|linen|knit\w*)\b"
)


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
        ingilizce = re.sub(r"(?i)^always ", "", _olumlu(ingilizce))
        if tur == "kiyafet":
            ingilizce = re.sub(r"(?i)^(?:wearing|in|with) ", "", ingilizce)
        if not soz or not ingilizce or not ingilizce.isascii() or tur not in TURLER or sade(soz) not in duz:
            continue
        # "female architect" gibi bir söz giysi sayılırsa kişi giysisiz çiziliyor
        if tur == "kiyafet" and not (_GIYSI.search(ingilizce) or re.search(r"\bgiy|kiyafet|elbise", sade(soz))):
            continue
        if tur in ("mekan", "ozellik", "esya") and re.search(r"\byasinda\b", sade(soz)):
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
    yalniz = re.compile(rf"{re.escape(sade(meslek))}(?: (?:erkek|kadin))?")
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
