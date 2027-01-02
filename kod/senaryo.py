"""Tek kişi için birbirini tutan 12 karelik set: gün akışı, yer, giysi, duruş, kadraj, ışık ve arkadaş."""

import random
import re

import eslik
import isik as isik_durumu
import kisi
import sartlar
import secim
from kurallar import sade

ADET = 12
KIMLIK_EYLEMI = "shoulders relaxed, both hands out of the picture, eyes on the lens"
KADRAJ_SIRASI = ("yakin", "boydan", "bel", "selfie", "uzak", "bel", "yakin", "boydan", "selfie", "bel", "boydan", "yakin")
KADRAJLAR = secim.MESAFELER | {"selfie": "an arm's-length selfie"}
SAATLER = (*("sabah",) * 4, *("ogle",) * 3, *("ikindi",) * 3, *("aksam",) * 2)
TEMALAR = {"hafta_sonu": "Hafta sonu", "is_gunu": "İş günü", "tatil": "Tatil günü", "aksam": "Akşam"}

_KIYI = frozenset("istanbul izmir antalya mersin trabzon samsun canakkale mugla ordu rize sinop giresun yalova bodrum fethiye kadikoy besiktas uskudar karsiyaka".split())
_VAPUR = frozenset("istanbul izmir canakkale kadikoy besiktas uskudar karsiyaka".split())

_HAVALAR = {
    "gunesli": {"sabah": "morning sun", "ogle": "midday sun", "ikindi": "late afternoon sun", "aksam": "evening"},
    "parcali": {"sabah": "partly cloudy morning", "ogle": "partly cloudy midday", "ikindi": "partly cloudy afternoon", "aksam": "evening"},
    "kapali": {"sabah": "overcast morning", "ogle": "overcast midday", "ikindi": "overcast afternoon", "aksam": "evening"},
}

_KIYAFET = {
    "kadin": {
        "ev": ("a loose oatmeal sweatshirt and soft grey trousers", "a striped long-sleeved top and dark lounge trousers"),
        "gun": ("a sage green cardigan over a white crew-neck top and straight blue jeans", "a rust knitted sweater and dark wide-leg trousers",
                "an open denim jacket over a cream crew-neck top and black trousers"),
        "is": ("a light blue shirt, a camel blazer and dark straight trousers", "a fine black knit top, a grey jacket and tailored trousers"),
        "tatil": ("a white linen shirt and loose olive trousers", "a mustard knit top and a long denim skirt"),
    },
    "erkek": {
        "ev": ("a faded navy t-shirt and grey sweatpants", "an oatmeal sweatshirt and dark lounge trousers"),
        "gun": ("an olive overshirt over a white t-shirt and blue jeans", "a charcoal crew-neck sweater and beige chinos",
                "a denim jacket over a grey t-shirt and black jeans"),
        "is": ("a light blue shirt, a navy blazer and dark chinos", "a dark green knit sweater over a collared shirt and grey trousers"),
        "tatil": ("a white linen shirt with rolled sleeves and khaki trousers", "a striped t-shirt under an open beige shirt and blue jeans"),
    },
}

# anahtar sözler, Türkçe ad, masa başı, saha, elde taşınan
_ISLER = (
    (r"mimar|muhendis|tasarim|sehir planla", "ofiste", "an architecture office with drawings and small models on long tables",
     "a building site yard with stacked timber and adult workers in helmets further back", "a rolled drawing"),
    (r"doktor|hekim|hemsire|veteriner|eczaci|fizyoterapist|psikolog|diyetisyen", "klinikte", "a clinic office with folders and a mug on the desk",
     "a clinic corridor with adult colleagues talking further back", "a blue folder"),
    (r"asci|sef\b|pastaci|firinci|barista|garson", "mutfakta", "a restaurant kitchen with steel counters, pans and adult cooks at work",
     "a market street with crates of vegetables and adult vendors", "a folded apron"),
    (r"ogretmen|akademisyen", "çalışma odasında", "a staff room office with stacked notebooks and mugs on a long table",
     "a library room with tall shelves and adults reading further back", "a pile of notebooks"),
    (r"", "iş yerinde", "a busy open office with papers and mugs on the desks",
     "an office corridor with a coffee machine and adult colleagues chatting", "a paper folder"),
)

