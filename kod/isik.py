"""Sahneye, saate ve havaya göre fiziksel olarak tutarlı ışık cümlesi. Dayanak: arastirma/tur4-isik."""

import re
import zlib

GECE = re.compile(r"\b(night|evening|dusk|midnight)\b", re.IGNORECASE)
KAPALI = re.compile(r"\b(overcast|cloudy|rain|rainy|fog|foggy|snow|snowy)\b", re.IGNORECASE)
DIS = re.compile(r"\b(balcony|pavement|street|garden|park|beach|stall|market|square|terrace|ferry|seaside|outside|yard)\b", re.IGNORECASE)
IC = re.compile(r"\b(office|kitchen|room|home|shop|cafe|café|restaurant|workshop|garage|library|clinic|table|bathroom|bedroom|hallway|corridor|stairwell|lobby|elevator|gym|classroom|hospital|salon|barbershop|barber|museum|bar|pub|bakery|store|studio|mall|couch|sofa)\b", re.IGNORECASE)

GUNES = ("A low warm sun shines from the {a}: each face is bright on the {a} side, the nose throws a sharp-edged shadow "
         "onto the other cheek, the chin shades the neck, and the shaded side stays easy to see.")
YERLER = (
    (r"balcony", "The white wall and the buildings across are sunlit from the same side and the railing throws striped shadows."),
    (r"stall|market", "The stall stands on the sunny side of the street and every bucket throws its shadow onto the pale pavement."),
    (r"tea garden|terrace", "Table tops are bright, glasses and chair legs throw thin clear shadows, and light from the pale tables lifts the undersides of the chins."),
    (r"street|pavement|shop|square", "The walls and paving behind are lit from the same side, crossed by the shadows of posts and passers-by."),
    (r"park|garden|yard", "The open grass is bright and the tree trunks are lit on one side."),
    (r"beach|seaside", "Pale sand throws light back up into the shadows and the horizon is bright."),
    (r"ferry", "The pale deck throws light back into the shadows and the water behind glitters."),
)
BULUTLU = ("The sky is an even white and soft light falls from above: the tops of heads and shoulders are a little brighter, "
           "there is gentle shade around the eyes and under the chins, and a darker line sits where things touch the ground.")
PENCERE = ("Daylight from a window at the far {a} of the view lights the near cheek and sleeve, the other cheek is a shade darker, "
           "and the far side of the room is a little dimmer with every thing there easy to see.")
AKSAM_IC = ("A warm ceiling bulb above and a little to one side lights foreheads, noses and cheekbones, with soft shade under the "
            "chins and shiny spots on foreheads, and the window behind shows the night outside with a few lit windows across the street.")
AKSAM_DIS = ("A lit shop window at the {a} lights one side of each face and both eyes, and orange street lamps make pools of light "
             "on the pavement further back.")


ARAC = re.compile(r"\b(inside (?:a|the) (?:car|bus|train)|in (?:a|the) (?:car|bus|train)|driver's seat|passenger seat|car seat)\b", re.IGNORECASE)
ARAC_GUNDUZ = ("Daylight comes in through the side window on the {a}, lighting that side of the face, "
               "while the other side is a shade darker under the roof of the vehicle.")


def cumle(sahne, isik="", yan="left"):
    """İç mekânda güneşten söz edilmez; dış mekân sözcükleri iç mekân sözcüklerinden önce gelir."""
    metin = f"{sahne} {isik}"
    dis = bool(DIS.search(metin)) or not IC.search(metin)
    if GECE.search(metin):
        return (AKSAM_DIS if dis else AKSAM_IC).format(a=yan)
    if ARAC.search(metin):
        return ARAC_GUNDUZ.format(a=yan)
    if not dis:
        return PENCERE.format(a=yan)
    if KAPALI.search(metin):
        return BULUTLU
    yer = next((c for kalip, c in YERLER if re.search(kalip, sahne, re.IGNORECASE)), "")
    return f"{GUNES.format(a=yan)} {yer}".strip()


OZEL = re.compile(r"\b(lamp|lamps|candle|candles|neon|flash|from the front)\b", re.IGNORECASE)


def ekle(istem, sahne, isik="", anahtar=""):
    """İstenen özel ışık (lamba, mum, neon, flaş) üstüne gündüz güneşi yazılmaz."""
    metin = f"{sahne} {isik}"
    if OZEL.search(istem) and not (GECE.search(metin) or KAPALI.search(metin)):
        return istem
    yan = ("left", "right")[zlib.crc32(str(anahtar).encode()) % 2]
    return f"{istem} {cumle(sahne, isik, yan)}"
