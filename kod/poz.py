"""Türkçe poz sözünü kütüphanedeki poz adına bağlar; iskeleti deney/poz/kutuphane.py ve grup.py kurar."""

import random
import re

import sartlar
import yonetmen
from kurallar import kucult, sade

# ad: (menüdeki Türkçe, isteme yazılacak İngilizce); sık istenenler başta
TEKLI = {
    "ayakta": ("Ayakta", "standing with both feet on the ground"),
    "oturan": ("Oturuyor", "sitting on a seat"),
    "yuruyen": ("Yürüyor", "walking, caught mid-step with one arm swinging"),
    "yaslanan": ("Yaslanmış", "leaning one shoulder against a wall"),
    "kollar_kavusuk": ("Kollarını kavuşturmuş", "standing with arms folded across the chest"),
    "el_sallayan": ("El sallıyor", "waving at the camera with one raised hand"),
    "bardak_tutan": ("Elinde bardak", "holding a drink in one hand at chest height"),
    "telefona_bakan": ("Telefona bakıyor", "looking down at a phone held in one hand"),
    "omuz_ustunden": ("Omzunun üstünden bakıyor", "standing turned away, looking back over one shoulder"),
    "sirti_donuk": ("Sırtı dönük", "standing with the back to the camera"),
    "yandan": ("Yan profil", "standing side-on, seen in profile"),
    "iki_el_cepte": ("Elleri cebinde", "both hands in the trouser pockets"),
    "tek_el_cepte": ("Bir eli cebinde", "one hand in a trouser pocket"),
    "basparmaklar_cepte": ("Başparmakları cebinde", "both thumbs hooked in the pockets"),
    "iki_el_belde": ("Elleri belinde", "both hands on the hips"),
    "el_belde": ("Bir eli belinde", "one hand on the hip"),
    "eller_arkada": ("Elleri arkada", "hands held behind the back"),
    "eller_onde": ("Elleri önde", "hands loosely clasped in front"),
    "kolunu_tutan": ("Bir kolunu tutmuş", "one hand holding the other arm"),
    "ense_kasiyan": ("Ensesini kaşıyor", "one hand rubbing the back of the neck"),
    "sacini_duzelten": ("Saçını düzeltiyor", "one hand brushing the hair back"),
    "isaret_eden": ("Bir yeri gösteriyor", "pointing at something with an outstretched arm"),
    "basparmak_kaldiran": ("Başparmağı havada", "giving a thumbs up"),
    "omuz_silken": ("Omuz silkiyor", "shrugging with both palms turned up"),
    "dusunen": ("Eli çenesinde düşünüyor", "standing with the chin resting on one hand"),
    "ayak_caprazli": ("Ayakları çapraz", "standing with the ankles crossed"),
    "bardak_icen": ("Bir şey içiyor", "drinking from a cup"),
    "bardak_iki_elle": ("Bardağı iki elle tutuyor", "holding a cup with both hands"),
    "telefonla_konusan": ("Telefonla konuşuyor", "holding a phone to one ear, mid-conversation"),
    "kitap_okuyan": ("Ayakta okuyor", "standing and reading a book held in both hands"),
    "canta_askili": ("Omzunda çanta", "a bag hanging from one shoulder, one hand on the strap"),
    "canta_elde": ("Elinde çanta", "holding a bag by its handles"),
    "poset_tasiyan": ("Poşet taşıyor", "carrying shopping bags in the hands"),
    "kutu_tasiyan": ("Kutu taşıyor", "carrying a box in both arms"),
    "fotograf_ceken": ("Fotoğraf çekiyor", "taking a photo with a phone held up in both hands"),
    "bisiklet_tutan": ("Bisikletini tutuyor", "standing beside a bicycle, holding it by the handlebars"),
    "yuruyen_cantali": ("Çantayla yürüyor", "walking with a bag in one hand"),
    "yuruyen_telefonlu": ("Telefona bakarak yürüyor", "walking while looking down at a phone"),
    "merdivende": ("Merdiven çıkıyor", "climbing a flight of stairs, one foot on the next step"),
    "duvara_sirt": ("Sırtını duvara vermiş", "standing with the back resting against a wall"),
    "korkuluga_dirsek": ("Korkuluğa dirseklerini dayamış", "leaning on a railing with both forearms"),
    "korkuluga_sirt": ("Sırtını korkuluğa vermiş", "leaning back against a railing, hips against it"),
    "tezgaha_yaslanan": ("Tezgâha yaslanmış", "leaning sideways on a counter with one elbow"),
    "comelmis": ("Çömelmiş", "crouching low with both feet on the ground"),
    "egilen": ("Eğilmiş", "bending forward from the waist"),
    "rafa_uzanan": ("Rafa uzanıyor", "reaching up to a high shelf"),
    "tezgahta_calisan": ("Tezgâhta doğruyor", "chopping at a counter with both hands"),
    "elde_is": ("Elinde iş var", "working at something held in both hands"),
    "oturan_kol_arkalikta": ("Kolu arkalıkta oturuyor", "sitting sideways with one arm along the backrest"),
    "geriye_yaslanan": ("Arkasına yaslanmış", "sitting, leaning back comfortably in the seat"),
    "one_egilen": ("Öne eğilmiş oturuyor", "sitting, leaning forward with both forearms on the knees"),
    "bacak_bacak_ustune": ("Bacak bacak üstüne", "sitting with one leg crossed over the other"),
    "koltukta": ("Koltukta oturuyor", "sitting back on a sofa"),
    "basamakta": ("Basamakta oturuyor", "sitting on an outdoor step"),
    "yerde_bagdas": ("Yerde bağdaş kurmuş", "sitting cross-legged on the ground"),
    "oturan_bardakli": ("Oturmuş, elinde bardak", "sitting with a drink in one hand"),
    "oturan_telefonlu": ("Oturmuş telefona bakıyor", "sitting and looking down at a phone"),
    "oturup_geriye_bakan": ("Oturup geriye bakıyor", "sitting turned away, looking back over one shoulder"),
    "masada_kollar": ("Masada oturuyor", "sitting at a table with both forearms resting on it"),
    "masada_cene_elde": ("Masada eli çenesinde", "sitting at a table with the chin resting on one hand"),
    "masada_bardak": ("Masada elinde bardak", "sitting at a table holding a drink"),
    "masada_telefon": ("Masada telefona bakıyor", "sitting at a table, looking down at a phone"),
    "masada_yemek": ("Masada yemek yiyor", "sitting at a table, eating"),
    "masada_yazan": ("Masada yazı yazıyor", "sitting at a table, writing in a notebook"),
    "laptopta": ("Bilgisayarda çalışıyor", "sitting at a table, typing on a laptop"),
    "yandan_donup_bakan": ("Yan durup kameraya bakıyor", "standing side-on, the head turned to the camera"),
    "selfie": ("Selfie", "an arm's-length selfie, one arm stretched toward the camera"),
    "selfie_yukaridan": ("Yukarıdan selfie", "a selfie held a little above the head, looking up into the camera"),
    "selfie_oturan": ("Oturarak selfie", "sitting and taking an arm's-length selfie"),
    "ayna_selfie": ("Ayna selfiesi", "a mirror selfie, holding the phone at chest height"),
    "yaslanan_kollar_kavusuk": ("Yaslanmış, kollar kavuşuk", "leaning one shoulder against a wall, arms folded"),
    "yuruyen_el_sallayan": ("Yürürken el sallıyor", "walking and waving at the camera with one raised hand"),
    "yuruyen_bardakli": ("Bardakla yürüyor", "walking with a drink in one hand"),
    "oturan_el_sallayan": ("Oturup el sallıyor", "sitting and waving at the camera with one raised hand"),
    "oturan_kitapli": ("Oturup kitap okuyor", "sitting and reading a book held in both hands"),
}
GRUPLAR = {
    "masada_sohbet": "Masada ikili sohbet", "yan_yana_yuruyus": "Yan yana yürüyorlar",
    "anlatan_dinleyen": "Biri anlatıyor, biri dinliyor", "telefona_bakma": "Aynı telefona bakıyorlar",
    "uzagi_gosterme": "Uzağı gösteriyorlar", "cay_doldurma": "Çay dolduruyor", "omuza_el": "Eli omzunda",
    "selfie_iki": "İkili selfie", "korkulukta_sohbet": "Korkulukta sohbet", "basamakta_iki": "Basamakta iki kişi",
    "omuzdan_bakma": "Omuz üstünden sohbet", "uclu_masa": "Üç kişi masada", "uclu_yuruyus": "Üç kişi yürüyor",
    "uclu_selfie": "Üçlü selfie", "kagida_bakma": "Kâğıda bakıyorlar", "uclu_anlatan": "Üç kişi ayakta sohbet",
    "oturan_ayakta": "Biri oturuyor, ikisi ayakta", "uclu_basamak": "Üç kişi basamakta",
    "uclu_cay": "Üç kişi çay içiyor", "bankta_uclu": "Üç kişi bankta", "dortlu_masa": "Dört kişi masada",
    "dortlu_bardak": "Bardak tokuşturuyorlar", "dortlu_selfie": "Dörtlü selfie", "dortlu_yuruyus": "Dört kişi yürüyor",
    "dortlu_poz": "Dört kişi poz veriyor", "dortlu_basamak": "Dört kişi basamakta", "dortlu_yerde": "Yerde örtüde",
}  # fmt: skip
# "omuz_ustunden" iki kütüphanede de var: tek kişide geriye bakış, iki kişide sohbet
ADLAR = frozenset(TEKLI) | frozenset(GRUPLAR)
ETIKETLER = GRUPLAR | {ad: etiket for ad, (etiket, _) in TEKLI.items()}
INGILIZCE = {ad: ingilizce for ad, (_, ingilizce) in TEKLI.items()}
SORULAN = ("ayakta", "oturan", "yuruyen", "yaslanan", "kollar_kavusuk", "el_sallayan")
# bacaklar görünmezse anlaşılmayan pozlar
BOYDAN = frozenset((
    "yuruyen", "yuruyen_cantali", "yuruyen_telefonlu", "merdivende", "comelmis", "egilen", "yerde_bagdas",
    "basamakta", "bacak_bacak_ustune", "ayak_caprazli", "bisiklet_tutan", "yuruyen_el_sallayan",
    "yuruyen_bardakli",
))  # fmt: skip
YUZSUZ = frozenset(("sirti_donuk",))