# ad: (yer, başlık, sahne, duruş, eylem, ifade, etiketler)
_GULUS = "an easy smile with the upper teeth just showing"
_HAFIF = "a small closed-mouth smile, eyes open as usual"
_SAKIN = "a relaxed neutral face with closed lips"
_UYKULU = "a calm relaxed face with warm eyes"
_SAHNELER = {
    # yakın
    "pencere": ("ev-pencere", "Sabah, pencere önü", "a living room at home beside a window with plants on the sill", "ayakta",
                "standing with the weight on one leg, shoulders turned a little, one hand resting on the window sill, eyes on the lens", _HAFIF, "ev"),
    "mutfak_kahve": ("ev-mutfak", "Sabah kahvesi", "a home kitchen with a kettle and a breakfast plate on the counter", "bardak_iki_elle",
                     "holding a warm mug with both hands at chest height, eyes on the lens", _UYKULU, "ev"),
    "balkon_yuz": ("ev-balkon", "Balkonda sabah", "a small home balcony with flower pots and a tea glass on a stool", "ayakta",
                   "leaning one shoulder on the balcony door frame, one hand in a pocket, head tipped a little, eyes on the lens", _HAFIF, "ev"),
    "is_kapisi": ("is-giris", "İşe başlarken", "the entrance hall of an office building with adults passing further back", "ayakta",
                  "standing just inside the door with a bag strap on one shoulder, eyes on the lens", _HAFIF, ""),
    "kafe_dusunen": ("kafe", "Kafede bir mola", "a corner table in a small cafe with used tea glasses", "masada_cene_elde",
                     "sitting at the table with the chin resting in one palm and the other forearm on the table, eyes on the lens", _SAKIN, ""),
    "park_yuz": ("koru", "Ağaç altında", "a quiet tree shaded bench beside a walking path", "sacini_duzelten",
                 "brushing the hair back with one hand while the other arm hangs loosely, eyes on the lens", _HAFIF, ""),
    "carsi_yuz": ("carsi", "Çarşıda", "a lively market street with striped awnings and adults shopping", "ayakta",
                  "pausing between the stalls, body half turned, one hand holding a cloth bag at the side, head turned back to the lens, eyes on the lens", _SAKIN, ""),
    "gece_masa": ("lokanta", "Akşam yemeği", "a small restaurant table with shared plates, water glasses and adult diners behind", "masada_cene_elde",
                  "sitting with one elbow on the tablecloth and the chin in that palm, the other hand beside the plate, eyes on the lens", _GULUS, "aksam"),
    "gece_balkon": ("ev-balkon", "Balkonda akşam", "a home balcony with a tea tray and lit windows across the way", "bardak_iki_elle",
                    "holding a tea glass with both hands at chest height, eyes on the lens", _HAFIF, "aksam"),
    "gece_sokak_yuz": ("sokak", "Dönüş yolunda", "a city street with lit shop windows and adults walking home", "ense_kasiyan",
                       "rubbing the back of the neck with one hand, the other hand at the side, eyes on the lens", _HAFIF, "aksam"),
    "gece_kafe": ("kafe", "Akşam çayı", "a warm cafe with small tables and adults talking further back", "bardak_icen",
                  "lifting a tea glass to the lips with one hand, eyes looking over the rim to the lens", _UYKULU, "aksam"),
    "gece_pencere": ("ev-salon", "Akşam evde", "a living room at home in the evening with a sofa and full bookshelves", "ayakta",
                     "standing with one hip against the back of the sofa, one hand resting on it, head tipped a little, eyes on the lens", _HAFIF, "aksam"),
    # bel
    "kahvalti": ("ev-mutfak", "Kahvaltı", "a home kitchen table with bread, olives and tea glasses", "masada_bardak",
                 "sitting at the table holding a tea glass in one hand, the other forearm on the table, eyes looking to the friend side", _HAFIF, "ev ark"),
    "bitki": ("ev-balkon", "Çiçeklerle", "a home balcony crowded with potted plants and a watering jug", "elde_is",
              "watering a flower pot with a small watering can held in one hand, the other hand holding a leaf aside, head still tipped toward the plant, eyes lifted into the lens", "a small pleased closed-mouth smile", "ev"),
    "evden_cikis": ("ev-giris", "Çıkmadan önce", "a home hallway with coats on hooks and a shoe rack", "canta_askili",
                    "settling a bag strap on one shoulder with one hand, the other arm hanging, eyes on the lens", _HAFIF, ""),
    "is_masasi": ("is-masa", "Masa başında", "{is_masa}", "elde_is",
                  "holding {is_esya} in both hands and checking it, eyes down on it", "lips lightly pressed in concentration", ""),
    "is_sohbet": ("is-saha", "Öğle arasında iş", "{is_saha}", "tek_el_cepte",
                  "standing with one hand in a trouser pocket and {is_esya} in the other, eyes on the colleague beside", _HAFIF, "isark"),
    "kafe_bardak": ("kafe", "Kahve molası", "a sunny cafe table by the front window with cups and a sugar bowl", "masada_bardak",
                    "sitting at the table holding a cup with one hand, the other hand flat on the table, eyes on the friend across", _GULUS, "ark"),
    "carsi_bel": ("carsi", "Pazar alışverişi", "a neighbourhood market with crates of fruit and an adult vendor weighing tomatoes", "elde_is",
                  "standing still at the fruit crates, leaning a little toward them, holding up one tomato in the right hand to look it over, a cloth shopping bag hanging from the left forearm, eyes on the tomato", "a small closed-mouth smile", "ark"),
    "kitapci": ("kitapci", "Kitapçıda", "a narrow bookshop with crowded shelves and an adult bookseller at the back", "kitap_okuyan",
                "reading an open book held in both hands at chest height, eyes on the page", _SAKIN, ""),
    "sahil_cay": ("sahil", "Sahilde çay", "a seaside promenade with a tea stall and adults at the railing", "bardak_tutan",
                  "holding a tea glass at chest height in one hand, the other arm relaxed, eyes on the water", _HAFIF, "kiyi ark"),
    "meydan_bel": ("meydan", "Meydanda", "a quiet town square with benches and two old men playing backgammon", "telefona_bakan",
                   "checking a phone held in one hand at stomach height, the other arm at the side, eyes down on the screen", _SAKIN, ""),
    "atolye": ("atolye", "Atölyede bir saat", "a pottery workshop with shelves of bowls and an adult potter at the wheel", "elde_is",
               "turning a small unglazed bowl in both hands, looking closely at it", "lips slightly apart, face at rest", "ark"),
    "gece_sokak_bel": ("sokak", "Akşam sokakta", "a lively evening street with lit food stalls and adults eating", "bardak_tutan",
                       "holding a paper cup at chest height, the other hand in a jacket pocket, eyes on the friend beside", _GULUS, "aksam ark"),
    "gece_sofra": ("ev-mutfak", "Evde sofra", "a home dinner table with shared plates and half filled glasses", "masada_kollar",
                   "sitting with both forearms resting on the table, one hand over the other, eyes on the person speaking", _HAFIF, "aksam ark"),
    "gece_meydan": ("meydan", "Meydanda akşam", "a quiet town square with lit shop windows and an old man closing his stall", "kollar_kavusuk",
                    "standing with arms folded loosely, looking across the square with calm eyes", _HAFIF, "aksam"),
    # selfie
    "sf_ev": ("ev-salon", "Evden selfie", "a living room at home with a sofa, books and a folded blanket", "selfie",
              "one arm stretched to hold the phone and the other hand resting on a cushion, eyes on the lens", _HAFIF, "ev"),
    "sf_balkon": ("ev-balkon", "Balkon selfiesi", "a home balcony with laundry pegs and rooftops behind", "selfie_yukaridan",
                  "holding the phone a little above eye level with one arm, the other hand on the railing, eyes on the lens", _GULUS, "ev"),
    "sf_is": ("is-mola", "Mola selfiesi", "a small office kitchen with a kettle and mugs on a shelf", "selfie",
              "holding the phone at arm's length, the other hand holding a mug, eyes on the lens", _GULUS, "isark"),
    "sf_cay": ("cay-bahcesi", "Çay bahçesi selfiesi", "a tea house terrace with small tables, tea glasses and two old men playing backgammon", "selfie_oturan",
               "sitting at a small table and holding the phone out with one arm, the other hand on a tea glass, eyes on the lens", _GULUS, "ark"),
    "sf_sokak": ("sokak", "Yolda selfie", "an old city street with shop fronts and adults walking", "selfie",
                 "holding the phone at arm's length and pointing down the street with the other hand, eyes on the lens", _GULUS, "ark"),
    "sf_vapur": ("vapur", "Vapurda selfie", "the open deck of a city ferry above the sea with adults on benches", "selfie",
                 "holding the phone out with one arm, the other hand on the rail, hair blowing, eyes on the lens", _GULUS, "vapur ark"),
    "sf_park": ("koru", "Ağaçlar altında selfie", "a quiet tree shaded lawn with an old man reading a newspaper far off", "selfie_oturan",
                "sitting on the grass with one arm holding the phone out and the other hand in the lap, eyes on the lens", _HAFIF, "ark"),
    "sf_gece": ("lokanta", "Akşamdan hatıra", "a small restaurant with shared plates on the table and adult diners", "selfie_oturan",
                "sitting at the table and holding the phone out with one arm, the other hand around a glass, eyes on the lens", _GULUS, "aksam ark"),
    "sf_gece_sokak": ("sahil", "Gece sahil selfiesi", "a seaside promenade with ferry lights on the water and adults strolling", "selfie",
                      "holding the phone at arm's length, the other hand holding the jacket collar, eyes on the lens", _HAFIF, "aksam kiyi ark"),
    "sf_gece_meydan": ("meydan", "Gece meydan selfiesi", "a quiet town square with lit shop windows and a waiter stacking chairs far off", "selfie",
                       "holding the phone out with one arm, the other hand waving a little beside the face, eyes on the lens", _GULUS, "aksam ark"),
    # boydan
    "kapi_onu": ("sokak", "Yola çıkış", "a residential street in front of an apartment door with leaning bicycles", "yuruyen",
                 "walking out mid-step with one arm swinging and keys in the other hand, eyes on the way ahead", _SAKIN, ""),
    "ev_ici": ("ev-salon", "Evde rahat sabah", "a living room at home with a sofa, a rug and a side table", "yerde_bagdas",
               "sitting cross-legged on the rug with an open magazine in the lap and one hand turning the page, eyes on it", _SAKIN, "ev"),
    "balkon_boy": ("ev-balkon", "Balkonda güne başlarken", "a roomy home balcony with a chair, plants and rooftops beyond", "ayak_caprazli",
                   "standing with ankles crossed and one hand on the railing, the other holding a mug, eyes out over the roofs", _HAFIF, "ev"),
    "ev_merdiven": ("merdiven", "Merdivende", "an apartment stairwell with a worn handrail and post boxes", "merdivende",
                    "climbing a step with one hand on the handrail and the other holding a paper bag, eyes on the steps", _SAKIN, ""),
    "is_yuru": ("is-yolu", "İşe yürürken", "a morning street with a bus stop and adults heading to work", "yuruyen_cantali",
                "walking with a bag in one hand, the other arm swinging, eyes ahead", _SAKIN, ""),
    "is_ayak": ("is-saha", "{is_adi}", "{is_saha}", "iki_el_cepte",
                "standing with one shoulder toward the camera, one hand in a trouser pocket and a mug in the other at waist height, eyes on the lens", _HAFIF, ""),
    "bisiklet": ("koru", "Bisikletle tur", "a quiet tree lined walking path with empty benches", "bisiklet_tutan",
                 "standing beside a bicycle with both hands on the handlebars, eyes on the lens", _GULUS, ""),
    "park_basamak": ("basamak", "Basamakta soluklanma", "a quiet flight of wide stone steps under old trees, two old men playing backgammon higher up", "basamakta",
                     "sitting on a step with forearms on the knees and fingers loosely laced, eyes to the friend beside", _HAFIF, "ark"),
    "carsi_yuru": ("carsi", "Çarşıda dolaşma", "a bazaar lane with hanging lanterns and adult shopkeepers", "elde_is",
                   "stopped at a shop stand, weight on the back foot, holding a small copper coffee pot in both hands at waist height and showing it to the friend, head turned to the friend, eyes on the friend", _HAFIF, "ark"),
    "duvar": ("sokak-arasi", "Renkli sokakta", "a narrow old street with painted house walls and a cat on a chair", "yaslanan",
              "leaning one shoulder against the wall with arms relaxed and feet crossed, eyes on the lens", _HAFIF, ""),
    "vapur_boy": ("vapur", "Vapurda", "the deck of a city ferry with wooden benches, gulls and adults at the rail", "ayak_caprazli",
                  "standing with ankles crossed, one hand on the rail and the other in a pocket, eyes on the water", _SAKIN, "vapur"),
    "gece_yuru": ("sokak", "Akşam yürüyüşü", "an evening street with lit shop windows and adults walking home", "yuruyen",
                  "walking mid-step with both arms swinging loosely, eyes ahead", _HAFIF, "aksam ark"),
    "gece_kapi": ("ev-giris", "Eve dönüş", "the lit entrance of an apartment building on a quiet street", "ayak_caprazli",
                  "standing with ankles crossed, keys in one hand and the other arm relaxed, eyes on the lens", _UYKULU, "aksam"),
    "gece_sahil": ("sahil", "Sahilde akşam", "a seaside promenade with benches and adults strolling by the water", "yaslanan",
                   "leaning a shoulder on a signpost with one hand in a pocket and the other relaxed, eyes on the water", _HAFIF, "aksam kiyi"),
    "gece_park": ("koru", "Ağaçlar altında akşam", "a quiet tree lined walking path in the evening with empty benches", "iki_el_cepte",
                  "stopped mid-path with one foot ahead, one hand in a pocket and the other pushing the hair off the forehead, eyes on the lens", _HAFIF, "aksam"),
    # uzak
    "uzak_sahil": ("sahil", "Kıyı boyunca", "a long seaside promenade with boats on the water and adults strolling", "yuruyen",
                   "walking along mid-step with a jacket over one arm and the other arm swinging, eyes on the sea", _SAKIN, "kiyi"),
    "uzak_vapur": ("vapur", "İskelede", "a ferry pier with a moored boat, gulls and waiting adults", "ayakta",
                   "standing side-on to the camera with one forearm resting along the railing and the other hand in a pocket, head turned, eyes on the boat", _SAKIN, "vapur"),
    "uzak_park": ("koru", "Ağaçlı yolda", "a quiet long walking path under tall trees, an old man sweeping leaves far off", "yuruyen",
                  "walking along the path with arms swinging, eyes ahead", _SAKIN, ""),
    "uzak_meydan": ("meydan", "Meydandan geçerken", "a quiet wide town square with old stone buildings and a vendor arranging his simit cart far off", "canta_askili",
                    "standing still with both feet on the ground, one foot half a step ahead and the weight on the back foot, both hands holding the bag in front of the body, head turned, looking at the old houses off to one side", "a small closed-mouth smile", ""),
    "uzak_tepe": ("seyir", "Seyir tepesi", "a hilltop viewpoint with a low wall, the city roofs below and a few adults further along", "eller_arkada",
                  "standing with both hands clasped behind the back, eyes on the view", _HAFIF, ""),
    "uzak_gece": ("meydan", "Işıklar yanarken", "a quiet wide town square with lit shop windows and a shopkeeper rolling down a shutter far off", "yuruyen",
                  "walking across mid-step with arms swinging, eyes ahead", _SAKIN, "aksam"),
}

