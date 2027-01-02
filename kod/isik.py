"""Hava, saat ve mekâna göre ışık ve gölge; her kare aynı güneşi almaz. Dayanak: arastirma/tur6-gorunum/01 ve 02."""

import random
import re
import zlib

GECE = re.compile(r"\b(night|evening|dusk|midnight|blue hour)\b", re.IGNORECASE)
DIS = re.compile(r"\b(balcony|pavement|street|garden|park|beach|stall|market|square|terrace|ferry|seaside|outside|yard)\b", re.IGNORECASE)
IC = re.compile(r"\b(office|kitchen|room|home|shop|bookshop|bookstore|cafe|café|restaurant|workshop|garage|library|clinic|table|bathroom|bedroom|hallway|corridor|stairwell|lobby|elevator|gym|classroom|hospital|salon|barbershop|barber|museum|bar|pub|bakery|store|studio|mall|couch|sofa)\b", re.IGNORECASE)
ARAC = re.compile(r"\b(inside (?:a|the) (?:car|bus|train)|in (?:a|the) (?:car|bus|train)|driver's seat|passenger seat|car seat)\b", re.IGNORECASE)

# ad: (gök, gölge, ılık, sıcak, soğuk giysi ağırlığı)
HAVA = {
    "gunes_alcak": ("The sky is clear pale blue and the sun is low off to one side.",
                    "One side of each face is bright and the other shaded, the nose lays a short sharp shadow on the cheek, the chin darkens the neck, and every shadow in the picture leans the same way, long and sharp-edged.", 20, 20, 22),
    "gunes_tepe": ("The sky is deep blue and the summer sun is almost overhead.",
                   "Foreheads, noses and shoulders are very bright, the eyes are a little narrowed under shaded brows, a dark patch lies under each chin and short black shadows sit close under everything.", 0, 10, 0),
    "ince_bulut": ("A thin white veil of cloud covers a pale sky.",
                   "One side of each face is a little brighter than the other, and faint shadows with blurred edges lie on the ground beside people and things.", 14, 14, 12),
    "parcali": ("The sky is blue with big white heaped clouds.",
                "The sun is out between them, one side of each face is bright, shadows are clear on the ground, and further back one stretch lies in cloud shadow while another is sunlit.", 8, 10, 6),
    "kapali": ("The whole sky is one flat white-grey cloud.",
               "Foreheads and the tops of shoulders are a touch brighter, both cheeks are equally lit, there is shade under the chins and the ground is one even grey.", 24, 12, 34),
    "acik_golge": ("It is a sunny day and they are on the shaded side.",
                   "Their faces and clothes are in even shade with a darker patch under the chin, while the ground and walls a few steps behind are in full sun and much brighter, divided by a straight shadow edge.", 20, 24, 14),
    "benek": ("Sunlight comes through the leaves overhead.",
              "A few round patches of light, coin-sized to palm-sized, lie on one shoulder, the hair and the ground, and the rest is in leafy shade.", 5, 5, 2),
    "ters": ("The sun is low behind them.",
             "A bright rim runs along the hair and one shoulder, the face is in its own even shade, and the shadows on the ground stretch toward the front of the picture.", 5, 5, 4),
    "islak": ("The rain has just stopped and the sky is grey with a few brighter gaps.",
              "The ground is dark and shiny, shallow puddles mirror legs and shop fronts upside down, drops hang from edges and rails, and a passer-by holds a folded umbrella.", 4, 0, 10),
    "yagmur": ("It is raining under a dull grey sky.",
               "An open umbrella is held over them, the ground is dark and full of reflections, small dark drops spot the shoulders of their clothes, and passers-by hurry with hoods up.", 0, 0, 0),
    "kar": ("The sky is white and snow lies on the ground, car roofs and ledges, trodden into grey slush where people walk.",
            "The snow throws light up under the chins and a few flakes sit on their hair and shoulders.", 0, 0, 0),
    "mavi_saat": ("Just after sunset the sky is deep blue with a last orange band low down.",
                  "Lit shop windows and street lamps spill warm light on one side of each face, and the other side is cool and blue.", 0, 0, 0),
    "gece": ("The sky is black.",
             "A lit shop window beside them lights one side of each face and an orange street lamp rims the hair, with pools of light along the ground and two or three faint shadows fanning from the feet of people further back.", 0, 0, 0),
}
TEMASSIZ = {"ters", "gece", "mavi_saat", "kar"}
GUNESLI = {"gunes_alcak", "gunes_tepe", "parcali"}
DUZ = {"kapali", "acik_golge", "ince_bulut"}