_OTURMA_ALANI = r"ma (?:odas|grub|grup|takim|salon|alan|yer|bolum)"
_SOZLER = {
    "ayna": r"\bayna (?:selfi|ozcekim)|\bayna\w* (?:karsisinda |onunde )?(?:\w+ )?(?:selfie|selfi\b|ozcekim|fotograf\w* cek)",
    "selfie": r"\b(?:selfie|selfi\b|ozcekim)",
    "omuz": (
        r"\bom(?:uz|z)\w* (?:ust|uzer)\w* (?:\w+ ){0,2}?bak|\b(?:geriye|arkaya|arkasina) (?:don\w* )?bak"
        r"|\b(?:arkasini|sirtini|basini) don(?:up|erek) (?:\w+ ){0,2}?bak"
    ),
    "sirt": (
        r"\b(?:arkasi(?:ni)?|sirti(?:ni)?|arkami|sirtimi) (?:\w+ ){0,2}?don(?=[usme])"
        r"|\barkadan (?:cekil|cekim|gorun|bir (?:kare|poz|foto))|\bsirttan\b"
    ),
    "yan": (
        r"\byan profil|\bprofilden\b|\byandan (?:cek|goster|gorun|durus|dur|bir (?:poz|kare|foto))"
        r"|(?<!yan )\byana? (?:don|dur)|\byandan\b(?= *(?:[.,!?;]|$|olsun))"
    ),
    "kameraya": r"\bkameraya (?:don\w* )?bak",
    "oturan": rf"\botur(?!um|ak|t|{_OTURMA_ALANI})",
    "ayakta": r"\bayakta\b(?! tedavi)",
    "yuruyen": (
        r"\byuru(?!t|k\b|yus (?:yol|ayakkab|park|bandi|rota|kiyafet)|yen (?:merdiven|ayakkab|bant)|me (?:yol|mesafe|bandi|parkur))"
        r"|\badim atiyor|\bvolta at|\bgezin(?=iyor|irken|en\b)"
    ),
    "yaslanan": (
        r"\byasla(?=[nmy])|\byasli(?=yor)|\b(?:duvara|agaca|direge|kapiya|korkuluga|tezgaha|trabzana|parmakliga|arabasina) (?:\w+ )?day[ai]"
        r"|\b(?:sirtini|arkasini) (?:duvara|agaca|korkuluga|trabzana|tezgaha) (?:\w+ )?(?:ver|day[ai])"
    ),
    "sirt_dayali": r"\b(?:sirtini|arkasini) (?:\w+ )?(?:duvar|agac|korkulu|trabzan)",
    "korkuluk": r"\b(?:korkulu[kg]|trabzan|parmaklik|parmaklig)",
    "tezgah": r"\btezgah(?=a\b| basinda|ta\b)",
    "geriye": r"\b(?:arkasina|arkaliga|sandalyesine|koltuga|geriye) (?:\w+ )?yasl(?=a[nmy]|iyor)|\bkoltuga gomul",
    "arkalik": r"\bkol(?:unu|u) (?:\w+ )?(?:arkali[kg]|sandalyenin arkas|koltugun arkas)",
    "masada": r"(?<!yan )(?<!arkadaki )(?<!yandaki )\bmasa(?:da\b| basinda| basina| basi\b(?! (?:is|calisan))|nin basinda|ya otur)",
    "bagdas": r"\bbagdas(?:ta)?\b",
    "yerde": (
        r"(?<!bir )(?<!her )(?<!bu )(?<!ayni )(?<!baska )(?<!acik )(?<!kapali )\b(?:yerde|yere|cim(?:de|e|lerde|lere)"
        r"|cimen(?:de|e|lerde|lere)|kumda|kuma|kumlarda|halida|haliya|kilimde|kilime|battaniye\w*|minderde|mindere)\b"
    ),
    "basamak": r"\b(?:basamak|basamag|merdiven(?:de\b|e\b|lerde|lere|in basinda|in dibinde))",
    "merdiven": r"\bmerdiven\w* (?:\w+ )?(?:cik(?!t)|tirman|in(?=iyor|en\b|erken|sin\b|mis|ip\b|me))",
    "koltuk": r"\b(?:koltu[kg]|kanepe)",
    "bank": r"\b(?:bankta\b|bankin ust|banka otur)",
    "bacak": r"\b(?:bacak bacak|ayak ayak) (?:ust|uzer)|\bbacaklarini (?:\w+ )?(?:capraz|ust uste)",
    "ayak_capraz": r"\bayaklari(?:ni)? (?:\w+ )?capraz",
    "comelme": r"\bcomel|\bdiz(?:i|ini|lerini|lerinin)?(?: (?:uzerine|ustune|ustunde|uzerinde))? cok",
    "egilme": r"\begil(?!im)",
    "kavusuk": r"\bkol(?:lari(?:ni)?|u(?:nu)?)? (?:\w+ )?(?:kavus|capraz|bagl[ai])",
    "basparmak_cep": r"\bbas ?parma[kg]\w* (?:\w+ )?ce(?:pte|binde|bine|plerinde|plerine)",
    "cep_iki": r"\beller(?:i|ini)? (?:\w+ )?ce(?:pte\b|binde|bine|plerinde|plerine)",
    "cep_tek": r"\bel(?:i|ini)? (?:\w+ )?ce(?:pte\b|binde|bine)",
    "bel_iki": r"\beller(?:i|ini)? (?:\w+ )?bel(?:de\b|ine\b|inde\b|lerinde|lerine)",
    "bel_tek": r"\bel(?:i|ini)? (?:\w+ )?bel(?:de\b|ine\b|inde\b)",
    "arkada": r"\bel(?:ler(?:i(?:ni)?)?|i(?:ni)?)? arka(?:da|sinda|ya|sina)\b",
    "onde": (
        r"\bel(?:ler(?:i(?:ni)?)?|i(?:ni)?) (?:onde|onunde|onune)\b"
        r"|\bellerini (?:\w+ )?(?:kavus|birlestir|kenetl[ei])"
    ),
    "kol_tutan": r"\bkolunu (?:\w+ )?tut",
    "ense": r"\bense\w* (?:\w+ )?(?:kas|ov)|\bel(?:i|ini) ense",
    "sac": r"\bel(?:i|ini|ler(?:i(?:ni)?)?) (?:\w+ )?sac|\bsac(?:lari)?(?:i?ni|i?yla) (?:\w+ )?(?:duzelt|oyn[au]|geriye at|arkaya at|karistir)",
    "sallayan": r"\bel(?:ini|i|ler|lerini)? (?:\w+ )?sall[ai]|\beliyle (?:\w+ )?selam|\bselam (?:ver|cak)",
    "isaret": r"\bparmag\w* (?:\w+ )?(?:goster|isaret)|\bisaret ed|\b(?:uzagi|uzaklari|bir yeri|bir seyi|ileriyi|denizi|manzarayi) (?:\w+ )?goster",
    "basparmak": r"\bbas ?parma[kg]\w* (?:\w+ )?(?:kaldir|havada|yukari)",
    "silkme": r"\bom(?:uz|zunu|uzlarini) (?:\w+ )?silk",
    "cene": (
        r"\bel(?:i|ini)? (?:\w+ )?cene|\bcene(?:si|sini) (?:\w+ )?(?:eline|elinin|avcuna|avucuna)"
        r"|\bcenesini (?:\w+ )?(?:day[ai]|yasl[ai])"
    ),
    "bardak_iki": (
        r"\biki el(?:iyle|le) (?:\w+ )?(?:bardak|bardag|kupa|fincan|cay|kahve)\w*(?: tut)?"
        r"|\b(?:bardak|bardag|kupa|fincan|cay|kahve)\w* iki el(?:iyle|le)(?: tut)?"
    ),
    "bardak": (
        r"\belinde (?:\w+ ){0,2}?(?:cay(?!\w* (?:bahce|ocag|evi))|kahve(?!\w* (?:dukkan|evi))|bardak|bardag|fincan|kupa|icecek)"
        r"|\b(?:cay|kahve|bardak|bardag|fincan|kupa|icecek)\w* (?:\w+ )?tut"
    ),
    "icme": (
        r"\b(?:cay|kahve|su|icecek|limonata|ayran|meyve suyu|bir seyler)(?:yu|yi|i|u|sini|ini|unu|nu)? (?:\w+ )?"
        r"ic(?=iyor|en\b|erken|mis|mek|sin|erek|me|mi|ip\b)|\byudumlu"
    ),
    "telefon": (
        r"\btelefon\w* (?:\w+ ){0,2}?(?:bak|ugras|oyn[au]|karistir|kaydir|goz at)"
        r"|\belinde (?:\w+ )?telefon(?!\w* (?:ile |la )?(?:foto|konus))|\bmesaj(?:las| yaz| at)|\bekrana bak"
    ),
    "konusma": r"\btelefon\w* (?:\w+ )?(?:konus|gorus)|\btelefonu kulag",
    "kitap": r"\b(?:kitap|kitab|gazete|dergi)\w* (?:\w+ )?oku",
    "canta_omuz": r"\b(?:omzunda|omuzunda|sirtinda) (?:\w+ )?canta|\bcanta\w* omzunda",
    "canta_el": r"\belinde (?:\w+ )?(?:canta|bavul|valiz)",
    "poset": r"\b(?:poset|torba)\w* (?:\w+ )?(?:tasi|tut)|\belinde (?:\w+ )?(?:poset|torba)",
    "kutu": r"\b(?:kutu|koli)\w* (?:\w+ )?(?:tasi|tut|kucak)",
    "foto_ceken": r"\b(?:fotograf|foto|manzara)\w* ce(?:kerken|kiyor|ken\b)",
    "bisiklet": r"\bbisiklet\w* (?:\w+ )?(?:tut|yurut|yaninda|it(?=erek|iyor|en\b))",
    "yazma": r"\b(?:deftere|defterine|defter|mektup|not|kagida|yazi)(?:i|u|unu|ini)? (?:\w+ ){0,2}?(?:yaz(?!ar\b|lik|in\b)|al(?=iyor|an\b|irken|sin))",
    "laptop": r"\b(?:bilgisayar(?:da\b|la\b| basinda|in basinda|ina bak)|laptop(?:ta\b|uyla|unda|la\b| basinda)|dizustunde)",
    "yemek": r"\b(?:yemek|corba|kahvalti|tatli|simit|pilav|makarna|salata|dondurma)\w* (?:\w+ )?(?:yiy|yerken|yesin)",
    "dograma": r"\b(?:sogan|domates|sebze|meyve|maydanoz)\w* (?:\w+ )?(?:dogr[au]|kes|soy)",
    "elde_is": r"\borgu (?:\w+ )?or|\bdikis (?:\w+ )?dik",
    "raf": r"\braf\w* (?:\w+ )?uzan",
    # yalnız grup karelerinde anlamlı
    "sohbet": r"\b(?:sohbet|muhabbet|konus(?=urken|uyor|an|sun)|anlat(?=irken|iyor|an|sin))",
    "tokusturma": r"\btokustur|\bkadeh kaldir|\bserefe",
    "doldurma": r"\b(?:cay|kahve)\w* (?:\w+ )?(?:doldur|koy(?=uyor|an\b|arken))",
    "kagit": r"\b(?:kagit|kagid|plan|proje|harita|cizim|dosya)\w*(?: ustunde| uzerinde)? (?:\w+ )?(?:bak|incel[ei])",
    "omuza_el": r"\b(?:elini|kolunu) (?:\w+ )?om(?:z|uz)\w*a\b|\bom(?:z|uz)\w*a (?:\w+ )?(?:el|kol)",
    "birlikte_poz": r"\b(?:hep birlikte|birlikte|beraber|yan yana) (?:\w+ )?poz|\btoplu (?:poz|foto)",
}
_SOZLER = {ad: re.compile(iz) for ad, iz in _SOZLER.items()}