# tema: sırayla 12 anın aday sahneleri; kadraj KADRAJ_SIRASI ile aynı
_AKISLAR = {
    "hafta_sonu": (
        "pencere mutfak_kahve balkon_yuz", "balkon_boy ev_ici", "kahvalti bitki evden_cikis", "sf_ev sf_balkon",
        "uzak_sahil uzak_park uzak_vapur uzak_meydan", "carsi_bel kafe_bardak kitapci", "kafe_dusunen park_yuz carsi_yuz",
        "bisiklet park_basamak carsi_yuru duvar", "sf_vapur sf_cay sf_park sf_sokak", "sahil_cay atolye meydan_bel",
        "gece_yuru gece_sahil gece_park", "gece_masa gece_kafe gece_sokak_yuz",
    ),
    "is_gunu": (
        "pencere mutfak_kahve balkon_yuz", "is_yuru kapi_onu", "is_masasi", "sf_is sf_sokak",
        "uzak_meydan uzak_park uzak_sahil", "is_sohbet kafe_bardak", "kafe_dusunen carsi_yuz park_yuz",
        "is_ayak ev_merdiven", "sf_cay sf_sokak sf_vapur sf_park", "is_masasi meydan_bel sahil_cay kitapci",
        "gece_yuru gece_sahil gece_kapi", "gece_kafe gece_balkon gece_sokak_yuz",
    ),
    "tatil": (
        "pencere balkon_yuz mutfak_kahve", "balkon_boy kapi_onu", "kahvalti evden_cikis bitki", "sf_balkon sf_sokak",
        "uzak_tepe uzak_sahil uzak_vapur uzak_meydan", "sahil_cay carsi_bel meydan_bel", "carsi_yuz park_yuz kafe_dusunen",
        "carsi_yuru duvar vapur_boy park_basamak", "sf_vapur sf_cay sf_park", "kitapci atolye kafe_bardak",
        "gece_sahil gece_yuru gece_park", "gece_masa gece_sokak_yuz gece_kafe",
    ),
    "aksam": (
        "gece_pencere gece_sokak_yuz", "gece_kapi gece_park", "gece_meydan gece_sokak_bel", "sf_gece_meydan sf_gece_sokak",
        "uzak_gece", "gece_sofra gece_sokak_bel", "gece_masa gece_kafe",
        "gece_yuru gece_sahil", "sf_gece sf_gece_meydan", "gece_meydan gece_sofra gece_sokak_bel",
        "gece_park gece_sahil gece_yuru", "gece_balkon gece_sokak_yuz gece_masa",
    ),
}