# (mekân, güneşli, düz, ıslak, gölgenin oturduğu şey)
YERLER = (
    (r"balcony", "The railing bars lay slanted stripes of shadow across the floor tiles and the wall.",
     "The floor tiles are evenly grey, darker under the chair and the flower pots.", "Drops line the railing and the floor tiles are dark and shiny.", "chair leg and flower pot"),
    (r"stall|market", "Awnings split the lane into a sunlit strip and a shaded strip with a straight edge on the stones.",
     "Under the awnings it is darker than in the middle of the lane.", "Water drips from the awning edges into small puddles by the crates.", "shoe and crate"),
    (r"tea garden|terrace", "Table legs, chairs and people throw clear dark shadows on the ground.",
     "The table tops reflect the pale sky and it is darker under each table.", "The table tops are beaded with water and the empty chairs are tipped against them.", "glass, saucer and chair leg"),
    (r"beach|seaside|ferry|shore|harbour", "The sea glitters in a bright band and the railing posts throw thin shadows across the paving.",
     "Sea and sky are two bands of grey and the far shore is pale.", "The promenade stones shine and reflect the grey sky.", "shoe and railing post"),
    (r"park|garden|yard", "Tree trunks are lit on one side and lay dark bars across the grass and the path.",
     "The grass is evenly green and darker right under the trees and benches.", "The path has puddles with fallen leaves stuck around them.", "shoe and bench leg"),
    (r"street|pavement|shop|square", "Posts, signs and passers-by throw their shadows across the paving and up the walls.",
     "Shop doorways are darker than the street, with a dark line where walls meet the paving.", "The wet paving mirrors the shop signs.", "shoe and post"),
)
AGAC = re.compile(r"(?i)\b(park|garden|yard|tree|trees|orchard|terrace)\b")
TEMAS = "A thin dark line of shade sits right under every {}."
RUZGAR = "A breeze blows a few strands of hair across the face, lifts loose fabric and leans awning edges and flags the same way."