_EK_OLUMSUZ = re.compile(
    r"(?:tur|dur|tir|dir|t|n)?(?:m[ae](?:y(?:an|en|in|ip|arak|erek|acak|ecek)|sin(?:ler)?\b|d[ae]n\b|mis|z\b|di)|m[iu]yor)"
)
_SONRA_OLUMSUZ = re.compile(
    r"\w*(?:'\w+)?(?: (?:halde|vaziyet\w*|poz\w*|sekil\w*|dur\w*|kur\w*|olarak|olma\w*|olsun|gibi|cek\w*|foto\w*|kare\w*)){0,2}"
    r" (?:degil\w*|olmasin|istemiyorum|istemem|istemiyoruz|olmayan|olmadan|yerine|yok|gerekmiyor)\b"
    r"|\w*(?: (?:dur|cek|yap|ver|kur|koy|sok|bekle|tut|at|otur|ol))"
    r"(?:m[ae](?:sin(?:ler)?\b|y(?:an|en|in|ip)|d[ae]n\b|mis|z\b|di)|m[iu]yor)"
)
# "yürüyüş seven" bir huydur, duruş değil
_HUY = re.compile(r"\w*(?: \w+)? (?:seven|sever|seviyor|sevmeyen|sevdigi|merakli\w*|hobisi|bayilir|bayilan)\b")
_SEHIRLER = (
    "adana adiyaman afyon agri amasya ankara antalya artvin aydin balikesir bilecik bingol bitlis bolu burdur bursa"
    " canakkale cankiri corum denizli diyarbakir edirne elazig erzincan erzurum eskisehir gaziantep giresun gumushane"
    " hakkari hatay isparta mersin istanbul izmir kars kastamonu kayseri kirklareli kirsehir kocaeli konya kutahya"
    " malatya manisa maras mardin mugla mus nevsehir nigde ordu rize sakarya samsun siirt sinop sivas tekirdag tokat"
    " trabzon tunceli urfa usak yozgat zonguldak aksaray bayburt karaman kirikkale batman sirnak bartin ardahan igdir"
    " yalova karabuk kilis osmaniye duzce kadikoy besiktas uskudar sisli beyoglu bakirkoy maltepe kartal pendik"
    " cankaya kecioren yenimahalle karsiyaka bornova nilufer osmangazi"
).split()
# "İzmir'de oturan" ve "Bursada oturuyor" ev adresidir, duruş değil
_IKAMET = re.compile(
    rf"(?:'(?:de|da|te|ta)|\b(?:{'|'.join(_SEHIRLER)})'?(?:de|da|te|ta)|\b(?:semtinde|mahallesinde|ilcesinde|koyunde))"
    r" (?:bir )?(?=otur)"
)


