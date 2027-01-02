"""Karede asıl kişinin yanında kim var, nasıl duruyorlar ve ortam ne kadar canlı."""

import re
import zlib

from kurallar import rakamla, sade

# Portreden sonraki karelerde sırayla yanındaki kişi sayısı.
DAGILIM = (1, 2, 0, 1, 3)

# İfade adıyla söylenmezse yüz aktarımı portrenin donuk yüzünü getirir; aynı söz çizime ve aktarıma yazılır.
_GULUS = "a relaxed warm smile with the teeth just showing"
_HAFIF = "a soft closed-mouth smile that reaches the eyes"
_KONUSUR = "lips slightly parted as if mid sentence, a relaxed friendly face"
_DALGIN = "an absorbed, interested look with lips pressed lightly together"
TEK_IFADELER = (_HAFIF, "lips slightly parted as if about to say something", "a calm relaxed face with warm eyes")

# Birlikte poz: herkes birbirine değer ve kameraya döner.
_POZ = {
    1: (
        ("Posing together, cheerful and close: in front, {asil}, one arm around the other's waist. Beside, {a}, their heads tipped together until they touch, both looking into the camera and smiling", _GULUS),
        ("Posing together: {asil}, with a hand resting on the other's shoulder. Pressed close, {a}, leaning in with an easy smile, both facing the camera", _HAFIF),
    ),
    2: (
        ("Squeezing into one picture: in the middle {asil}, leaning forward toward the camera. {a} leans in from one side with an arm behind the main person, smiling. {b} presses in cheek close from the other side, one hand on the main person's shoulder, eyes creased with a smile. All three look into the camera", _GULUS),
        ("Three people bunched together with shoulders overlapping: in the middle {asil}. {a} rests an elbow on the main person's shoulder and grins. {b} tilts in from the side, smiling. All three look into the camera", _HAFIF),
    ),
    3: (
        ("Four people crowding into one picture, shoulders overlapping and everyone turned to the camera: in front {asil}. Around the main person: {a} leaning in with a smile, {b} with a hand on a shoulder, smiling, and {c} half behind, head tilted", _GULUS),
    ),
}
# Birlikte iş: herkesin eli, bakışı ve ağzı bir şeyle meşgul.
_IS = (
    (r"caf[eé]|tea\b|coffee|restaurant", {
        1: (("A candid moment at a small table: {asil}, listening with chin resting on one hand, eyes on the other. Opposite, {a}, telling a story with both hands in the air", _HAFIF),),
        2: (("A candid moment at a small table: {asil}, turned to the friend who is talking. {a} tells a story with both hands in the air. {b} stirs a tea glass and grins at them", _HAFIF),),
        3: (("A candid moment around a crowded table: {asil}, raising a tea glass to clink with the others. {a}, {b} and {c} lean in with their glasses almost touching, talking over each other", _GULUS),),
    }),
    (r"kitchen|living|home|dinner|dining|table", {
        1: (("A candid moment over a meal: {asil}, holding out a plate. Across the corner, {a}, reaching for it with both hands while talking, mouth open mid-word. Their eyes are on each other and on the food", _HAFIF),),
        2: (("A candid moment over a meal: {asil}, holding out a plate. {a} reaches for it with both hands while talking. {b} ladles food from a pot and glances up at them, smiling. Their eyes are on each other and on the food", _HAFIF),),
        3: (("A candid moment over a crowded meal: {asil}, raising a tea glass to clink with the others. {a} pours from a pot, {b} tears bread while talking and {c} reaches across with a glass, glasses almost touching", _GULUS),),
    }),
    (r"office|clinic|desk|library|studio|workshop|atelier|garage|shop|room|site", {
        1: (("A candid moment at work: {asil}, leaning on one hand over a large sheet on the table, looking up and about to answer. Beside, {a}, pointing at a corner of the sheet and explaining with the other hand raised", _KONUSUR),),
        2: (("A candid moment at work, three heads close over one large sheet on a table: {asil}, looking up and about to answer. {a} points at a corner and explains with the other hand raised. {b} traces a line with a pencil, frowning with interest", _KONUSUR),),
        3: (("A candid moment at work, gathered around one table: {asil}, handing over a folder. {a} takes it while talking, {b} points at a large sheet and {c} writes, head bent", _KONUSUR),),
    }),
    (r"harbou?r|\bboat\b|quay|fish", {
        1: (("A candid moment by the water: {asil}, pulling a rope with both hands and smiling sideways. Beside, {a}, leaning back on the same rope and calling something out", _GULUS),),
        2: (("A candid moment by the water, three people hauling one net together with arms stretched: {asil}, pulling with both hands and smiling. {a} leans back and calls out over one shoulder. {b} crouches, gathering the slack", _GULUS),),
        3: (("A candid moment by the water, four people working on one net: {asil}, holding it up and smiling. {a} pulls the far end and calls out, {b} crouches gathering the slack and {c} points at a knot", _GULUS),),
    }),
    (r"", {
        1: (("A candid moment walking arm in arm, turned toward each other mid conversation: {asil}, gesturing with the free hand. Beside, {a}, listening with an easy smile", _KONUSUR),),
        2: (("A candid moment walking together in the middle of a conversation: in the middle {asil}, gesturing with one hand. {a} turns to listen with an easy smile. {b} points ahead at something while talking", _KONUSUR),),
        3: (("A candid moment walking as a group, bodies turned toward each other: {asil}, gesturing with one hand. {a} listens with an easy smile, {b} points ahead while talking and {c} follows half a step behind, smiling", _KONUSUR),),
    }),
)
SELFIE = {
    1: "An arm's-length selfie, cheek to cheek: in front {asil}, one arm stretched toward the camera. {a} rests a chin near the main person's shoulder, smiling",
    2: "An arm's-length selfie crammed together: in front {asil}, one arm stretched toward the camera. {a} and {b} lean in from behind, faces close, smiling",
    3: "An arm's-length selfie crammed together: in front {asil}, one arm stretched toward the camera. {a}, {b} and {c} crowd in behind, smiling",
}