ODA_ISIGI = {
    "pencere_yan": "The only strong light is a window at the {a} edge of the picture, its glass blown out to pure white: the cheek facing it is bright, the other cheek is clearly shaded, a shadow lies under the chin and the far side of the room is dimmer.",
    "pencere_arka": "A large window right behind them is blown out to pure white, the faces are duller and dimmer than the window, thin bright rims run along the hair and shoulders, and the corners of the room look greyish.",
    "pencere_karsi": "Daylight from a window on the viewer's side lands straight on the face, bright on forehead, nose and both cheeks with a small shadow under the chin, while the room behind falls off and is clearly dimmer.",
    "bulut_oda": "Dull grey daylight from one small window barely reaches into the room: the face is evenly lit and a little flat, the eye sockets and the neck under the chin are softly shaded, and the floor and corners are dim.",
    "gunes_lekesi": "A patch of hard sunlight from the window falls across the table and one shoulder, pure white where it lands, the face stays in softer room shade, and cups and bottles throw short sharp shadows.",
    "tavan_gunduz": "It is daytime with the ceiling lamp also on: warm yellow light from above on the hair and forehead, pale bluish window light on one side of the face, the two colours plainly different.",
    "floresan": "Bare fluorescent tubes on the ceiling light the room from straight above with a slight green tint: the skin of the face is dry and matte, shade in the eye sockets and under the chin, a clear shadow under the table, flat pale walls.",
    "acik_kapi": "Daylight from the open door at the {a} hits one side of the face strongly, the doorway itself is pure white, the other side is shaded, and deeper inside one bare bulb glows over a dimmer workbench.",
    "vitrin_gunduz": "Daylight through the front window lights the faces from the {a}, the glass and the street outside are washed out white, and the shelves further back sit in dimmer ceiling light.",
    "arac_gunduz": "Daylight pours through the side windows, which are blown out white, one side of each face is bright and the other shaded, and the seats and ceiling between the windows are clearly dimmer.",
    "arac_gece": "Long ceiling light strips give cold greenish light from straight above, faces look a little pale with shade under the eyes and chin, and the windows are black with reflections of the lamps.",
    "ampul": "One bare warm bulb high above, glowing pure white, lights the top of the head, forehead and nose, the eyes sit in shade under the brows, a deep shadow lies under the chin and the far corners of the room are dim.",
    "sarkit": "A low hanging lamp just over the table is the brightest thing in the picture: the tablecloth and hands are bright warm yellow, faces are lit from above, and the walls fall off to a dim brown.",
    "masa_lambasi": "A table lamp with a glowing shade at the {a} lights one cheek and one hand warm orange, the other side of the face falls into soft shadow, and a round pool of light fades out on the wall behind.",
    "tavan_gece": "A plain white ceiling lamp gives cool light from above: the skin of the face is dry and matte, soft shade under the eyes and chin, flat pale walls with a shadow along the floor, and the window shows the night outside.",
    "karisik": "The window glows deep blue with dusk and gives one side of the face a cold edge, while a warm lamp on the other side turns that cheek orange, the two colours plainly different.",
    "flas": "A harsh direct flash lights the face flat and bright, the skin stays dry and matte, a thin hard shadow lies right behind the head and shoulders, and everything a few steps back is much dimmer.",
    "sicak_ampuller": "Several small warm hanging bulbs, each glowing pure white, make separate pools of light: the nearest one catches the hair and one side of the face, and the tables between the pools are much dimmer.",
}
ODALAR = (
    ("kitchen", r"\bkitchen\b"),
    ("yatak", r"\bbedroom\b"),
    ("ofis", r"\boffice\b|\bclinic\b|\bhospital\b"),
    ("kafe", r"\bcaf[eé]\b|\bcoffee\b"),
    ("lokanta", r"\brestaurant\b|\bbar\b|\bpub\b|\bdiner\b"),
    ("atolye", r"\bworkshop\b|\bgarage\b"),
    ("sinif", r"\bclassroom\b|\blibrary\b|\bmuseum\b|\bgym\b"),
    ("dukkan", r"\bshop\b|\bstore\b|\bbakery\b|\bbarber\w*|\bsalon\b|\bmarket\b|\bmall\b"),
    ("arac", r"\bbus\b|\btrain\b|\bmetro\b|\btram\b|\bferry\b"),
)
ODA_AGIRLIK = {
    "salon": ({"pencere_yan": 30, "pencere_karsi": 20, "bulut_oda": 20, "pencere_arka": 15, "tavan_gunduz": 10, "gunes_lekesi": 5},
              {"flas": 30, "masa_lambasi": 25, "ampul": 20, "tavan_gece": 20, "karisik": 5}),
    "kitchen": ({"pencere_yan": 30, "bulut_oda": 20, "pencere_karsi": 15, "tavan_gunduz": 15, "pencere_arka": 15, "gunes_lekesi": 5},
                {"tavan_gece": 50, "flas": 25, "ampul": 20, "karisik": 5}),
    "yatak": ({"pencere_karsi": 30, "pencere_yan": 30, "bulut_oda": 25, "pencere_arka": 15},
              {"masa_lambasi": 35, "flas": 30, "ampul": 30, "karisik": 5}),
    "ofis": ({"floresan": 30, "pencere_yan": 25, "pencere_karsi": 20, "tavan_gunduz": 15, "pencere_arka": 10},
             {"floresan": 50, "tavan_gece": 25, "flas": 15, "masa_lambasi": 10}),
    "kafe": ({"vitrin_gunduz": 30, "pencere_yan": 25, "pencere_arka": 20, "tavan_gunduz": 15, "bulut_oda": 10},
             {"sicak_ampuller": 50, "flas": 20, "sarkit": 15, "karisik": 15}),
    "lokanta": ({"vitrin_gunduz": 30, "pencere_yan": 30, "tavan_gunduz": 25, "pencere_karsi": 15},
                {"flas": 40, "sarkit": 25, "sicak_ampuller": 15, "tavan_gece": 15, "floresan": 5}),
    "dukkan": ({"floresan": 35, "vitrin_gunduz": 30, "acik_kapi": 20, "tavan_gunduz": 15},
               {"floresan": 50, "tavan_gece": 30, "flas": 10, "ampul": 10}),
    "atolye": ({"acik_kapi": 50, "floresan": 25, "pencere_yan": 25}, {"ampul": 50, "floresan": 35, "flas": 15}),
    "sinif": ({"floresan": 40, "pencere_yan": 40, "pencere_arka": 20}, {"floresan": 80, "flas": 20}),
    "arac": ({"arac_gunduz": 100}, {"arac_gece": 80, "flas": 20}),
}