def _yaslanma_mi(metin, duz, uyan):
    """sade() 'yaşlanmış' ile 'yaslanmış'ı aynılaştırır; ayrımı asıl yazı yapar."""
    if not uyan[0].startswith("yasl"):
        return True
    if "yaşl" in kucult(metin)[uyan.start() : uyan.start() + 4]:
        return False
    if not metin.isascii():
        return True
    return bool(re.search(r"\b(?:duvar|agac|korkulu|kapi|araba|masa|tezgah|direk|direg|trabzan|parmakli|sirt|omuz|omz|dirsek|arka|koltu|geriye)", duz))


def _sozler(metin):
    """(istenen sözler, istemediği söylenen sözler)"""
    metin = sartlar.son_hali(metin)
    duz = sade(metin)
    evet, hayir = set(), set()
    for ad, iz in _SOZLER.items():
        for uyan in iz.finditer(duz):
            if ad in ("yaslanan", "geriye") and not _yaslanma_mi(metin, duz, uyan):
                continue
            if ad == "oturan" and _IKAMET.search(duz[: uyan.end()], max(0, uyan.start() - 30)):
                continue
            son = uyan.end()
            if _HUY.match(duz, son):
                continue
            olumsuz = _EK_OLUMSUZ.match(duz, son) or _SONRA_OLUMSUZ.match(duz, son)
            (hayir if olumsuz else evet).add(ad)
    return evet - hayir, hayir


