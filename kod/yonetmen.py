import re
import zlib

BAKISLAR = (
    "looking off to one side with a small half smile",
    "laughing with creased eyes at something said just out of frame",
    "looking down at what the hands are doing, concentrating",
    "facing the camera with a relaxed, slightly tired face",
    "mid-sentence, talking to someone across from them",
    "caught just looking up, eyebrows slightly raised",
    "giving the camera a quick unposed grin",
    "gazing away, lost in thought",
)
KADRAJLAR = (
    "snapped by a friend from across a table, the person left of centre, part of the table in the near foreground",
    "shot from a few steps away with too much room above the head and a slightly tilted horizon",
    "close and a little crooked, the arm cut off by the edge of the frame",
    "taken past another adult's blurred shoulder in the foreground",
    "waist-up, the camera held a bit low, the person near the right third",
    "taken from the side while the person is busy, not centred",
)
ISIKLAR = (
    "flat overcast daylight with muted colours",
    "dim warm ceiling bulbs with an orange cast and soft shadows",
    "harsh direct phone flash, bright face, darker background and a hard shadow behind",
    "grey window light from one side, the other side of the face in shadow",
    "dull late afternoon light, slightly underexposed",
    "mixed shop lighting, a little greenish, with a blown-out window",
)
CEVRELER = (
    "other adults further back going about their own business",
    "the place looks lived-in and a little untidy",
    "a few passers-by in the distance, slightly blurred",
    "nothing in the place has been tidied or arranged for the picture",
    "the background is ordinary and a bit busy",
)
KAPANIS = (
    "It looks like an ordinary picture somebody took without warning on a mid-range phone: "
    "nothing staged, imperfect framing, natural muted colours"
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