# gerçek iç mekân karelerinde duvar boş, ön plan açık değil
YASANMIS = {
    "salon": "The room is lived in: crowded shelves and framed pictures on the wall, a charger cable, a folded blanket, and a glass cut off by the bottom edge of the picture.",
    "kitchen": "The kitchen is in everyday use: a crowded counter, a tea towel over a handle, mismatched jars, a plastic bag, and a mug cut off by the bottom edge of the picture.",
    "yatak": "The room is lived in: clothes over a chair, an open wardrobe, cables and small bottles on the bedside table.",
    "ofis": "The office is in everyday use: stacked folders, sticky notes, a wall calendar, tangled cables, a coat over a chair and a water bottle cut off by the bottom edge of the picture.",
    "kafe": "The place is busy and ordinary: used glasses and napkins, mismatched chairs, and another table's edge cutting into the bottom of the picture.",
    "lokanta": "The place is busy and ordinary: a water bottle, a bread basket and crumpled napkins in front, and someone's sleeve cut off by the edge of the picture.",
    "dukkan": "The shop is crowded: packed shelves, boxes on the floor and handwritten price cards.",
    "atolye": "The workshop is crowded: tools lying about, boxes, rags and a tangle of cables.",
}


def oda_adi(sahne):
    return next((a for a, iz in ODALAR if re.search(iz, sahne, re.IGNORECASE)), "salon")


# kullanıcının sözü her zaman havuzdan önce gelir
ISTEK_DIS = (
    (r"after (?:the )?rain|wet (?:ground|street|pavement|road)", "islak"), (r"\brain", "yagmur"), (r"\bsnow", "kar"), (r"\bnight\b|midnight", "gece"),
    (r"evening|dusk|blue hour", "aksam"), (r"partly", "parcali"), (r"overcast|cloud", "kapali"), (r"\bfog|\bmist|\bhaz[ey]", "ince_bulut"),
    (r"\bnoon|midday", "gunes_tepe"), (r"sunset|golden|backlit", "ters"), (r"\bsun|morning|afternoon", "gunes_alcak"),
)
ISTEK_IC = (
    (r"\bflash", "flas"), (r"fluorescent", "floresan"), (r"\bbulb|ceiling", "tavan"), (r"window", "pencere_yan"),
)
# adı verilen lamba, mum ya da neon olduğu gibi kalır
OZEL = re.compile(r"\b(lamp|lamps|candle|candles|neon|from the front)\b", re.IGNORECASE)
ARKADAKILER = "The whole picture is in focus from front to back, so everything behind is as clear as the face."
ARKADAKILER_IC = "The whole room is in focus from front to back, brighter near the light and dimmer further from it."


def _zar(*anahtar):
    return random.Random(zlib.crc32("|".join(map(str, anahtar)).encode()))


def _agirlikli(zar, agirlik):
    return zar.choices(list(agirlik), list(agirlik.values()))[0]


def _mevsim(giysi):
    """0 ılık, 1 sıcak, 2 soğuk."""
    if re.search(r"(?i)coat|parka|padded|puffer|fleece|\bscarf", giysi):
        return 2
    if re.search(r"(?i)jacket|sweat|sweater|jumper|cardigan|hoodie|blazer", giysi):
        return 0
    return 1 if re.search(r"(?i)t-shirt|tank|shorts|sleeveless", giysi) else 0


