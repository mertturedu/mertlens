"""Hangi kişi ve hangi giysi: yerel modelden bağımsız, yazılan sözden okunur."""

import re

from kurallar import CINSEL_NEDENI, SOYMA_CIKTI, Ret, sade, soyma_denetle, yaslar

_KADIN = r"(?:kadin|kiz|abla|hatun|hanimefendi|hanim|teyze)"
_ERKEK = r"(?:adam|erkek|abi(?!ye)|herif|beyefendi|amca)"
_KIM = rf"(?:{_KADIN}|{_ERKEK}|karakter|kisi|tip|eleman|arkadas|model|surat)"
_EK = r"(?:imiz|umuz|miz|muz|ni|yi|nin|nun|in|un|ya|ye|yla|yle|la|le|i|u|a|e|m)*(?![a-z])"
_ONCEKI = r"(?:demin(?:ki| ki)?|az onceki|biraz onceki|bi onceki|bir onceki|onceki|gecen|son|yukaridaki)"

_GUCLU = (
    rf"\bayn(?:i|en)\w*(?: (?:{_KIM}){_EK})?",
    rf"\b(?:bu|su|o) (?:{_KIM}){_EK}",
    rf"\b{_ONCEKI} (?:(?:cizdigin|yaptigin|cizilen) )?(?:{_KIM}){_EK}",
    r"\b(?:demin|az once|biraz once|en son|son|gecen|onceki) (?:cizdig|yaptig|cizilen|yapilan)\w*",
    r"\b(?:onu|ona|onun|bunu|buna|bunun|kendisi\w*|yine o|aynen o|ilk karakter\w*)\b",
    rf"\b(?:{_KIM})(?:imiz|umuz)\b",
    rf"\bolan (?:{_KIM}){_EK}",
)
# "adamı çiz": belli bir kişiyi anlatır, ama yaş ya da "bir … adam" tarifi yanında yeni kişidir
_BELIRLI = rf"\b(?:{_KIM}) ?(?:i|u|yi|ni|in|un|nin|nun)\b"
_ZAYIF = r"\b(?:devam|bir de|bi de|bir tane daha|bir daha|daha ekle|bu sefer|bu kez|yine|tekrar)\b"
_YENI = r"\b(?:yeni|baska|farkli|bambaska) (?:bir )?(?:biri|kimse|" + _KIM[3:-1] + r")\b"
_BELIRSIZ = rf"\bbir (?:(?!tane\b|daha\b|de\b)[a-z'-]+ ){{0,4}}?(?:{_KADIN}|{_ERKEK}){_EK}"
_YANINDAKI = rf"\byaninda\w*(?: [a-z]+){{0,3}} (?:{_KIM}|biri)\w*"
_ORTAK_SOZ = {"deniz", "can", "gunes", "bulut", "ipek"}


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
            ek = r"(?:'?(?:y?[iu]|n[iu]n|y?[ea]|y?l[ea]))?(?![a-z'])"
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
    elif re.search(rf"\b{_ERKEK} karakter", duz):
        adaylar = [k for k in adaylar if k.get("cinsiyet") == "erkek"]
    elif re.search(rf"\b{_KADIN} karakter", duz):
        adaylar = [k for k in adaylar if k.get("cinsiyet") == "kadin"]
    meslekli = [k for k in adaylar if k.get("meslek") and re.search(rf"\b{re.escape(sade(k['meslek']))} olan\b", duz)]
    adaylar = meslekli or adaylar
    if re.search(r"\bgozluklu olan\b", duz):
        adaylar = [k for k in adaylar if (k.get("gorunum") or {}).get("gozluk")] or adaylar
    if not adaylar:
        return None
    if re.search(r"\bilk (?:karakter|kisi)", duz):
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

