"""Karede asıl kişinin yanında kim var, nasıl duruyorlar ve ortam ne kadar canlı."""

import re
import zlib

from kurallar import rakamla, sade

# Portreden sonraki karelerde sırayla yanındaki kişi sayısı.
DAGILIM = (1, 2, 0, 1, 3)

DIZILIS = {
    1: (
        "On the left, {asil}. On the right, {a}, leaning a shoulder into the main person; both look at the camera with small closed smiles",
        "On the right, {asil}, caught mid-step and turning to the other. On the left, {a}, walking alongside and talking",
        "Facing the camera, {asil}, listening with one elbow on a table. In the near corner, seen partly from the side, {a}, talking",
        "On the left, {asil}, eyes on the lens. On the right, {a}, looking down at something in one hand, heads close together",
    ),
    2: (
        "In the middle, {asil}, looking at the friend on the left who is talking. On the left, {a}. On the right, {b}",
        "In the middle, {asil}, smiling at the camera. On the left, {a}. On the right, {b}, with a hand on the main person's shoulder",
        "Around a small table, in the middle facing the camera, {asil}. On the left, {a}, pouring tea. On the right, {b}, leaning back",
    ),
    3: (
        "Nearest on the left, {asil}, turning to the camera. Beside the main person at the table, {a} serving food, {b} pouring water and {c} reaching across",
        "An uneven group standing close, second from the left {asil}. Around the main person: {a}, {b} and {c}, one of them half cut off by the frame edge",
        "Sitting together, in front on the left {asil}, glancing up. Around the main person: {a} lying on one elbow, {b} laughing softly and {c} cutting fruit",
    ),
}
SELFIE = {
    1: "An arm's-length selfie: in front, {asil}, one arm stretched toward the camera. Behind one shoulder, {a}, squinting",
    2: "An arm's-length selfie: in front, {asil}, one arm stretched toward the camera. Behind, {a} and {b}, heads tilted in",
    3: "An arm's-length selfie: in front, {asil}, one arm stretched toward the camera. Crowding in behind, {a}, {b} and {c}",
}

_KADINLAR = (
    "a woman with short grey hair", "a woman with a blonde bob", "a woman with long black hair tied up",
    "a woman with curly auburn hair", "a woman in a patterned headscarf", "a woman with a short black pixie cut",
)  # fmt: skip
_ERKEKLER = (
    "a bearded man with a shaved head", "a tall man with grey hair", "a man with curly black hair",
    "a man with a moustache and thinning hair", "a man with short sandy hair", "a heavy-set man with a black beard",
)  # fmt: skip
_BUYUKLER = (
    "an older woman with a headscarf", "an older man with white hair and a moustache", "an older woman with short grey hair",
    "an older man with a flat cap",
)  # fmt: skip
_GIYSILER = (
    "a yellow raincoat", "a grey hoodie", "a white shirt", "a denim jacket", "a black blazer",
    "a red checked shirt", "a beige trench coat", "an orange fleece", "a mustard sweater",
)  # fmt: skip
_YASLAR = ("in the mid thirties", "in the early forties", "in the fifties")
_YUZ_YAPI = (
    "a round face and a small nose", "a long narrow face and a prominent nose", "a square jaw and a sturdy build",
    "full cheeks and a heavier build", "high cheekbones and a slim build",
)  # fmt: skip
_AYIRT = ("curly", "short", "long", "bob", "blonde", "grey", "black", "shaved", "headscarf", "auburn", "bald", "sandy")