# kullanıcının söylediği yerde eşya ve dekor varsayılmaz
_YERDE = {
    "yakin": (("ayakta", "standing with one shoulder lower than the other, body half turned, head turned back to the lens, eyes on the lens"),
              ("sacini_duzelten", "brushing the hair back with one hand, the other arm relaxed, eyes on the lens"),
              ("dusunen", "resting the chin on the fingers of one hand, the other arm across the body, eyes off to one side")),
    "bel": (("kollar_kavusuk", "standing with arms folded loosely, eyes on the lens"),
            ("bardak_tutan", "holding a drink in one hand at chest height, the other arm relaxed, eyes off to one side"),
            ("telefona_bakan", "holding a phone in one hand at stomach height, eyes down on the screen"),
            ("tek_el_cepte", "standing with one hand in a trouser pocket, the other arm relaxed, eyes on the lens")),
    "boydan": (("yuruyen", "walking mid-step with arms swinging, eyes ahead"),
               ("iki_el_cepte", "standing with the weight on one leg, one hand in a pocket and the other arm hanging, eyes on the lens"),
               ("ayak_caprazli", "standing with ankles crossed and arms relaxed, eyes off to one side"),
               ("el_belde", "standing with one hand on the hip and the other arm hanging, eyes on the lens")),
    "uzak": (("yuruyen", "walking mid-step with arms swinging, eyes ahead"),
             ("eller_arkada", "standing with hands clasped behind the back, eyes on the view")),
}