_GIYSILER = (  # (söz kökü, İngilizce, çoğul)
    (r"takim elbise", "suit", False), (r"abiye", "evening gown", False), (r"gelinlik", "wedding dress", False),
    (r"elbise", "dress", False), (r"ete[kg]", "skirt", False), (r"gomle[kg]", "shirt", False),
    (r"t-?[sş]?i?sort|tisort|t-?shirt", "t-shirt", False), (r"kaza[kg]", "sweater", False), (r"hirka", "cardigan", False),
    (r"kapusonlu(?: sweatshirt)?", "hoodie", False), (r"sweatshirt|svetsort", "sweatshirt", False),
    (r"blazer", "blazer", False), (r"ceket", "jacket", False), (r"mont", "winter jacket", False), (r"kaban", "coat", False),
    (r"palto", "overcoat", False), (r"trenckot", "trench coat", False), (r"yagmurlu[kg]", "raincoat", False),
    (r"yele[kg]", "waistcoat", False), (r"bluz", "blouse", False), (r"kot pantolon", "jeans", True), (r"pantolon", "trousers", True),
    (r"kot(?! (?:ceket|sort|gomle|etek|eteg|mont|yele|elbise|tulum))|jean", "jeans", True),
    (r"sort", "shorts", True), (r"esofman", "tracksuit", False), (r"onlu[kg]", "apron", False),
    (r"tulum", "overalls", True), (r"pijama", "pyjamas", True), (r"uniforma", "uniform", False),
    (r"kravat", "necktie", False), (r"papyon", "bow tie", False), (r"atki", "scarf", False),
    (r"basortu|turban|esarp", "headscarf", False), (r"sapka", "hat", False), (r"bere", "beanie", False),
    (r"kasket", "flat cap", False), (r"spor ayakkabi", "sneakers", True), (r"ayakkabi", "shoes", True),
    (r"bot(?=lar|lu|u\b)|cizme(?=ler|li|yle)", "boots", True), (r"sandalet", "sandals", True),
)
_GIYSI_EK = r"(?:lar|ler|si|su|li|lu|yla|yle|la|le|yi|yu|nin|nun|in|un|dan|den|da|de|ya|ye|i|u|a|e|n|m)*(?![a-z])"
_RENKLER = {
    "kirmizi": "red", "mavi": "blue", "siyah": "black", "beyaz": "white", "yesil": "green", "sari": "yellow",
    "mor": "purple", "pembe": "pink", "turuncu": "orange", "gri": "grey", "kahverengi": "brown", "lacivert": "navy blue",
    "bordo": "burgundy", "bej": "beige", "krem": "cream", "haki": "khaki", "turkuaz": "turquoise", "lila": "lilac",
    "antrasit": "charcoal grey", "hardal": "mustard yellow", "ekru": "ecru", "somon": "salmon pink", "visne": "cherry red",
}
# sıra İngilizce sıfat sırasıdır: boy, kol, renk, desen, kumaş
_NITELIKLER = (
    {"kalin": "thick", "kislik": "warm winter", "yazlik": "light summer", "bol": "loose", "sik": "smart"},
    {"dizustu": "above-the-knee", "dizboyu": "knee-length", "dizalti": "below-the-knee", "bilekboy": "ankle-length",
     "uzun": "long", "maksi": "long", "kisa": "short", "mini": "short", "midi": "midi-length"},
    {"uzunkollu": "long-sleeved", "kisakollu": "short-sleeved", "kolsuz": "sleeveless", "bogazli": "turtleneck"},
    _RENKLER,
    {"cizgili": "striped", "kareli": "plaid", "cicekli": "floral", "puantiyeli": "polka-dot", "desenli": "patterned", "duz": "plain"},
    {"deri": "leather", "kot": "denim", "keten": "linen", "yun": "wool", "yunlu": "wool", "triko": "knit", "orgu": "knit",
     "saten": "satin", "kadife": "velvet", "pamuklu": "cotton"},
)
_ATLA = {"bir", "renk", "rengi", "renkli", "boy", "boyu", "boylu", "ve"}
_BIRLESIK = (
    (r"diz ustu(?:nde)?", "dizustu"), (r"diz boyu", "dizboyu"), (r"diz alti(?:nda)?", "dizalti"), (r"bilek boyu?", "bilekboy"),
    (r"uzun kollu", "uzunkollu"), (r"kisa kollu", "kisakollu"), (r"\bacik (?=[a-z])", "acik_"), (r"\bkoyu (?=[a-z])", "koyu_"),
)