# gövde sözü tek başına
_GOVDE = {
    "ayakta": "ayakta", "oturan": "oturan", "yuruyen": "yuruyen", "yaslanan": "yaslanan", "masada": "masada_kollar",
    "bagdas": "yerde_bagdas", "basamakta": "basamakta", "koltukta": "koltukta", "merdiven": "merdivende",
    "comelme": "comelmis", "egilme": "egilen", "sirt": "sirti_donuk", "omuz": "omuz_ustunden", "yan": "yandan",
    "bacak": "bacak_bacak_ustune", "ayak_capraz": "ayak_caprazli", "geriye": "geriye_yaslanan",
    "one": "one_egilen", "arkalik": "oturan_kol_arkalikta", "selfie": "selfie", "ayna": "ayna_selfie",
    "korkuluk_on": "korkuluga_dirsek", "korkuluk_sirt": "korkuluga_sirt", "duvar_sirt": "duvara_sirt",
    "tezgah_yan": "tezgaha_yaslanan", "donup": "yandan_donup_bakan",
}  # fmt: skip
# el sözü tek başına (kütüphanede hepsi ayakta ya da kendi yerini getirir)
_EL = {
    "kavusuk": "kollar_kavusuk", "basparmak_cep": "basparmaklar_cepte", "cep_iki": "iki_el_cepte",
    "cep_tek": "tek_el_cepte", "bel_iki": "iki_el_belde", "bel_tek": "el_belde", "arkada": "eller_arkada",
    "onde": "eller_onde", "kol_tutan": "kolunu_tutan", "ense": "ense_kasiyan", "sac": "sacini_duzelten",
    "sallayan": "el_sallayan", "isaret": "isaret_eden", "basparmak": "basparmak_kaldiran", "silkme": "omuz_silken",
    "cene": "dusunen", "bardak_iki": "bardak_iki_elle", "bardak": "bardak_tutan", "icme": "bardak_icen",
    "telefon": "telefona_bakan", "konusma": "telefonla_konusan", "kitap": "kitap_okuyan",
    "canta_omuz": "canta_askili", "canta_el": "canta_elde", "poset": "poset_tasiyan", "kutu": "kutu_tasiyan",
    "foto_ceken": "fotograf_ceken", "bisiklet": "bisiklet_tutan", "yazma": "masada_yazan", "laptop": "laptopta",
    "yemek": "masada_yemek", "dograma": "tezgahta_calisan", "elde_is": "elde_is", "raf": "rafa_uzanan",
}  # fmt: skip
_BIRLESIK = {
    **{("oturan", el): ad for el, ad in (
        ("bardak", "oturan_bardakli"), ("icme", "oturan_bardakli"), ("telefon", "oturan_telefonlu"),
        ("yazma", "masada_yazan"), ("laptop", "laptopta"), ("yemek", "masada_yemek"),
    )},
    **{("masada", el): ad for el, ad in (
        ("bardak", "masada_bardak"), ("icme", "masada_bardak"), ("bardak_iki", "masada_bardak"),
        ("telefon", "masada_telefon"), ("cene", "masada_cene_elde"), ("kavusuk", "masada_kollar"),
        ("yazma", "masada_yazan"), ("laptop", "laptopta"), ("yemek", "masada_yemek"),
    )},
    ("yuruyen", "telefon"): "yuruyen_telefonlu", ("yuruyen", "canta_el"): "yuruyen_cantali",
    ("yuruyen", "canta_omuz"): "yuruyen_cantali", ("yuruyen", "bisiklet"): "bisiklet_tutan",
    ("tezgah_yan", "dograma"): "tezgahta_calisan", ("ayakta", "yazma"): None,
    ("oturan", "sallayan"): "oturan_el_sallayan", ("oturan", "kitap"): "oturan_kitapli",
    ("yuruyen", "sallayan"): "yuruyen_el_sallayan", ("yuruyen", "bardak"): "yuruyen_bardakli",
    ("yuruyen", "icme"): "yuruyen_bardakli", ("yaslanan", "kavusuk"): "yaslanan_kollar_kavusuk",
}  # fmt: skip
# soldaki söz sağdakileri zaten içerir
_KAPSAR = {
    "basparmak_cep": ("cep_iki", "cep_tek", "basparmak"), "cep_iki": ("cep_tek",), "bel_iki": ("bel_tek",),
    "bardak_iki": ("bardak",), "icme": ("bardak",), "konusma": ("telefon", "sohbet"), "arkada": ("onde",),
    "doldurma": ("bardak",), "tokusturma": ("bardak",), "cene": ("sac",),
}  # fmt: skip
_OTURUS = ("masada", "bagdas", "bacak", "geriye", "arkalik", "basamakta", "koltukta", "one")
_DIKILIS = ("yuruyen", "yaslanan", "merdiven", "comelme", "egilme", "ayak_capraz", "sirt", "omuz", "yan", "donup")


def _sadelestir(sozler):
    t = set(sozler)
    for ad, icerdigi in _KAPSAR.items():
        if ad in t:
            t -= set(icerdigi)
    if "ayna" in t:
        t -= {"selfie", "foto_ceken"}
    if "geriye" in t:
        t.discard("yaslanan")
        t.add("oturan")
    if "merdiven" in t:
        t.discard("basamak")
    if "cene" in t and "yaslanan" in t:
        t.discard("yaslanan")
    if "omuz" in t:
        t -= {"sirt", "kameraya"}
        if "yan" in t:
            t = t - {"yan", "omuz"} | {"donup"}
    if "yan" in t and "kameraya" in t:
        t = t - {"yan"} | {"donup"}
    if "yaslanan" in t:
        if "sirt_dayali" in t:
            t = t - {"yaslanan"} | {"korkuluk_sirt" if "korkuluk" in t else "duvar_sirt"}
        elif "korkuluk" in t:
            t = t - {"yaslanan"} | {"korkuluk_on"}
        elif "tezgah" in t:
            t = t - {"yaslanan"} | {"tezgah_yan"}
    if "oturan" in t:
        for yer, yeni in (("yerde", "bagdas"), ("basamak", "basamakta"), ("koltuk", "koltukta"), ("egilme", "one")):
            if yer in t:
                t = t - {yer} | {yeni}
        if t & set(_OTURUS):
            t.discard("oturan")
    if t & (set(_DIKILIS) | {"korkuluk_on", "korkuluk_sirt", "duvar_sirt", "tezgah_yan"}):
        t.discard("ayakta")
    return t