# ad: (ilk cümle, eylem ya da "" (sahneninki kalır), ifade)
_CEKIMLER = {
    "profil": ("A close side profile: the face seen exactly from the side, nose pointing to the left edge, one eye visible, looking far off to the left",
               "resting and looking ahead", "lips closed"),
    "kesik": ("A hurried close picture from very near, badly framed: the face fills the right half of the picture, the top of the head and one shoulder "
              "are cut off by the edges, the left half shows only what is behind", "turning the head, eyes to the viewer, in mid-sentence", ""),
    "masa": ("Seen from the seat across a small table: the near edge of the table with a tea glass, a spoon and crumbs crosses the bottom of the picture, "
             "and the {kim} sits behind it, seen from the table top up", "leaning on one elbow and looking to one side while listening", ""),
    "omuz_arkasi": ("Taken over the shoulder of someone else: the back of an adult man's shoulder and head, dark and very near, fills the left third "
                    "of the picture, and beyond him the {kim} sits facing him at a small table",
                    "listening to him with both hands around a tea glass, looking at him", ""),
    "habersiz": ("A candid picture taken from the side without the {kim} noticing, seen in profile and busy",
                 "standing upright, busy with a small thing held in both hands at waist height, eyes down on it", "lips closed"),
    "yandan": ("Side view: a {kim} seen in profile from across the way, walking from the left edge of the picture toward the right",
               "walking past sideways while reading a message on a phone, eyes down on the screen", "lips closed"),
    "bank": ("Taken from the other end of the same bench: the {kim} sits side-on with knees pointing to the right, the bench slats running "
             "from the bottom corner", "reading on a phone held in both hands, eyes down", "lips closed"),
    "boydan": ("The {kim}'s shoes and the paving under them are in view, with bare paving between the shoes and the bottom edge of the picture; "
               "the whole body from hair to shoes is in the picture", "standing with one foot half a step ahead and the weight on the back foot, holding a paper cup, turned to the lens as if just called by name, eyes on the lens", ""),
    "ustten": ("A high-angle picture taken from an upstairs window, looking steeply down: the {kim} is seen from above, the ground fills "
               "the whole picture behind and there is no sky", "stopping and waving up, eyes on the lens", ""),
    "alttan": ("Taken from the foot of a flight of stone steps, looking up: the {kim} sits several steps higher, knees together, with the steps "
               "filling the bottom of the picture", "sitting on a step with forearms on the knees, eyes on the lens, answering the person taking the picture", ""),
    "sf_yuksek": ("A selfie taken with the phone held a little above eye level in one outstretched hand, only the upper arm and shoulder showing "
                  "at the edge of the picture, the {kim} looking straight into the lens", "chin slightly lowered, eyes on the lens", ""),
    "sf_manzara": ("A selfie that shows off the place: the {kim}'s head and shoulders sit small in the lower left corner, and most of the picture "
                   "is the view behind", "leaning the head to one side, eyes on the lens", ""),
    "sf_omuz": ("A selfie taken over one shoulder: the {kim} stands with the back half turned to the phone and the face turned round to it, "
                "the view filling the other side", "looking into the lens over the shoulder", ""),
    "sf_yakin": ("A very close, casual selfie, a little tilted: the face is off to one side of the picture and the top of the head is cut off "
                 "by the edge", "eyes on the lens, in mid-sentence", ""),
    "sf_ayna": ("A waist-up mirror selfie: the {kim} stands facing a wall mirror holding a dark phone at chest height with its back toward "
                "the mirror, the mirror frame around the picture", "holding the phone in one hand at chest height, eyes on the phone screen", ""),
    "arkadan": ("Seen from behind: the {kim} stands with the back to the camera, looking out at the view",
                "standing with the back to the camera, both forearms resting on the rail or wall in front, looking out at the view", ""),
    "donus": ("Seen from behind, the back and one shoulder nearest to us, the {kim} turning the head to look back over that shoulder",
              "looking back over the shoulder into the camera", ""),
}