# yüz biçimi sözü Turbo'da işlemiyor; kişileri saç, sakal ve gözlük ayırır
_KADINLAR = (
    "a woman with a short ash-brown bob and round glasses", "a woman with light brown hair clipped up and fair freckled skin",
    "a woman with dyed dark red hair and reading glasses pushed up on her head", "a woman in a loosely tied floral headscarf",
    "a woman with a short black pixie cut and small hoop earrings", "a woman with a long dark plait and a deep suntan",
)  # fmt: skip
_ERKEKLER = (
    "a clean-shaven man with thinning fair hair and rimless glasses", "a completely bald clean-shaven man with a deep suntan",
    "a clean-shaven man with light brown hair and fair freckled skin", "a man with a thick moustache and a flat cap",
    "a lanky clean-shaven man with messy ginger hair", "a man with a short goatee and black-framed glasses",
    "a bearded man with a shaved head",
)  # fmt: skip
_SAKALLI = ("bearded", "goatee", "black beard")
_BUYUKLER = (
    "an older woman with a headscarf", "an older man with white hair and a moustache", "an older woman with short grey hair",
    "an older man with a flat cap",
)  # fmt: skip
_GIYSILER = (
    "a mustard t-shirt", "a grey hoodie", "a white shirt", "a denim jacket", "a black blazer",
    "a red checked shirt", "a beige shirt", "an orange fleece", "a mustard sweater",
)  # fmt: skip
_YASLAR = ("in the mid thirties", "in the early forties", "in the fifties")
_AYIRT = ("curly", "short", "long", "bob", "blonde", "grey", "black", "shaved", "headscarf", "auburn", "bald", "sandy")