def _tekli(sozler):
    t = _sadelestir(sozler)
    if "ayna" in t:
        return "ayna_selfie"
    if "selfie" in t:
        return "selfie_oturan" if t & ({"oturan"} | set(_OTURUS)) else "selfie"
    if "omuz" in t and "oturan" in t:
        return "oturup_geriye_bakan" if not t - {"omuz", "oturan"} & (set(_GOVDE) | set(_EL)) else None
    govde = [s for s in t if s in _GOVDE]
    eller = [s for s in t if s in _EL]
    if len(eller) > 1 or len(govde) > 1:
        return None
    if not govde:
        return _EL[eller[0]] if eller else None
    govde = govde[0]
    if not eller:
        return _GOVDE[govde]
    el = eller[0]
    if (govde, el) in _BIRLESIK:
        return _BIRLESIK[govde, el]
    return _EL[el] if govde == "ayakta" else None


_KAFILE = {
    "selfie": {2: "selfie_iki", 3: "uclu_selfie", 4: "dortlu_selfie"},
    "tokusturma": {4: "dortlu_bardak"},
    "doldurma": {2: "cay_doldurma", 3: "uclu_cay"},
    "kagit": {3: "kagida_bakma"},
    "omuza_el": {2: "omuza_el"},
    "telefon": {2: "telefona_bakma"},
    "isaret": {2: "uzagi_gosterme"},
    "bank": {3: "bankta_uclu"},
    "basamak": {2: "basamakta_iki", 3: "uclu_basamak", 4: "dortlu_basamak"},
    "yerde": {4: "dortlu_yerde"},
    "korkuluk": {2: "korkulukta_sohbet"},
    "yuruyen": {2: "yan_yana_yuruyus", 3: "uclu_yuruyus", 4: "dortlu_yuruyus"},
    "masada": {2: "masada_sohbet", 3: "uclu_masa", 4: "dortlu_masa"},
    "sohbet": {2: "anlatan_dinleyen", 3: "uclu_anlatan"},
    "birlikte_poz": {2: "omuza_el", 4: "dortlu_poz"},
}


def _cogul(sozler, kac):
    t = set(sozler)
    if t & {"selfie", "ayna"}:
        return _KAFILE["selfie"].get(kac)
    if "bagdas" in t:
        t.add("yerde")
    if "oturan" in t and "sohbet" in t and not t & {"bank", "basamak", "yerde"}:
        t.add("masada")
    for soz, duzenler in _KAFILE.items():
        if soz in t:
            return duzenler.get(kac)
    return None


def istekten_poz(metin, kac_kisi=1):
    """Poz adı; söz yoksa, olumsuzsa ya da sözler tek iskelete sığmıyorsa None."""
    sozler, _ = _sozler(metin)
    return _tekli(sozler) if kac_kisi < 2 else _cogul(sozler, min(kac_kisi, 4))


def poz_sozu_var(metin):
    """İstekte duruş söylenmişse (olumsuz da olsa) soru sorulmaz, kayıtlı seçim eklenmez."""
    evet, hayir = _sozler(metin)
    return any(s in _GOVDE or s in _EL for s in evet | hayir)


def istenmeyen_pozlar(metin):
    _, hayir = _sozler(metin)
    kokler = {_GOVDE.get(s) or _EL.get(s) for s in hayir} - {None}
    aileler = {
        "oturan": ("oturan", "oturup", "masada", "basamakta", "koltukta", "yerde", "geriye", "one_", "bacak", "laptopta", "selfie_oturan"),
        "yuruyen": ("yuruyen",), "selfie": ("selfie", "ayna_selfie"), "yaslanan": ("yaslanan", "duvara", "korkuluga", "tezgaha"),
    }  # fmt: skip
    return kokler | {ad for kok in kokler for ad in TEKLI if ad.startswith(aileler.get(kok, (kok,)))}


def kare_pozlari(metin, kisiler):
    """Her karenin istenen pozu; kisiler karelerdeki kişi sayılarıdır ('ilk fotoğrafta', mekân sayımı ayrılır)."""
    adet = len(kisiler)
    metin = sartlar.son_hali(metin)
    yerler = sartlar.mekan_listesi(metin)
    ozel = {}
    if yerler and adet >= len(yerler):
        ilk = 1 if adet > len(yerler) else 0
        bas, kuyruk = metin.split(":", 1)
        parcalar = [p for p in re.split(r",| ve ", kuyruk) if p.strip(" .!")]
        ozel = {ilk + i: p for i, (_, p) in enumerate(zip(yerler, parcalar))}
        genel = bas
    else:
        genel = []
        for parca in re.split(r"[;:.,]| ve | ama ", metin):
            if uyan := sartlar._SIRA_IZI.search(sade(parca)):
                sira = sartlar._SIRA[uyan[1]]
                no = adet - 1 if sira == -1 else min(sira, adet) - 1
                ozel[no] = f"{ozel[no]}, {parca}" if no in ozel else parca
            else:
                genel.append(parca)
        genel = ", ".join(genel)
    return [
        istekten_poz(ozel[no], kac) if no in ozel and poz_sozu_var(ozel[no]) else istekten_poz(genel, kac)
        for no, kac in enumerate(kisiler)
    ]


def grup_karsiligi(ad, kac):
    """Tek kişilik poz adı (menü, /poz) grup karesinde hangi düzene düşer; karşılığı yoksa None."""
    if kac < 2 or not ad:
        return ad if kac < 2 and ad in TEKLI else None
    if ad in GRUPLAR and ad not in TEKLI:
        return ad
    for on_ek, soz in (
        (("selfie", "ayna_selfie"), "selfie"), (("yuruyen",), "yuruyen"), (("masada", "laptopta"), "masada"),
        (("basamakta",), "basamak"), (("korkuluga",), "korkuluk"), (("yerde",), "yerde"),
        (("telefona",), "telefon"), (("isaret",), "isaret"),
    ):  # fmt: skip
        if ad.startswith(on_ek):
            return _KAFILE[soz].get(min(kac, 4))
    return None