_MANZARA = re.compile(r"(?i)\b(?:sea|seaside|ferry|hilltop|viewpoint|balcony|rooftops|railing)\b")


def _cekim_adaylari(poz, kadraj, sahne):
    """Çekim sahneyle çelişmesin."""
    manzara = bool(_MANZARA.search(sahne))
    if kadraj == "selfie":
        if isik_durumu.icerisi(sahne):
            return ("sf_yuksek", "sf_yakin", "sf_ayna")
        return ("sf_yuksek", "sf_yakin", *(("sf_manzara", "sf_omuz") if manzara else ()))
    if kadraj == "yakin":
        return ("kesik",)
    if poz.startswith("masada"):
        return ("masa", "omuz_arkasi")
    if isik_durumu.icerisi(sahne):
        return ("habersiz",)
    if poz in ("basamakta", "merdivende"):
        return ("alttan",)
    if poz.startswith("yuruyen"):
        return ("yandan", "ustten", "boydan")
    return ("boydan", *(("arkadan", "donus") if manzara else ()), *(("bank",) if "bench" in sahne else ()))


SAKIN_YOL = "a quiet tree lined walking path, two old men playing backgammon far off"
_COCUKLU_YER = re.compile(r"(?i)\b(?:park|playground|picnic|school\w*|famil\w*|fun ?fair|amusement)\b")
_SET_IZI = re.compile(r"^\s*/?set\b|\b(?:fotografli[kg]|karelik|(?:on iki|12)'?l[iu]k) (?:bir )?(?:foto\w* )?set\w*|\bfoto\w* set(?:i|ini)\b")
_SET_SOZU = re.compile(
    r"(?i)^\s*/set\b|^\s*set\b|(?:\b(?:12|on iki)\s*(?:'?l[iıuü]k\s*)?)?(?:\b(?:fotoğraf\w*|foto\w*|kare\w*)\s*)?"
    r"\bset(?:i|ini|leri)?\b(?:\s+(?:çiz|yap|hazırla|oluştur|üret)\w*)?|\b(?:12|on iki)\s*(?:tane\s*|adet\s*)?(?:fotoğraf|foto|kare)\w*"
)
_ICIN = re.compile(r"(?i)^\s*(?:için\b)|\b(?:için)\s*(?=$|[,.])")
_TEMA_IZLERI = (
    ("hafta_sonu", r"hafta ?sonu"), ("tatil", r"\btatil"),
    ("is_gunu", r"\b(?:is|calisma|mesai) gun|\bmesai"), ("aksam", r"\baksam|\bgece\b"),
)


def set_istegi(metin):
    duz = sade(metin)
    if re.search(r"\bekle|\byeniden\b", duz):
        return False
    return bool(_SET_IZI.search(duz) or re.search(r"\b(?:12|on iki) (?:tane |adet )?(?:foto|kare)", duz))


def istek_ayikla(metin):
    """(planlayıcıya gidecek metin, istenen tema ya da None); set ve adet sözleri çıkarılır."""
    duz = sade(metin)
    tema = next((ad for ad, iz in _TEMA_IZLERI if re.search(iz, duz)), None)
    kalan = _ICIN.sub(" ", _SET_SOZU.sub(" ", metin))
    kalan = " ".join(kalan.split()).strip(" ,.:")
    if not kisi.yaslar(kalan) and not sartlar.INSAN.search(sade(kalan)):
        kalan = f"{kalan}, bir kişi".lstrip(", ")
    return kalan, tema


def _is_bilgisi(meslek):
    duz = sade(meslek or "")
    return next(alanlar for iz, *alanlar in _ISLER if re.search(iz, duz))


def _uygun(ad, sehir):
    etiket = _SAHNELER[ad][6].split()
    return ("kiyi" not in etiket or sehir in _KIYI) and ("vapur" not in etiket or sehir in _VAPUR)


_YURUR = re.compile(r"\b(?:walk\w*|stroll\w*|mid-step)\b")


def _yuruyor(ad):
    return bool(_YURUR.search(_SAHNELER[ad][4]))