# Üç derinlik, kullanımda eşyalar ve kameraya bakmayan insanlar ortamı canlı gösterir.
_YASAM = (
    (r"caf[eé]|tea\b|coffee|restaurant", (
        "used tea glasses on small tables, a waiter carrying a tray and other adults talking further back",
        "a half-drunk coffee near the lens, warm hanging bulbs and an adult barista turned away behind",
    )),
    (r"workshop|atelier|studio|garage|tailor|shop(?![ -]?(?:front|window))", (
        "another worker busy at the back beside a bright window, tools and materials lying about",
        "offcuts near the lens and a colleague bent over a bench under a high shelf",
    )),
    (r"office|clinic|desk|library|staff room", (
        "a plant and a mug on the near desk, two coworkers chatting by a tall window",
        "colleagues busy further back, papers and mugs lying around, daylight across the desks",
    )),
    (r"market|bazaar|street", (
        "crates of vegetables in one near corner and a vendor weighing tomatoes under patched canvas",
        "people walking past seen from behind, a striped awning and a cat on a chair",
    )),
    (r"sea|seaside|seafront|seashore|beach|ferry|promenade|harbou?r|shore|boat", (
        "a few small gulls far out over the water, two adults seen from behind at the railing and choppy water beyond",
        "a few adults strolling far off, wind lifting hair and collars, boats bobbing",
    )),
    (r"park|grass|garden|picnic|forest", (
        "a thermos and paper cups on a checked blanket, adults sitting further back in dappled light",
        "thin smoke from a grill, a folding table and someone walking between the trees",
    )),
    (r"balcony", ("a few dry leaves on the floor tiles and a folded cloth on the stool",)),
    (r"kitchen|living|home|dinner|table", (
        "a half-drunk tea glass on the side table and a pair of slippers by the rug",
        "two used tea glasses and an open book on the low table",
    )),
)
_YASAM_GENEL = ("a few adults going about their day further back, turned away from the camera",)

_YALNIZ = re.compile(r"\b(?:tek basina|yalniz basina|tek kisi(?:lik)?|yaninda kimse)\b")
_TURLER = (
    ("is", r"\b(?:is arkadas|meslektas|ekibiyle|ekip arkadas)"),
    ("aile", r"\b(?:ailesi|aile(?:siyle| ile)|annesi|babasi|anne babasi|akrabalari|kuzeni)"),
    ("es", r"\b(?:esiyle|esi ile|sevgilisi|nisanlisi|kocasi|karisi)"),
    ("arkadas", r"\b(?:arkadas|dostlari|dostuyla|kardesi|ablasi|abisi|kalabalik|grup(?:ca|la)?\b)"),
)


def _sec(havuz, *anahtar):
    return havuz[zlib.crc32("|".join(map(str, anahtar)).encode()) % len(havuz)]


# Fotoğrafı çeken kişi karede değildir.
_CEKEN = re.compile(
    r"\b(?:arkadas|dost|anne|baba|kardes|meslektas|abla|abi|ortag|sevgili|nisanli|koca|kari|garson|biri|es(?=i|im|in))\w*"
    r"(?: (?:onun|onu|beni|bunu|bizi|habersiz\w*|gizlice|fark|ettirmeden|fotograf\w*|bir|kare\w*)){0,3} cek(?:mis|tig|iyor|sin|ti\b|er\b)\w*"
)


def istek(metin):
    """('yalniz', 0), (tür, sayı) ya da kullanıcı bir şey demediyse None."""
    duz = _CEKEN.sub(" ", rakamla(sade(metin)))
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
    duz = _CEKEN.sub(" ", rakamla(sade(metin)))
    return [tur for tur, iz in _TURLER if re.search(iz, duz)]


def dagit(metin, kareler, niyet):
    """Her kareye yanındakileri yazar; yeni kişinin ilk karesi kimlik portresidir ve tek kalır."""
    istenen, turler = istek(metin), _turler(metin)
    sayili = re.search(r"\b[1-9] (?:kiz |erkek |yakin )?(?:is )?(?:arkadas|dost|kisi|meslektas)", rakamla(sade(metin)))
    yeni = []
    for sira, kare in enumerate(kareler):
        # tek karede istenen arkadaş, kimlik portresi diye silinmez
        portre = niyet == "yeni_kisi" and sira == 0 and (len(kareler) > 1 or not istenen)
        if portre or (istenen and istenen[0] == "yalniz"):
            eslik = ""
        elif istenen:
            sirasi = max(0, sira - (niyet == "yeni_kisi"))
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