def _oto_izi(*izler):
    return tuple((re.compile(iz), adlar) for iz, adlar in izler)


_OTURMA = re.compile(r"\b(?:sit(?:s|ting)?|seated|perched|slouch\w*|seat)\b|\bon the (?:table|knees)\b|\bat (?:a|the) (?:[\w-]+ )?(?:table|desk)\b")
# oturan kişi için; ilk uyan kazanır, None "iskelet kullanma" demektir
_OTURAN_IZI = _oto_izi(
    (r"selfie", ("selfie_oturan",)),
    (r"(?:look\w*|turn\w*|glanc\w*)[\w\s-]{0,30}over (?:\w+ )?shoulder", ("oturup_geriye_bakan",)),
    (r"cross[- ]legged", ("yerde_bagdas",)),
    (r"legs? crossed|crossed over", ("bacak_bacak_ustune",)),
    (r"writ\w+|notebook", ("masada_yazan",)),
    (r"laptop|typing|keyboard", ("laptopta",)),
    (r"\beat\w*|\bmeal\b|breakfast", ("masada_yemek",)),
    (r"\bread\w*|\bbook\b|newspaper", None),
    (r"chin (?:resting )?(?:on|in) (?:\w+ )?hand|chin resting", ("masada_cene_elde",)),
    (r"(?:table|desk)\b.*\bphone|phone\b.*\b(?:table|desk)", ("masada_telefon",)),
    (r"(?:table|desk)\b.*\b(?:cup|glass|tea|coffee|drink|mug)|(?:cup|glass|tea|coffee|drink|mug)\b.*\b(?:table|desk)", ("masada_bardak",)),
    (r"phone", ("oturan_telefonlu",)),
    (r"\b(?:cup|glass|tea|coffee|drink\w*|sip\w*|mug)\b", ("oturan_bardakli",)),
    (r"backrest", ("oturan_kol_arkalikta",)),
    (r"slouch\w*|sunk back|lean\w* back", ("geriye_yaslanan",)),
    (r"forearms on (?:the |\w+ )?knees|lean\w* forward", ("one_egilen",)),
    (r"forearm\w* (?:still )?on the table", ("masada_kollar",)),
)
# yalnız yer söyleyen sözler: başka bir iş anlatılmıyorsa geçerli
_OTURMA_YERI = _oto_izi(
    (r"\b(?:table|desk)\b", ("masada_kollar",)),
    (r"\b(?:steps?|stairs?)\b", ("basamakta",)),
    (r"\b(?:ground|floor|grass|sand|blanket|rug)\b", ("yerde_bagdas",)),
    (r"\b(?:sofa|couch|armchair)\b", ("koltukta",)),
)
_AYAKTA_IZI = _oto_izi(
    (r"mirror selfie", ("ayna_selfie",)),
    (r"selfie", ("selfie", "selfie", "selfie_yukaridan")),
    (r"side[- ]on\b.*\b(?:shoulder|camera)|profile\b.*\bturn\w* to (?:the )?camera", ("yandan_donup_bakan",)),
    (r"(?:look\w*|turn\w*|glanc\w*)[\w\s-]{0,30}over (?:\w+ )?shoulder", ("omuz_ustunden",)),
    (r"back (?:turned )?to (?:the )?(?:camera|viewer)|back turned|seen from behind|facing away", ("sirti_donuk",)),
    (r"side[- ]on\b|seen in profile|body in profile", ("yandan",)),
    (r"(?:climb\w*|walk\w* (?:up|down))[\w\s]{0,20}(?:stairs?|steps?)\b", ("merdivende",)),
    (r"\b(?:crouch\w*|squat\w*|kneel\w*)", ("comelmis",)),
    (r"cross[- ]legged", ("yerde_bagdas",)),
    (r"rid(?:es|ing) (?:a |the )?(?:bike|bicycle)|\bcycling\b|\brunning\b|\bjumping\b|\bdancing\b|\blying\b", None),
    (r"\b(?:bicycle|bike)\b", ("bisiklet_tutan",)),
    (r"^(?=.*(?:\bwalk|\bstroll|mid[- ]step))(?=.*\bphone\b)", ("yuruyen_telefonlu",)),
    (r"^(?=.*(?:\bwalk|\bstroll|mid[- ]step))(?=.*\bbags?\b)", ("yuruyen_cantali",)),
    (r"^(?=.*(?:\bwalk|\bstroll|mid[- ]step))(?=.*\b(?:cup|glass|tea|coffee|drink)\b)", None),
    (r"\b(?:walk\w*|stroll\w*)|mid[- ]step|\bcrossing the\b", ("yuruyen",)),
    (r"hips against|back(?:s|ed)? (?:resting )?against (?:a |the )?railing|lean\w* back against (?:a |the )?railing", ("korkuluga_sirt",)),
    (r"lean\w*[\w\s]{0,30}\b(?:railing|rail)\b", ("korkuluga_dirsek",)),
    (r"back (?:resting )?against (?:a |the )?wall", ("duvara_sirt",)),
    (r"lean\w*[\w\s]{0,30}\bcounter\b", ("tezgaha_yaslanan",)),
    (r"shoulder against|lean\w*[\w\s]{0,30}(?:against|on (?:a|the) (?:wall|fence|post|tree|car|door))", ("yaslanan",)),
    (r"\bwav(?:es|ing)\b", ("el_sallayan",)),
    (r"\bpoint(?:s|ing) (?:at|to|toward)", ("isaret_eden",)),
    (r"thumbs? up", ("basparmak_kaldiran",)),
    (r"\bshrug", ("omuz_silken",)),
    (r"arms? (?:loosely )?(?:folded|crossed)|(?:folded|crossed) arms|folds? (?:\w+ )?arms|crosses (?:\w+ )?arms", ("kollar_kavusuk",)),
    (r"thumbs? hooked (?:in|into) [\w\s]{0,15}pocket", ("basparmaklar_cepte",)),
    (r"bag strap|bag [\w\s]{0,15}(?:over|on) (?:one|the|\w+) shoulder", ("canta_askili",)),
    (r"back of (?:the |her |his )?neck", ("ense_kasiyan",)),
    (r"hair (?:off|back|behind)|(?:through|adjust\w*|brush\w*|tuck\w*) (?:\w+ )?hair", ("sacini_duzelten",)),
    (r"(?:both )?hands in [\w\s]{0,15}pockets", ("iki_el_cepte",)),
    (r"hand in [\w\s]{0,15}pocket", ("tek_el_cepte",)),
    (r"hands on [\w\s]{0,10}hips", ("iki_el_belde",)),
    (r"hand on [\w\s]{0,10}hip\b", ("el_belde",)),
    (r"hands? (?:held |clasped )?behind (?:the |her |his )?back", ("eller_arkada",)),
    (r"hands? (?:loosely )?clasped in front", ("eller_onde",)),
    (r"chin (?:resting )?(?:on|in) (?:\w+ )?hand", ("dusunen",)),
    (r"(?:on the phone|phone to (?:\w+ )?ear|talking on (?:\w+ )?phone)", ("telefonla_konusan",)),
    (r"(?:taking|takes) (?:a )?(?:photo|picture)|photograph(?:s|ing)\b", ("fotograf_ceken",)),
    (r"\b(?:look\w*|scroll\w*|hold\w*|check\w*|typ\w*)\b[\w\s']{0,20}\bphone", ("telefona_bakan",)),
    (r"shopping bags|carrier bags", ("poset_tasiyan",)),
    (r"(?:holding|holds|carrying) (?:a |the )?(?:hand)?bag", ("canta_elde",)),
    (r"(?:holding|holds|carrying) (?:a |the )?box", ("kutu_tasiyan",)),
    (r"(?:cup|glass|mug) (?:with|in) both hands|both hands (?:around|on) (?:a |the )?(?:cup|glass|mug)", ("bardak_iki_elle",)),
    (r"\b(?:sipp?\w*|drink(?:s|ing))\b", ("bardak_icen",)),
    (r"hold\w* (?:a |the )?(?:[\w-]+ ){0,2}(?:cup|glass|mug|tea|coffee|drink)\b", ("bardak_tutan",)),
    (r"\bread\w*[\w\s]{0,20}(?:book|newspaper|magazine)", ("kitap_okuyan",)),
    (r"reach\w*[\w\s]{0,20}shelf", ("rafa_uzanan",)),
    (r"bend(?:s|ing)\b|bent (?:over|forward|down)", ("egilen",)),
    (r"ankles crossed", ("ayak_caprazli",)),
)
# poz söylenmemiş durağan kare: cep en çok onda bir (10-arastirma.md K9); sözsüz belirsiz kalan pozlar yok (K10, K5)
_DURGUN = ("ayakta",) * 14 + ("el_belde",) * 3 + ("tek_el_cepte",) * 2 + ("ayak_caprazli",)
_DURGUN_OTURAN = ("oturan",) * 3 + ("geriye_yaslanan", "one_egilen")
_GRUP_IZI = _oto_izi(
    (r"selfie", "selfie"),
    (r"clink|raising a (?:tea )?glass", "tokusturma"),
    (r"large sheet|\bmap\b|drawing", "kagit"),
    (r"blanket|picnic", "yerde"),
    (r"bench\b", "bank"),
    (r"railing", "korkuluk"),
    (r"outdoor steps|on the steps", "basamak"),
    (r"walking|strolling", "yuruyen"),
    (r"\btable\b|\bmeal\b", "masada"),
    (r"haul|\bnet\b|\brope\b", None),
    (r"posing|squeez|crowding|bunched", "birlikte_poz"),
    (r"talking|conversation|chat", "sohbet"),
)