def _sec_sahneler(tema, sehir, rastgele):
    """Art arda yer ve duruş tekrarlamaz; bir sahne iki kez kullanılmaz."""
    secilen = []
    for adaylar in _AKISLAR[tema]:
        uygun = [a for a in adaylar.split() if _uygun(a, sehir)]
        rastgele.shuffle(uygun)

        def ceza(ad):
            yer, _, _, poz, *_ = _SAHNELER[ad]
            onceki = [_SAHNELER[a] for a in secilen[-2:]]
            return (
                bool(onceki) and yer == onceki[-1][0],
                _yuruyor(ad) and any(map(_yuruyor, secilen)),
                bool(onceki) and poz == onceki[-1][3],
                ad in secilen,
                any(poz == o[3] for o in onceki),
                sum(_SAHNELER[a][3] == poz for a in secilen),
            )

        secilen.append(min(uygun, key=ceza))
    return secilen


def _isik(hava, saat, sahne):
    """İçeride gündüz ışığını ışık modülü seçer; dışarıda gün boyu aynı hava."""
    if saat == "aksam":
        return "evening"
    return "" if isik_durumu.icerisi(sahne) else _HAVALAR[hava][saat]


def _yalin(ingilizce):
    """Kalabalığı çocuk çağrıştıran yerin yerine sakin, yalnız yetişkinli karşılığı yazılır."""
    yer = re.sub(r"(?i)^(?:in|at|on) ", "", ingilizce)
    return SAKIN_YOL if _COCUKLU_YER.search(yer) else yer


def _sozler(istenenler, tur):
    return list(dict.fromkeys(o["ingilizce"] for o in istenenler if o["tur"] == tur))


# donuk bakışın nedeni: her karede mercek ve aynı kapalı ağızlı gülümseme
_MERCEK = re.compile(r"(?:,\s*)?(?:head )?(?:turned (?:back )?to the lens, )?eyes (?:looking over the rim )?(?:on|to|up to|lifted into) the lens")
MERCEGE_EN_COK = 2
# bakışın hep görünen bir hedefi olur: yanındaki, eldeki nesne ya da fotoğrafı çeken
_BOS_BAKIS = re.compile(
    r"\blooking (?:far |straight )?(?:ahead|off|out|across|away|at the old)|\beyes (?:ahead|off to|on the (?:view|sea|boat|water|way)|"
    r"a little to one side|on something|following)|\bgazing\b|^head turned$"
)
_ELDEKI = re.compile(r"\b(phone|mug|tea glass|glass|cup|bag|book|magazine|bottle|keys|bowl|folder)\b")
_SESLENILMIS = (
    "turned to the lens as if just called by name, eyes on the lens, about to answer",
    "eyes on the lens, reacting to something the person taking the picture has just said",
)
_ARKADASA = ("eyes on the friend's face, saying something", "eyes on the friend's face, listening and about to answer")


def _hedefli_bakis(hareket, arkadasli, sira, rastgele, telefon_var):
    if arkadasli:
        return rastgele.choice(_ARKADASA)
    nesne = _ELDEKI.search(hareket)
    if nesne and sira % 2:
        return f"eyes down on the {nesne[1]} in the hand"
    if not nesne and "hand" not in hareket and not telefon_var:
        return "holding a phone in one hand and reading a message, eyes down on the screen"
    return rastgele.choice(_SESLENILMIS)


_CANLI_IFADELER = (
    "a half smile that lifts the cheeks and narrows the eyes a little",
    "caught mid-word, lips slightly parted and eyebrows a little raised",
    "one eyebrow slightly raised, lips pushed a little to one side",
    "pressing back a smile, small creases at the corners of the eyes",
    "a warm look with soft eyes and one corner of the mouth up",
    "amused and a little surprised, eyebrows up, the upper teeth just showing",
    "concentrating, brows drawn slightly together",
    "a quick crooked smile, head tipped",
    "a relaxed open face, cheeks slightly raised",
    "nodding along, lips pressed in a small smile",
    "just finished saying something, mouth still a little open",
)


def _canlandir(kareler, eylemler, rastgele):
    """İlk kare dışında: her kareye ayrı ifade, hedefsiz ve tekrarlanan mercek bakışına görünen bir hedef."""
    ifadeler = rastgele.sample(_CANLI_IFADELER, len(_CANLI_IFADELER))
    mercek = 0
    for sira, (kare, ifade) in enumerate(zip(kareler[1:], ifadeler), 1):
        kare["ifade"] = ifade
        hareket = kare["hareket"]
        # arkadan görünen karede bakış görünmez
        if hareket in eylemler or "selfie" in kare["kadraj"] or "back to the camera" in hareket:
            continue
        arkadasli = bool(eslik.coz(kare["eslik"])[1])
        parcalar = [p for p in hareket.split(", ") if not _BOS_BAKIS.search(p) and (arkadasli or "friend" not in p or not p.startswith(("eyes", "head")))]
        bos = len(parcalar) < len(hareket.split(", "))
        kalan = ", ".join(parcalar) or "standing relaxed"
        fazla = False
        if not bos and _MERCEK.search(hareket):
            mercek += 1
            fazla = mercek > MERCEGE_EN_COK
        if fazla:
            kalan = _MERCEK.sub("", kalan).strip(" ,")
        if bos or fazla:
            kare["hareket"] = kare["eylem"] = f"{kalan}, {_hedefli_bakis(kalan, arkadasli, sira, rastgele, any("phone" in k["hareket"] for k in kareler if "selfie" not in k["kadraj"]))}"


