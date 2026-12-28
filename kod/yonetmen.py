import re
import zlib

KIYAFETLER = (
    "a plain grey sweatshirt", "a creased light blue shirt", "a dark green zip jacket", "a plain white t-shirt",
    "a brown knitted sweater", "a navy fleece", "a checked flannel shirt", "a beige cardigan over a plain top",
)  # fmt: skip


def kiyafet_sec(anahtar, sira):
    """Plan kıyafet yazmadıysa referanstaki giysi her kareye kopyalanmasın."""
    return KIYAFETLER[(zlib.crc32(str(anahtar).encode()) + sira) % len(KIYAFETLER)]


# Kullanıcının beğendiği kareler: yüz kadrajda küçük, gövde yan, eller işte, yumuşak gün ışığı.
ZEMIN_KADRAJLARI = (
    "waist-up from a few steps away, the person turned three quarters",
    "from a few steps away, the person seen from the side and glancing over",
    "waist-up, a little off centre, the body angled away from the camera",
)
ZEMIN_ISIKLARI = (
    "soft overcast daylight from one side", "flat daylight near a shop entrance or window", "soft late morning daylight",
)

BAKISLAR = (
    "looking off to one side with a small half smile",
    "a relaxed closed-mouth smile, eyes open",
    "looking down at what the hands are doing, concentrating",
    "facing the camera with a relaxed, slightly tired face",
    "mid-sentence, lips slightly parted, eyes on a point beside the camera",
    "caught just looking up, eyebrows slightly raised",
    "giving the camera a quick unposed grin",
    "gazing away, lost in thought",
)
KADRAJLAR = (
    "snapped from a few steps away, the person left of centre",
    "shot from a few steps away with too much room above the head and a slightly tilted horizon",
    "close and a little crooked, the top of the head near the frame edge",
    "waist-up, the camera held a bit low, the person near the right third",
    "taken from the side while the person is busy, not centred",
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