def icerisi(sahne, istek=""):
    metin = f"{sahne} {istek}"
    return bool(ARAC.search(metin)) or (not DIS.search(metin) and bool(IC.search(metin)))


def sec(sahne, istek="", giysi="", anahtar=""):
    """Karenin ışık durumu; None ise istemdeki özel ışığa dokunulmaz."""
    metin = f"{sahne} {istek}"
    zar = _zar(anahtar, "isik")
    aksam = bool(GECE.search(metin))
    if icerisi(sahne, istek):
        ad = next((d for iz, d in ISTEK_IC if re.search(iz, istek, re.IGNORECASE)), None)
        if ad == "tavan":
            return ("ampul" if "bulb" in istek.lower() or zar.random() < 0.5 else "tavan_gece") if aksam else "tavan_gunduz"
        if ad or OZEL.search(istek):
            return ad
        oda = "arac" if ARAC.search(metin) else oda_adi(sahne)
        return _agirlikli(zar, ODA_AGIRLIK[oda][aksam])
    ad = next((d for iz, d in ISTEK_DIS if re.search(iz, istek, re.IGNORECASE)), None)
    if not ad and OZEL.search(istek):
        return None
    if not ad and aksam:
        ad = "aksam"
    if ad == "aksam":
        return _agirlikli(zar, {"mavi_saat": 40, "gece": 60})
    if ad:
        return ad
    mevsim = _mevsim(giysi)
    pay = {d: a[2 + mevsim] for d, a in HAVA.items() if a[2 + mevsim]}
    if not AGAC.search(sahne):
        pay["acik_golge"] = pay.get("acik_golge", 0) + pay.pop("benek", 0)
    return _agirlikli(zar, pay)


def cumle(ad, sahne="", anahtar="", istek="", genis=True):
    if ad in ODA_ISIGI:
        return ODA_ISIGI[ad].format(a=_zar(anahtar, "yan").choice(("left", "right")))
    gok, golge = HAVA[ad][:2]
    parcalar = [gok, golge]
    yer = next((y for y in YERLER if re.search(y[0], sahne, re.IGNORECASE)), None)
    if yer and genis:
        if ad in GUNESLI:
            parcalar.append(yer[1])
        elif ad in DUZ:
            parcalar.append(yer[2])
        elif ad == "islak":
            parcalar.append(yer[3])
        if ad not in TEMASSIZ:
            parcalar.append(TEMAS.format(yer[4]))
    if re.search(r"(?i)\bwind|breez", istek):
        parcalar.append(RUZGAR)
    return " ".join(parcalar)


def adi(istem):
    """İstemde yazılı ışık durumunun adı; son işlem buna göre pozlar."""
    for ad, metin in ODA_ISIGI.items():
        if metin.split(" {a}")[0] in istem:
            return ad
    return next((ad for ad, (gok, *_) in HAVA.items() if gok in istem), "")


def ekle(istem, sahne, isik="", anahtar=""):
    giysi = re.search(r"Wearing ([^.]*)", istem)
    istek = isik.strip()
    if not istek and (bulunan := OZEL.search(istem)):
        return istem if not GECE.search(sahne) else _bagla(istem, sahne, bulunan.group(), anahtar)
    return _bagla(istem, sahne, istek, anahtar, giysi.group(1) if giysi else "")


def _bagla(istem, sahne, istek, anahtar, giysi=""):
    ad = sec(sahne, istek, giysi, anahtar)
    if not ad:
        return istem
    if ad in ODA_ISIGI:
        istem = istem.replace(ARKADAKILER, ARKADAKILER_IC)
    if ad in ("mavi_saat", "gece") or (ad in ODA_ISIGI and GECE.search(f"{sahne} {istek}")) or ad == "flas":
        istem = istem.replace(" in daylight.", ".")
    genis = "Everyone around" in istem or "together" in istem
    yasanmis = YASANMIS.get(oda_adi(sahne)) if ad in ODA_ISIGI and not ARAC.search(sahne) else None
    return " ".join(filter(None, (istem, cumle(ad, sahne, anahtar, istek, genis), yasanmis)))
