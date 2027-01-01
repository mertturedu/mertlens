import re
import zlib

KIYAFETLER = (
    "a plain grey sweatshirt", "a creased light blue shirt", "a dark green zip jacket", "a plain white t-shirt",
    "a brown knitted sweater", "a navy fleece", "a checked flannel shirt", "a beige cardigan over a plain top",
)  # fmt: skip


def kiyafet_sec(anahtar, sira):
    """Plan kıyafet yazmadıysa referanstaki giysi her kareye kopyalanmasın."""
    return KIYAFETLER[(zlib.crc32(str(anahtar).encode()) + sira) % len(KIYAFETLER)]


# Poz verilmemiş anlar: ağırlık bir yanda, gövde hafif dönük, ellerin tek bir işi var.
AYAKTA = (
    "standing on one leg more than the other, one hand in a trouser pocket, shoulders turned slightly away",
    "leaning one shoulder against something beside them, arms loosely folded",
    "standing side-on and turning the head back over the shoulder",
    "hips shifted to one side, one hand scratching the back of the neck",
    "both thumbs hooked in the pockets, leaning back a little on the heels",
    "one shoulder against the wall, the other shoulder dropped, head tipped slightly toward the wall",
    "both hands resting behind on a railing, hips against it, head turned partly to one side",
    "one thumb hooked under a bag strap, pulling that shoulder a little higher",
    "holding a paper cup in one hand at waist height",
    "holding a bag by its handles in front of them",
)
OTURAN = (
    "sitting sideways on the seat, one arm resting along the backrest",
    "turned in the seat to look back over one shoulder",
    "slouched back comfortably, one hand resting in the lap, the other arm stretched to the side",
    "sunk back into the seat, chin slightly lowered, hands loosely linked low on the stomach",
    "turning from a conversation toward the camera, one forearm still on the table",
)
# Yüzü kapatan ya da küçülten duruşlar kimlik portresinde kullanılmaz.
AYAKTA_SAHNE = ("caught mid-step while walking, one arm swinging", "pushing a strand of hair off the forehead, one knee relaxed")
OTURAN_SAHNE = (
    "sitting sideways, one elbow propped up and the chin resting on that hand",
    "leaning forward with both forearms on the knees, head tilted a little",
)
MESAFELER = (
    "knees-up from a few steps away",
    "waist-up, a little off centre",
    "from a few steps away, the person left of centre",
    "full length from a few steps back, the person in the middle",
)
YARIM_AN = "caught in the middle of it, leaning a little to one side"
BOYDAN = "full length from a few steps back, the whole body and both feet in the picture"
_BOY_ISTER = re.compile(r"(?i)\b(?:walk\w*|stroll\w*|run\w*|jump\w*|danc\w*|climb\w*|stairs?|squat\w*|crouch\w*|kneel\w*|bicycle|bike)\b")

_OTURMA_YERI = re.compile(r"\b(?:sit\w*|seated|chair|sofa|couch|bench|table|desk|caf[eé]|office|kitchen|living room)\b", re.I)
_DURAGAN = re.compile(
    r"^(?:(?:standing|sitting|seated|posing)(?: (?:still|upright|straight|(?:at|on|in|by|near|beside|next to|in front of) [\w\s'-]+))?"
    r"|(?:with )?(?:both )?(?:(?:her|his|their) )?(?:hands?|arms?) (?:are )?(?:clasped|folded|crossed|resting|relaxed|by|at|in)\b[\w\s'-]*"
    r"|smil\w*(?: [\w\s]+)?|look\w* [\w\s]+)$",
    re.I,
)


def duragan(hareket):
    metin = re.sub(r"(?i)^the person(?: is)? ", "", str(hareket or "")).strip(" .")
    return all(_DURAGAN.match(p.strip(" .")) for p in re.split(r",|\band\b", metin) if p.strip(" ."))


def durus(hareket, sahne, anahtar, sira, portre):
    """Durağan hareketi poz verilmemiş bir duruşla değiştirir, iş yapılan kareye yarım kalmış an ekler."""
    metin = re.sub(r"(?i)^the person(?: is)? ", "", str(hareket or "")).strip(" .")
    if not duragan(metin):
        return metin if portre else f"{metin}, {YARIM_AN}"
    oturuyor = bool(re.search(r"(?i)\b(?:sit\w*|seated)\b", metin)) or (not metin and bool(_OTURMA_YERI.search(sahne or "")))
    havuz = OTURAN if oturuyor else AYAKTA
    if not portre:
        havuz += OTURAN_SAHNE if oturuyor else AYAKTA_SAHNE
    return havuz[(zlib.crc32(str(anahtar).encode()) + sira) % len(havuz)]