# Üç derinlik, kullanımda eşyalar ve kameraya bakmayan insanlar ortamı canlı gösterir.
_YASAM = (
    (r"workshop|atelier|studio|garage|tailor|shop", (
        "another worker busy at the back beside a bright window, tools and materials lying about",
        "offcuts near the lens and a colleague bent over a bench under a hanging lamp",
    )),
    (r"caf[eé]|tea\b|coffee|restaurant", (
        "used tea glasses on small tables, a waiter carrying a tray and other adults talking further back",
        "a half-drunk coffee near the lens, warm hanging bulbs and an adult barista turned away behind",
    )),
    (r"office|clinic|desk|library|staff room", (
        "a blurred plant and a mug up front, two coworkers chatting by a tall window",
        "colleagues busy further back, papers and mugs lying around, daylight mixing with desk lamps",
    )),
    (r"market|bazaar|street", (
        "crates of vegetables in one near corner and a vendor weighing tomatoes under patched canvas",
        "people walking past seen from behind, a striped awning and a cat on a chair",
    )),
    (r"sea|beach|ferry|promenade|harbou?r|shore|boat", (
        "gulls swooping close, two adults seen from behind at the railing and choppy water beyond",
        "a few adults strolling far off, wind lifting hair and collars, boats bobbing",
    )),
    (r"park|grass|garden|picnic|forest", (
        "a thermos and paper cups on a checked blanket, adults sitting further back in dappled light",
        "thin smoke from a grill, a folding table and someone walking between the trees",
    )),
    (r"kitchen|living|home|dinner|table|balcony", (
        "shared plates, torn bread and half-filled glasses, someone bringing a pot through a lamp-lit doorway",
        "steam rising from a pot, an adult rinsing herbs with their back turned",
    )),
)
_YASAM_GENEL = ("a few adults going about their day further back, turned away from the camera",)

_YALNIZ = re.compile(r"\b(?:tek basina|yalniz basina|tek kisi(?:lik)?|yaninda kimse)\b")
_TURLER = (
    ("is", r"\b(?:is arkadas|meslektas|ekibiyle|ekip arkadas)"),
    ("aile", r"\b(?:ailesi|aile(?:siyle| ile)|annesi|babasi|anne babasi|akrabalari|kuzeni)"),
    ("es", r"\b(?:esiyle|esi ile|sevgilisi|nisanlisi|kocasi|karisi)"),
    ("arkadas", r"\b(?:arkadas|dostlari|dostuyla|kardesi|kalabalik|grup(?:ca|la)?\b)"),
)


def _sec(havuz, *anahtar):
    return havuz[zlib.crc32("|".join(map(str, anahtar)).encode()) % len(havuz)]


def istek(metin):
    """('yalniz', 0), (tür, sayı) ya da kullanıcı bir şey demediyse None."""
    duz = rakamla(sade(metin))
    if _YALNIZ.search(duz):
        return "yalniz", 0
    for tur, iz in _TURLER:
        uyan = re.search(iz, duz)
        if not uyan:
            continue
        sayi = re.search(r"\b([1-9]) (?:kiz |erkek |yakin )?(?:is )?(?:arkadas|dost|kisi|meslektas)", duz)
        cogul = re.search(rf"{iz}\w*(?:lar|ler)|kalabalik|grup|ailesi|aile(?:siyle| ile)", duz)
        return tur, min(3, int(sayi[1]) if sayi else 2 if cogul else 1)
    return None


_KIMLE = (
    r"(?:family|friends?|colleagues?|coworkers?|relatives|partner|wife|husband)"
)
_YANINDA = re.compile(
    rf"(?i),?\s*\b(?:(?:standing|sitting|posing) )?(?:next to|together with|with|beside|among|surrounded by|alongside)\s+"
    rf"(?:(?:his|her|their|the|a|some|two|three)\s+)?{_KIMLE}(?:(?: and|,)\s+(?:(?:his|her|their)\s+)?{_KIMLE})*"
)


def yanindasiz(hareket):
    """Planlayıcının harekete yazdığı "ailesiyle" sözü modele çocuk da çizdiriyor; yanındakileri program ekler."""
    return _YANINDA.sub("", str(hareket or "")).strip(" ,.")


def _turler(metin):
    duz = rakamla(sade(metin))
    return [tur for tur, iz in _TURLER if re.search(iz, duz)]


def dagit(metin, kareler, niyet):
    """Her kareye yanındakileri yazar; yeni kişinin ilk karesi kimlik portresidir ve tek kalır."""
    istenen, turler = istek(metin), _turler(metin)
    sayili = re.search(r"\b[1-9] (?:kiz |erkek |yakin )?(?:is )?(?:arkadas|dost|kisi|meslektas)", rakamla(sade(metin)))
    yeni = []
    for sira, kare in enumerate(kareler):
        portre = niyet == "yeni_kisi" and sira == 0
        if portre or (istenen and istenen[0] == "yalniz"):
            eslik = ""
        elif istenen:
            sirasi = sira - (niyet == "yeni_kisi")
            kac = istenen[1] if sayili or istenen[1] == 1 else (2, 1, 3)[sirasi % 3]
            eslik = f"{turler[sirasi % len(turler)]}:{kac}"
        else:
            kac = DAGILIM[(sira - (niyet == "yeni_kisi")) % len(DAGILIM)]
            eslik = f"arkadas:{kac}" if kac else ""
        temiz = {a: yanindasiz(kare[a]) for a in ("hareket", "eylem") if kare.get(a)}
        yeni.append(kare | temiz | {"eslik": eslik})
    return yeni