def oto_poz(hareket_ingilizce, kac_kisi=1, tohum=0, haric=()):
    """İsteme yazılmış eyleme uyan poz; iskeleti olmayan bir iş anlatılıyorsa None (zorla duruş verilmez)."""
    metin = " ".join(str(hareket_ingilizce or "").lower().split())
    rastgele = random.Random(f"{tohum}")
    if kac_kisi > 1:
        for iz, soz in _GRUP_IZI:
            if iz.search(metin):
                ad = _KAFILE[soz].get(min(kac_kisi, 4)) if soz else None
                return None if ad in haric else ad
        return None
    metin = metin.replace(yonetmen.YARIM_AN, "").strip(" ,.")
    oturuyor = bool(_OTURMA.search(metin)) and not re.search(r"\bstanding\b", metin)
    # "standing by a window" durağan sayılsın: yer sözü duruşu değiştirmez
    govde = re.sub(r"\b(standing|sitting|seated) (?:\w+ )?(?:at|on|in|by|near|beside) [\w\s'-]+", r"\1", metin)
    duragan = not metin or yonetmen.duragan(govde)
    for iz, adlar in (_OTURAN_IZI + (_OTURMA_YERI if duragan else ())) if oturuyor else _AYAKTA_IZI:
        if iz.search(metin):
            ad = rastgele.choice(adlar) if adlar else None
            return None if ad in haric else ad
    if not duragan:
        return None
    havuz = [ad for ad in (_DURGUN_OTURAN if oturuyor else _DURGUN) if ad not in haric]
    return rastgele.choice(havuz) if havuz else None


def kadraj_adi(kadraj_ingilizce):
    """İstemdeki kadraj sözünün kütüphanedeki adı; söz yoksa None."""
    metin = str(kadraj_ingilizce or "").lower()
    if "selfie" in metin:
        return "bel"
    for iz, ad in ((r"close|head[- ]and[- ]shoulders", "yakin"), (r"waist|knees", "bel"), (r"wide|six metres", "uzak"),
                   (r"full[- ](?:length|body)|head to toe|few steps|distance", "boydan")):  # fmt: skip
        if re.search(iz, metin):
            return ad
    return None


def menu():
    """(değer, etiket) listesi: /poz menüsü."""
    return [("oto", "Oto (uygulama seçsin)"), ("kapali", "Kapalı (duruş yalnız yazıyla)")] + [
        (ad, etiket) for ad, (etiket, _) in TEKLI.items()
    ]


def addan(cevap):
    """Ad, menü etiketi ya da Türkçe söz -> 'oto', 'kapali', poz adı ya da None."""
    duz = " ".join(sade(str(cevap)).split())
    if duz in ("oto", "kapali") or duz in ADLAR:
        return duz
    for ad, etiket in ETIKETLER.items():
        if sade(etiket) == duz:
            return ad
    return istekten_poz(str(cevap))