def kur(plan, tohum, tema=None, istenenler=None, metin=""):
    """12 karelik set. plan: cinsiyet, sehir, meslek. Aynı girdiler aynı seti verir."""
    rastgele = random.Random(f"set|{tohum}")
    istenenler = plan.get("istenenler") or [] if istenenler is None else istenenler
    tema = tema or rastgele.choice(("hafta_sonu", "is_gunu", "tatil"))
    sehir = sade(plan.get("sehir") or "").strip()
    cinsiyet = "erkek" if sade(plan.get("cinsiyet") or "") in ("erkek", "male", "man") else "kadin"
    hava = rastgele.choice(("gunesli", "gunesli", "parcali", "kapali"))
    is_adi, is_masa, is_saha, is_esya = _is_bilgisi(plan.get("meslek"))
    giysiler = {ad: rastgele.choice(havuz) for ad, havuz in _KIYAFET[cinsiyet].items()}
    gunluk = {"hafta_sonu": "gun", "is_gunu": "is", "tatil": "tatil", "aksam": "gun"}[tema]
    yerler = [(_yalin(o["ingilizce"]), o["soz"]) for o in istenenler if o["tur"] == "mekan"]
    istenen_giysi = ", ".join(_sozler(istenenler, "kiyafet"))
    eylemler = [e for e in map(eslik.yanindasiz, _sozler(istenenler, "eylem")) if e]
    istenen_isik = ", ".join(_sozler(istenenler, "isik"))
    istenen_kadraj = ", ".join(_sozler(istenenler, "kadraj"))
    ifade_istegi = ", ".join(_sozler(istenenler, "ifade"))
    sart = ", ".join(_sozler(istenenler, "ozellik") + _sozler(istenenler, "esya"))
    yanindaki = eslik.istek(metin) if metin else None

    kareler = []
    evde = tema in ("hafta_sonu", "tatil")
    kullanilan = set()
    for sira, ad in enumerate(_sec_sahneler(tema, sehir, rastgele)):
        yer, baslik, sahne, poz, eylem, ifade, etiket = _SAHNELER[ad]
        etiket = etiket.split()
        kadraj = KADRAJ_SIRASI[sira]
        saat = "aksam" if tema == "aksam" else SAATLER[sira]
        doldur = {"is_masa": is_masa, "is_saha": is_saha, "is_esya": is_esya}
        sahne, eylem = sahne.format(**doldur), eylem.format(**doldur)
        baslik = baslik.format(is_adi=is_adi[0].upper() + is_adi[1:])
        arkadas = "ark" in etiket or "isark" in etiket

        # tek yer gün içine serpilir, birkaç yer sırayla dolaşılır
        if yerler and (len(yerler) > 1 or sira % 2 == 0):
            sahne, soz = yerler[(sira if len(yerler) > 1 else sira // 2) % len(yerler)]
            yer, baslik = f"istenen:{sahne}", soz
            if kadraj != "selfie":
                onceki = [k["poz"] for k in kareler[-1:]]
                poz, eylem = rastgele.choice([p for p in _YERDE[kadraj] if p[0] not in onceki])
            else:
                poz, eylem = "selfie", "holding the phone at arm's length, the other arm relaxed, eyes on the lens"
        if eylemler and sira % 4 == 1:
            eylem = eylemler[sira // 4 % len(eylemler)]

        # ev giysisi yalnız günün başında, evden çıkana kadar
        evde = evde and "ev" in etiket and not yer.startswith("istenen:")
        kiyafet = istenen_giysi or giysiler["ev" if evde else gunluk]

        tur = "is" if "isark" in etiket else "arkadas"
        kac = 1 if arkadas and sira else 0
        if yanindaki:
            tur, kac = yanindaki[0], yanindaki[1] if kac else 0
        eslik_alani = f"{tur}:{kac}" if kac else ""

        # ilk kare yüz örneği olur: elde tutulan şey ve eller sonraki karelere kopyalanıyor
        if sira == 0:
            poz, eylem = "ayakta", KIMLIK_EYLEMI

        isik = istenen_isik or _isik(hava, saat, sahne)
        if sira == 0 and istenen_kadraj:
            kadraj_metni = KADRAJLAR["yakin"]
        else:
            kadraj_metni = istenen_kadraj or KADRAJLAR[kadraj]
        cekim = ""
        adaylar = [a for a in _cekim_adaylari(poz, kadraj, sahne) if a not in kullanilan]
        if adaylar and sira and not (istenen_kadraj or eylemler or kac):
            kullanilan.add(ad_cekim := rastgele.choice(adaylar))
            secilen_cekim, yeni_eylem, yeni_ifade = _CEKIMLER[ad_cekim]
            cekim = secilen_cekim.format(kim="man" if cinsiyet == "erkek" else "woman")
            eylem = yeni_eylem or eylem
            ifade = yeni_ifade or ifade
        kareler.append({
            "cekim": cekim,
            "baslik": baslik, "sahne": sahne, "kiyafet": kiyafet, "hareket": eylem, "eylem": eylem,
            "sart": sart, "ifade": ifade_istegi or ifade, "kadraj": kadraj_metni, "isik": isik,
            "eslik": eslik_alani, "poz": poz,
        })  # fmt: skip
    if not ifade_istegi:
        _canlandir(kareler, eylemler, rastgele)
    return kareler