def yaz(metin):
    """Kullanıcı yanındakiler için bir şey dediyse kare alanı, demediyse boş sözlük."""
    istenen = istek(metin)
    if not istenen:
        return {}
    return {"eslik": "" if istenen[0] == "yalniz" else f"{istenen[0]}:{istenen[1]}"}


def coz(eslik):
    tur, _, kac = str(eslik or "").partition(":")
    return (tur, int(kac)) if kac.isdigit() and 0 < int(kac) <= 3 else ("", 0)


def yanindakiler(tur, kac, anahtar, sira, cinsiyet, asil_gorunum, asil_kiyafet):
    """Asıl kişiden saçı ve giysisi belirgin farklı yetişkinler."""
    ayni_sac = {s for s in _AYIRT if s in asil_gorunum.lower()}
    kisiler, giysiler = [], [g for g in _GIYSILER if not set(g.split()[1:-1]) & set(asil_kiyafet.lower().split())]
    for n in range(kac):
        if tur == "es" and n == 0:
            havuz = _ERKEKLER if cinsiyet == "kadin" else _KADINLAR
        elif tur == "aile" and n == 0:
            havuz = _BUYUKLER
        else:
            havuz = _KADINLAR if (zlib.crc32(f"{anahtar}|{sira}".encode()) + n) % 2 else _ERKEKLER
        uygun = [k for k in havuz if k not in {x[0] for x in kisiler} and not any(s in k for s in ayni_sac)] or list(havuz)
        kisiler.append((_sec(uygun, anahtar, sira, n), _sec(giysiler, anahtar, sira, n, "giysi")))
    ekler = []
    for n, (kisi, giysi) in enumerate(kisiler):
        yas = "" if kisi.startswith("an older") else f" {_sec(_YASLAR, anahtar, sira, n, 'yas')}"
        yuz = _YUZ_YAPI[(zlib.crc32(f"{anahtar}|{sira}".encode()) + n) % len(_YUZ_YAPI)]
        ekler.append(f"{kisi}{yas}, with {yuz}, in {giysi}")
    return ekler


def dizilis(kac, anahtar, sira, selfie=False):
    return SELFIE[kac] if selfie else _sec(DIZILIS[kac], anahtar, sira)


_GENC_YERI = re.compile(r"(?i)\b(?:school\w*|class\s?room\w*|students?|pupils?|university|campus|kindergarten|playground|lecture)\b")
YETISKIN_YERI = "a small quiet room with a window, a kettle and mugs on a shelf"
TEK_MESLEKTAS = "one grey-haired older colleague reading a paper further back"


# Öne giren bir şey ve farklı ifadeler kareyi dizilmiş olmaktan çıkarır.
_ONDE = (
    "a blurred shoulder of someone seen from behind crosses one corner of the frame",
    "the edge of a table with glasses crosses the foreground",
    "a chair back with a hanging bag cuts into one corner of the frame",
    "",
)
IFADELER = "The others each do something different, one listening with a faint closed smile, one glancing down, one turned to talk."
BAKIS_NOKTASI = "Taken by someone standing a few steps away, the camera a little above eye level and at an angle."


def onde(anahtar, sira):
    return _sec(_ONDE, anahtar, sira, "onde")


def yetiskin_mekani(sahne):
    """Okul gibi yerlerde arka plana genç yüzler çiziliyor; yerine yetişkinlerin odası yazılır."""
    return YETISKIN_YERI if _GENC_YERI.search(sahne or "") else sahne


def yetiskin_hareketi(hareket):
    return "" if _GENC_YERI.search(hareket or "") else hareket


def yasam(sahne, anahtar="", sira=0):
    if sahne == YETISKIN_YERI:
        return TEK_MESLEKTAS
    for iz, havuz in _YASAM:
        if re.search(rf"(?i)\b(?:{iz})", sahne or ""):
            return _sec(havuz, anahtar, sira)
    return _YASAM_GENEL[0]