def _sakalli(kisi):
    return any(s in kisi for s in _SAKALLI)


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
        sakal_var = any(s in asil_gorunum.lower() for s in ("beard", "goatee", "stubble")) or any(_sakalli(x[0]) for x in kisiler)
        uygun = [k for k in havuz if k not in {x[0] for x in kisiler} and not any(s in k for s in ayni_sac)
                 and not (sakal_var and _sakalli(k))] or list(havuz)
        kalan = [g for g in giysiler if g.split()[-1] not in {x[1].split()[-1] for x in kisiler}] or giysiler
        kisiler.append((_sec(uygun, anahtar, sira, n), _sec(kalan, anahtar, sira, n, "giysi")))
    ekler = []
    for n, (kisi, giysi) in enumerate(kisiler):
        yas = "" if kisi.startswith("an older") else f" {_sec(_YASLAR, anahtar, sira, n, 'yas')}"
        ekler.append(f"{kisi}{yas}, in {giysi}")
    return ekler


def _gecer(iz, sahne):
    return re.search(rf"(?i)\b(?:{iz})(?:e?s)?\b", sahne or "")


KATILIM = {
    1: "A candid moment shared by two people: {asil}. Beside, {a}, joining in and turned toward the main person",
    2: "A candid moment shared by three people: {asil}. {a} and {b} are joining in, turned toward the main person",
    3: "A candid moment shared by four people: {asil}. {a}, {b} and {c} are joining in, turned toward the main person",
}


def etkilesim(kac, sahne, anahtar, sira, selfie=False):
    """(diziliş, asıl kişinin ifadesi, poz mu)"""
    if selfie:
        return SELFIE[kac], _GULUS, True
    if zlib.crc32(f"{anahtar}|{sira}|tur".encode()) % 2:
        havuz = next(h for iz, h in _IS if not iz or _gecer(iz, sahne))
        return *_sec(havuz[kac], anahtar, sira), False
    return *_sec(_POZ[kac], anahtar, sira), True


def tek_ifade(anahtar, sira):
    return _sec(TEK_IFADELER, anahtar, sira, "ifade")


_GENC_YERI = re.compile(r"(?i)\b(?:school\w*|class\s?room\w*|students?|pupils?|university|campus|kindergarten|playground|lecture)\b")
YETISKIN_YERI = "a small quiet room with a window, a kettle and mugs on a shelf"
TEK_MESLEKTAS = "one grey-haired older colleague reading a paper further back"


# Öne giren bir şey ve farklı ifadeler kareyi dizilmiş olmaktan çıkarır.
_ONDE = (
    "a shoulder of someone seen from behind crosses one corner of the frame",
    "the edge of a table with glasses crosses the foreground",
    "a chair back with a hanging bag cuts into one corner of the frame",
    "",
)
BAKIS_NOKTASI = "Taken by someone standing a few steps away, the camera a little above eye level and at an angle."


def onde(anahtar, sira, sahne="", insanli=True):
    mobilyali = _gecer(r"caf[eé]|tea|coffee|restaurant|kitchen|living room|home|office|dining|table", sahne)
    secilen = _sec(_ONDE if mobilyali else (_ONDE[0], ""), anahtar, sira, "onde")
    return "" if secilen == _ONDE[0] and not insanli else secilen


def yetiskin_mekani(sahne):
    """Okul gibi yerlerde arka plana genç yüzler çiziliyor; yerine yetişkinlerin odası yazılır."""
    return YETISKIN_YERI if _GENC_YERI.search(sahne or "") else sahne


def yetiskin_hareketi(hareket):
    return "" if _GENC_YERI.search(hareket or "") else hareket


def yasam(sahne, anahtar="", sira=0):
    if sahne == YETISKIN_YERI:
        return TEK_MESLEKTAS
    if sahne.startswith("a quiet "):
        return ""
    for iz, havuz in _YASAM:
        if _gecer(iz, sahne):
            return _sec(havuz, anahtar, sira)
    return _YASAM_GENEL[0]