def _nitelik(soz):
    ton, _, kok = soz.rpartition("_")
    for sira, tablo in enumerate(_NITELIKLER):
        for aday in (kok, re.sub(r"(?:dan|den|li|lu|lar|ler)$", "", kok)):
            if aday in tablo:
                ek = {"acik": "light ", "koyu": "dark "}.get(ton, "")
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
            if any(m.start() < son and bas < m.end() for bas, son in dolu) or re.search(r"dag(?:in)? $", duz[: m.start()]):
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
        if re.match(r" (?:de |da )?(?:olmasin|istemiyorum|yok|giymesin|yerine)\b", duz[son:]):
            onceki_son = son
            continue
        sinir = parcalar[sira + 1][0] if sira + 1 < len(parcalar) else len(duz)
        # "gömleği mavi olsun", "elbisesinin boyu diz altı olsun"
        if sonra := re.match(r"((?: (?:de|da|rengi|boyu|[a-z_]+))??(?: [a-z_]+){1,2}) olsun", duz[son:sinir]):
            nitelikler += [n for s in sonra[1].split() if (n := _nitelik(s))]
        sonuc.append(_sozce(nitelikler, ad, cogul))
        onceki_son = son
    if not sonuc:
        renk = re.search(r"\b((?:acik_|koyu_)?[a-z]+)(?:lar)? (?:giy(?!si)\w*|icinde|kiyafet\w*)", duz)
        if renk and (n := _nitelik(renk[1])) and n[0] == 3:
            return f"{n[1]} clothes"
    return " and ".join(dict.fromkeys(sonuc))


_AYNI_GIYSI = re.compile(
    r"\bayni (?:kiyafet|giysi|elbise|seyler|ustu)\w*|\bkiyafet\w* (?:ayni|degismesin)|\bustundekiler\w* ayni"
)


def ayni_giysi_mi(metin):
    return bool(_AYNI_GIYSI.search(sade(metin)))


_EN_GIYSI = re.compile(
    r"(?i)\b(?:t-?shirts?|shirts?|tee|tops?|blouses?|dress(?:es)?|skirts?|jeans|trousers|pants|shorts|sweaters?|sweatshirts?|hoodies?"
    r"|jumpers?|pullovers?|cardigans?|jackets?|blazers?|coats?|raincoats?|overcoats?|parkas?|suits?|vests?|waistcoats?|aprons?|uniforms?"
    r"|overalls?|tracksuits?|scarf|scarves|headscarf|shawls?|hats?|caps?|beanies?|shoes|heels|boots|sneakers|sandals|gloves|ties?|neckties?"
    r"|clothes|clothing|outfits?|attire|wear|pyjamas|pajamas|robes?|gowns?|kaftans?|shalwar|denim|linen|knit\w*|swim\w*|scrubs)\b"
)


def kiyafet_temizle(deger):
    """Kıyafet alanında yalnız giysi kalır; modelin yazdığı istek cümlesi ya da kişi tarifi atılır."""
    deger = str(deger or "").strip()
    if SOYMA_CIKTI.search(deger):
        raise Ret(CINSEL_NEDENI)
    deger = re.sub(r"(?i)^.*?\b(?:wearing|dressed in)\s+", "", deger)
    if re.search(r"(?i)\b(?:draw|same (?:wo)?man|same person|same character)\b", deger) or not _EN_GIYSI.search(deger):
        return ""
    return deger