def mesafe_sec(anahtar, sira, hareket=""):
    if _BOY_ISTER.search(hareket or ""):
        return BOYDAN
    return MESAFELER[(zlib.crc32(str(anahtar).encode()) // 7 + sira) % len(MESAFELER)]


BAKISLAR = (
    "eyes on the lens, lower lids slightly raised, one mouth corner lifted a little",
    "looking into the lens, upper lids relaxed and low, lips barely parted",
    "chin dipped, eyes looking up into the lens, eyebrows slightly raised",
    "head tilted slightly, eyes on the lens, one eyebrow higher, lips pressed to one side",
    "eyes narrowed against the daylight, looking at the lens, upper lip slightly raised",
    "mid-word, lips parted, eyes on someone just beside the camera",
    "listening, head leaning slightly left, eyes on a person just left of the camera",
    "face and eyes turned together toward the window, lids relaxed, lips slightly apart",
    "eyes just above the camera, brows faintly knitted, remembering something",
    "soft closed smile, lower lids creased upward, eyes on something just right of the camera",
    "small smile showing the edge of the upper teeth, eyes warmly narrowed at the lens",
    "tired eyes on the lens, lids heavy, mouth closed and slack",
)
# Kimlik portresinde iki göz açıkça görünür ve yüz öne yakındır.
PORTRE_BAKISLARI = tuple(BAKISLAR[i] for i in (0, 1, 2, 3, 5, 9, 10, 11))
_EYLEM_BAKISI = (
    (r"read\w*|book|page", "eyes lowered to the page, upper lids covering them halfway, lips slightly parted"),
    (r"needle|sew\w*|thread\w*|stitch\w*|repair\w*|mend\w*", "eyes narrowed on the work held close, brows drawn together, lips pursed"),
    (r"writ\w*|draw\w*|chart|file|notebook|paper\w*|measur\w*|cut\w*|cook\w*|chop\w*", "head bowed over the work, eyes down on the fingertips, lips pressed in concentration"),
    (r"sip\w*|drink\w*", "eyes lowered to the rim of the cup, lips pushed forward to blow across it"),
    (r"talk\w*|chat\w*|laugh\w*", "mid-word, lips parted, eyes on someone just beside the camera"),
)


def bakis_sec(hareket, anahtar, sira, portre):
    """Göz ve ağız yapılan işi izler; iş yoksa havuzdan sırayla."""
    if not portre:
        for iz, bakis in _EYLEM_BAKISI:
            if re.search(rf"(?i)\b(?:{iz})\b", hareket or ""):
                return bakis
    havuz = PORTRE_BAKISLARI if portre else BAKISLAR
    return havuz[(zlib.crc32(str(anahtar).encode()) // 3 + sira) % len(havuz)]


KADRAJLAR = (
    "snapped from a few steps away, the person left of centre",
    "shot from a few steps away with too much room above the head and a slightly tilted horizon",
    "close and a little crooked, the top of the head near the frame edge",
    "waist-up, the camera held a bit low, the person near the right third",
    "taken from the side while the person is busy, not centred",
    *("snapped straight on, the person roughly in the middle, the camera level",) * 3,
)
ISIKLAR = (
    "flat overcast daylight with muted colours",
    "dim warm ceiling bulbs with an orange cast and soft shadows",
    "harsh direct phone flash, bright face, darker background and a hard shadow behind",
    "grey window light from one side, the other side of the face in shadow",
    "soft late afternoon daylight from the front",
    "mixed shop lighting, a little greenish, with a blown-out window",
)
CEVRELER = (
    "the place looks lived-in and a little untidy",
    "everyday clutter on the surfaces around",
    "nothing in the place has been tidied or arranged for the picture",
    "the background is ordinary and a bit busy",
)
KAPANIS = (
    "The person is alone in the foreground. An ordinary snapshot from a mid-range phone, slightly imperfect framing, "
    "natural muted colours, natural skin texture with visible pores"
)


def yonlendir(anahtar, sira):
    """Aynı kişinin kareleri havuzlarda sırayla ilerler, böylece tekrar etmez."""
    kayma = zlib.crc32(str(anahtar).encode())
    havuzlar = {"bakis": BAKISLAR, "kadraj": KADRAJLAR, "isik": ISIKLAR, "cevre": CEVRELER}
    return {ad: havuz[(kayma // (n + 1) + sira) % len(havuz)] for n, (ad, havuz) in enumerate(havuzlar.items())}


_ISTENEN = re.compile(r"kamera|\bbak|g[uü]l(?:s[uü]n|[uü]ms|er|[uü]c)|\bpoz|selfie|ifade|\ba[gğ]la|somurt|ciddi|yakın|uzak|boydan", re.I)
_POZ = re.compile(r"\b(?:look\w*|camera|gaz\w+|smil\w+|grin\w*|posing|poses?|close[- ]?up|waist[- ]?up|full[- ]?body|portrait)\b", re.I)
_IFADE = re.compile(r"\b(?:look\w*|camera|gaz\w+|smil\w+|grin\w*|laugh\w*|eyes)\b", re.I)


def arindir(istek, hareket):
    """Kullanıcı istemediyse modelin eklediği bakış, gülümseme ve kadraj sözlerini atar."""
    if _ISTENEN.search(istek or ""):
        return hareket
    parcalar = re.split(r"(?<=[.!?;])\s+|,\s*|\s+and\s+(?=(?:is )?(?:look|smil|gaz))", str(hareket or ""))
    return ", ".join(p.strip(" .") for p in parcalar if p.strip(" .") and not _POZ.search(p))


def ifade_var(hareket):
    return bool(_IFADE.search(hareket or ""))


_MESAFE = re.compile(r"\b(?:close[- ]?up|waist[- ]?up|full[- ]?body|selfie|from (?:a )?distance)\b", re.I)


def mesafe_var(hareket):
    return bool(_MESAFE.search(hareket or ""))
