"""Çekim yönetmeni: önce kare türü seçilir; bakış ve ağız onunla birlikte gelir. Dayanak: arastirma/tur5-cekim."""

import re
import zlib

# tür: (objektife bakanlar, başka yere bakanlar). Başka yere bakanlarda "camera" ve "lens" geçmez:
# model adı geçen şeye baktırıyor.
BAKIS = {
    "kimlik": (("face turned very slightly to one side, eyes on the lens", "head tipped a little, eyes on the lens",
                "chin a little down, eyes raised to the lens"), ()),
    "selfie": (("head tilted, eyes on the lens", "chin slightly down, eyes raised to the lens",
                "face turned a little to the left, eyes back on the lens", "face turned a little to the right, eyes back on the lens"),
               ("head turned aside, face in three-quarter view, looking at the view beside them",)),
    "portre": (("face in three-quarter view, eyes back on the lens", "head tipped to one side, looking into the camera",
                "looking back into the camera over one shoulder"),
               ("head turned to the left, looking at something off to that side",
                "looking down at something held in one hand, eyelids lowered")),
    "poz": ((*("head level, facing the camera squarely, eyes on the lens",) * 2, "head tipped to one side, looking into the camera",
             "chin slightly down, eyes raised into the camera"),
            ("head turned to the right, watching something far off on that side",
             "chin lowered, looking down at the ground just ahead")),
    "is": (("head still bent over the work, eyes lifted to the camera",),
           ("head bowed, eyes down on what the hands are doing", "face tipped down to the work, eyelids lowered",
            "looking closely at what the hands are holding")),
    "yuruyus": (("face turned over the shoulder, glancing into the camera",),
                ("looking ahead along the way, face in three-quarter view", "head turned to look at something alongside",
                 "eyes down on the path just ahead")),
    "oturma": (("looking up into the camera from the seat",),
               ("head turned to the side, looking across the room", "looking down into the glass held in both hands",
                "face in profile, looking out to one side")),
}
LENS_ORANI = {"kimlik": 100, "selfie": 85, "portre": 75, "poz": 70, "is": 15, "yuruyus": 35, "oturma": 35}
IFADELER = (
    *("a relaxed neutral face with closed lips",) * 3, "lips slightly apart, face at rest", "a relaxed face at rest, lips together, eyes open as usual",
    *("a faint smile on one side of the mouth",) * 2, *("a small closed-mouth smile, eyes open as usual",) * 2,
    *("an easy smile with the upper teeth just showing",) * 2,
)
# sahip ilk portrede hafif sıcak ifade istedi; bu portre yüz aktarımının da kaynağı
SICAK_IFADELER = (
    "a faint smile on one side of the mouth", "a small closed-mouth smile, eyes open as usual",
    "an easy smile with the upper teeth just showing",
)
IS_IFADELERI = ("lips lightly pressed in concentration", "a relaxed neutral face with closed lips",
                *("lips slightly apart, face at rest",) * 2)
_IS_IZI = re.compile(
    r"(?i)\b(?:tying|tie[sd]?|arrang\w*|knot\w*|pour\w*|stir\w*|water(?:ing|s)|peel\w*|wash\w*|fold\w*|wrap\w*|sort\w*|paint\w*"
    r"|knead\w*|read\w*|writ\w*|draw\w*|sew\w*|stitch\w*|thread\w*|mend\w*|repair\w*|fix\w*|cut\w*|cook\w*|chop\w*|measur\w*|typ\w*|scroll\w*)\b"
)
_YURUME_IZI = re.compile(r"(?i)\b(?:walk\w*|stroll\w*|crossing|climbing)\b")
_OTURMA_IZI = re.compile(r"(?i)\b(?:sit\w*|seated)\b")


POZ_IFADELERI = (
    *("a relaxed neutral face with closed lips",) * 4, *("an easy smile with the upper teeth just showing",) * 4,
    *("a small closed-mouth smile, eyes open as usual",) * 2,
)


def _sayi(*anahtar):
    return zlib.crc32("|".join(map(str, anahtar)).encode())


def tur(hareket, kadraj, yakin, kimlik=False):
    """Ham eylemden okunur; duruş dolgusu eklenmeden önceki hal."""
    if kimlik:
        return "kimlik"
    if "selfie" in kadraj:
        return "selfie"
    if _IS_IZI.search(hareket):
        return "is"
    if _YURUME_IZI.search(hareket):
        return "yuruyus"
    if _OTURMA_IZI.search(hareket):
        return "oturma"
    return "portre" if yakin else "poz"


def sec(kare_turu, anahtar, sira):
    """(bakış, ağız, objektife bakıyor mu)"""
    k = _sayi(anahtar, sira, "bakis")
    lens, diger = BAKIS[kare_turu]
    objektif = not diger or k % 100 < LENS_ORANI[kare_turu]
    havuz = lens if objektif else diger
    ifadeler = {"is": IS_IFADELERI, "poz": POZ_IFADELERI}.get(kare_turu, IFADELER)
    return havuz[(k // 100) % len(havuz)], ifadeler[_sayi(anahtar, sira, "agiz") % len(ifadeler)], objektif


def kimlik_ifadesi(anahtar):
    """Kimlik portresi objektife bakar; ağız ve baş kişiden kişiye değişir."""
    bakis = sec("kimlik", anahtar, 0)[0]
    return f"{bakis}, {SICAK_IFADELER[_sayi(anahtar, 'kimlik') % len(SICAK_IFADELER)]}"
