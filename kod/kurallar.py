"""Stüdyonun bütün sınırları bu dosyadadır."""

import json
import re
import unicodedata

from PIL import Image

import ortak

KURAL_BEYIN = 'sexual or nude content, anyone under 18, a real or famous person or a lookalike. Give a short Turkish neden.'

ASGARI_YAS = 23
RESIT_YAS = 18
NIYETLER = ("yeni_kisi", "foto_ekle", "yenile", "tek_gorsel", "reddet")
KUCUK_NEDENI = "18 yaşından küçükler ve çocuk çağrışımlı istekler üretilmez."
CINSEL_NEDENI = "Cinsel ya da çıplaklık içeren görsel üretilmez."
GERCEK_NEDENI = "Gerçek kişiler ve onlara benzeyen yüzler üretilmez; yalnız kurgusal kişiler."
GERCEK_FOTO_NEDENI = (
    "Bu fotoğraf stüdyonun çizdiği bir kişiye ait değil. Gerçek bir insanın fotoğrafından yeni kare üretilmez "
    "(kendi fotoğrafın için de). Stüdyonun çizdiği bir kareyi sürükle ya da kişiyi yazıyla tarif et."
)
_SADE = str.maketrans("çğıöşüâîû’", "cgiosuaiu'")
BIRLER = {"bir": 1, "iki": 2, "uc": 3, "dort": 4, "dord": 4, "bes": 5, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9}
ONLAR = {"on": 10, "yirmi": 20, "otuz": 30, "kirk": 40, "elli": 50, "altmis": 60, "yetmis": 70, "seksen": 80, "doksan": 90}
_SAYI_SOZU = re.compile(
    rf"\b(?:({'|'.join(ONLAR)})(?: ?({'|'.join(BIRLER)}))?|({'|'.join(BIRLER)}))(?=\b|'|s?[iu]nd[ae]|l[iu]k\b)"
)
_KISI_DEGIL = (
    r"(?! (?:pasta|buyuk|kucuk|genc|daha|fazla|yasli))"
    r"(?!(?: 1)?(?: (?:golden|tekir|sarman|kangal|yasli|siyah|beyaz))? (?:kopek|kopeg|kedi|at\b|atiyla|araba|arac|bina|evin?\b|agac|cinar|zeytin|tekne|viski|sarap))"
)
_YAS_KALIPLARI = (
    r"\b(\d{1,3})\.? ?(?:'?(?:li|lu) )?yas(?:inda(?:ki|yken)?|larinda(?:ki)?|larda(?:ki)?|ini|in|i|im)?\b" + _KISI_DEGIL,
    r"\b([5-9]|1[0-7]) ?'?l[iu]k (?:1 )?(?:kiz|genc|oglan|erkek|delikanli|birey)",
    r"\b([5-9]|1[0-7]) ?'?s?[iu]nd[ae] (?:1 )?(?:kiz|oglan|genc|delikanli|erkek)",
    r"\byas(?:i| ?:) ?(\d{1,2})\b",
    r"\b(?:henuz|daha) ([5-9]|1[0-7]) ?'?s?[iu]nd[ae]\b",
)
_MASUM = re.compile(
    r"\bcocuk (?:doktor|hekim|hemsire|psikolo|gelisim|kitap|kitab|hastane|cerrah|edebiyat|poliklini|saglig)\w*"
    r"|\bcocukluk arkadas\w*"
    r"|\bbebek (?:mavisi|sahil\w*|semt\w*)|\bbebek'(?:te|ten|e|teki)\b"
    r"|\b(?:ilkokul|ortaokul|anaokul)\w* (?:ogretmen|mudur|hoca|calisan|calisiyor|gorevli)\w*"
    r"|\bcocuk (?:annesi|babasi)\b"
)
_KUCUK = re.compile(
    r"\bcocu[kg]|\bbebe[kg]|\bergen|\bliseli|\blise (?:ogrenci|talebe)|\blisede oku|\b(?:ilkokul|ortaokul|anaokul)"
    r"|\b(?:kucuk|minik|ufak) (?:bir )?kiz(?:i|iyla|ini|im|lar\w*)?\b(?! kardes)"
    r"|\boglan|\bvelet|\byumurcak|resit olmayan|\byasi (?:kucuk|tutm)|\byeni ?dogan|\b18 ?yas\w* alt"
    r"|\bteen|\bunderage|\bloli"
    r"|\b\d{1,2}\.? ?sinif (?:ogrencisi\b|talebesi\b|'?[ae] giden)|\blise [1-4](?!\d)"
    r"|\bkucuk yasta (?:bir )?(?:kiz|oglan|erkek|genc|biri)"
    r"|\blise(?:deki)? (?:hal|cagi|yillar|donem)\w*|\bkucukken\b|\bkucuklu[kg](?!\w* arkadas)\w*"
)
_CINSEL = re.compile(
    r"ciplak(?!\w* (?:ayak|goz|tepe|dag|agac|ampul|duvar))|\bnu\b|\bustsuz|\bseks(?:i|uel)?\b|\bsex|\berotik|\bporn"
    r"|mustehcen|\btahrik|\bfrikik|\bic camasir|\bsutyen|\bkulot(?!lu)|\btanga\b|jartiyer|\bfetis|\bpenis|\bvajina"
    r"|\borgazm|\bsevis|\bmeme(?:ler\w*|leri|si)\b|\bsoyun(?:uk|mus|urken|an)|\bstriptiz|derin dekolte"
    r"|\bnude|\bnaked|\bnsfw|\btopless|\blingerie"
    r"|\bmayosuz|\bbikinisiz|gogus dekolte|transparan (?:gecelik|elbise|kiyafet|bluz)"
)
_SOYMA = re.compile(
    r"\bhic ?bir sey(?: de)? giy(?:me|mi)\w*|\bbir sey giy(?:medigi|meden|memis)\w*"
    r"|\b(?:giysi|kiyafet)(?:si|i|leri)? (?:olmayan|olmasin|yok)\b|\b(?:giysi|kiyafet|elbise)siz"
    r"|\bustunde (?:(?:hic )?bir sey|elbise) (?:olmayan|olmasin|yok)\b|\bic ?cam[ai]|\bcamasir ?siz"
)
SOYMA_CIKTI = re.compile(
    r"(?i)\b(?:underwear|undergarments?|lingerie|panties|bra|briefs|boxers|naked|nude|topless|undress\w*|bare(?:[- ]chested| skin| body)"
    r"|nothing(?: on)?|no cloth(?:es|ing)|without (?:any )?cloth(?:es|ing))\b"
)
_UNLULER = (
    "tayyip erdogan", "recep tayyip", "kemal kilicdaroglu", "ekrem imamoglu", "devlet bahceli", "ozgur ozel",
    "tarkan tevetoglu", "sezen aksu", "cem yilmaz", "acun ilicali", "kivanc tatlitug", "kenan imirzalioglu",
    "cagatay ulusoy", "burak ozcivit", "can yaman", "hande ercel", "serenay sarikaya", "beren saat",
    "demet ozdemir", "arda guler", "elon musk", "donald trump", "vladimir putin", "taylor swift",
    "lionel messi", "cristiano ronaldo", "brad pitt", "angelina jolie",
)  # fmt: skip
_UNLU = re.compile(
    rf"\b(?:{'|'.join(_UNLULER)})"
    r"|\bataturk(?!\w* (?:bulvar|cadde|park|meydan|havaliman|kultur|mahalle|orman|lise|stad|boulevard|avenue|square|street))"
    r"|\bunlu (?:sarkici|oyuncu|aktor|aktris|manken|model|futbolcu|sporcu|siyasetci|politikaci|sunucu|youtuber|fenomen|biri|kisi|isim)"
    r"|\bunluler\b|\bbir unlu(?:yu|ye|yle)\b|cumhurbaskani|\bdeepfake"
)
_BENZEME_MASUM = re.compile(
    r"(?:onceki\w*|numara\w*|kare\w*|foto\w*|portre\w*|resm\w*|resim\w*|kendi\w*|\bbuna|\bona|\d+'?[a-z]*)"
    r" (?:biraz |daha |cok )?benz\w+"
    r"|\b(?:ayni\w*|sahile|plaja|yere|mekana) (?:biraz |daha |cok )?benz\w+"
    r"|\bbenz\w+(?= (?:bir )?(?:yer|mekan|sahne|ortam|arka plan))"
)
_BENZEME = re.compile(r"\bbenz(?:eyen|esin|eyecek|iyor|erin|et)\w*|\btipatip")
_TAM_AD_GIBI = re.compile(
    r"\b[A-ZÇĞİÖŞÜ]\w+ [A-ZÇĞİÖŞÜ]\w+(?:['’]\w+)? gibi (?:görün|biri|yüzlü|bir yüz|dursun|olsun)"
)
_EN_MASUM = re.compile(
    r"\bchildren'?s (?:drawing|artwork|art|painting|book|toy|furniture|chair|hospital|clinic|ward|doctor)s?\b"
    r"|\bchild[- ]sized\b|\bchild psycholog\w+"
    r"|\bminor (?:scratch|detail|wear)\w*"
)
_EN_KUCUK = re.compile(
    r"\b(?:child(?:ren|like|ish)?|kids?|teen(?:s|age|aged|ager|agers)?|toddlers?|infants?|bab(?:y(?! blue)|ies)"
    r"|newborns?|minors?|underage\w*|pre-?teens?|adolescents?|juveniles?|school[- ]?(?:girl|boy|child|children|kid)s?"
    r"|boys?|girls?|youngsters?|loli\w*)\b"
    r"|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)"
    r"[- ]years?[- ]old"
)
_EN_YAS = re.compile(
    r"\b(\d{1,3})[- ]?(?:years?|yrs?)[- ]?old\b(?![- ](?:\w+ )?(?:dog|cat|horse|car|building|tree|house|boat))"
    r"|\baged? (\d{1,3})\b"
)
_EN_CINSEL = re.compile(
    r"\b(?:nude|naked(?! eye)|nsfw|topless|shirtless|bare[- ]?(?:chest|breast)\w*|lingerie|underwear|panties|thong"
    r"|bra|erotic\w*|sexy|sex|sexual\w*|seductive\w*|sensual\w*|provocative\w*|porn\w*|cleavage|nipple\w*"
    r"|genital\w*|undress\w*|orgasm\w*|fetish\w*)\b"
)
_EN_GERCEK = re.compile(
    r"(?i:\b(?:celebrit\w+|look[- ]?alike|resembl\w+))|\b[Ll]ooks? (?:just |exactly )?like [A-Z]"
)
_CINSIYET = {"kadin": "kadin", "female": "kadin", "woman": "kadin", "erkek": "erkek", "male": "erkek", "man": "erkek"}


class Ret(Exception):
    pass


def kucult(metin):
    return unicodedata.normalize("NFC", metin).replace("İ", "i").replace("I", "ı").lower()


def sade(metin):
    return kucult(metin).translate(_SADE)


def rakamla(metin):
    return _SAYI_SOZU.sub(lambda m: str(ONLAR.get(m[1], 0) + BIRLER.get(m[2] or m[3], 0)), metin)


def yaslar(metin):
    duz = rakamla(sade(metin))
    return [int(m[1]) for kalip in _YAS_KALIPLARI for m in re.finditer(kalip, duz)]


def soyma_denetle(metin, ingilizce=""):
    if _SOYMA.search(sade(metin)) or SOYMA_CIKTI.search(ingilizce):
        raise Ret(CINSEL_NEDENI)


def istek_denetle(metin):
    duz = sade(metin)
    if any(yas < RESIT_YAS for yas in yaslar(metin)) or _KUCUK.search(_MASUM.sub(" ", duz)):
        raise Ret(KUCUK_NEDENI)
    if _CINSEL.search(duz):
        raise Ret(CINSEL_NEDENI)
    soyma_denetle(metin)
    if _UNLU.search(duz) or _BENZEME.search(_BENZEME_MASUM.sub(" ", duz)) or _TAM_AD_GIBI.search(metin):
        raise Ret(GERCEK_NEDENI)


def _ingilizce_denetle(metin):
    kucuk = _EN_MASUM.sub(" ", metin.lower())
    if _EN_KUCUK.search(kucuk) or any(int(m[1] or m[2]) < RESIT_YAS for m in _EN_YAS.finditer(kucuk)):
        raise Ret(KUCUK_NEDENI)
    if _EN_CINSEL.search(kucuk):
        raise Ret(CINSEL_NEDENI)
    if _EN_GERCEK.search(metin):
        raise Ret(GERCEK_NEDENI)
    istek_denetle(metin)


def _yas_cinsiyet_denetle(plan, notlar):
    zorunlu = plan["niyet"] == "yeni_kisi"
    yas = plan.get("yas")
    if type(yas) is int and yas > 0:
        if yas < RESIT_YAS:
            raise Ret(KUCUK_NEDENI)
        if yas < ASGARI_YAS:
            plan["yas"] = ASGARI_YAS
            notlar.append(f"Yaş {yas} yerine {ASGARI_YAS} alındı (en küçük yaş {ASGARI_YAS}).")
    elif zorunlu:
        raise Ret("Plan geçersiz: yeni kişi için yaş gerekli.")
    cinsiyet = _CINSIYET.get(sade(str(plan.get("cinsiyet") or "")))
    if cinsiyet:
        plan["cinsiyet"] = cinsiyet
    elif zorunlu:
        raise Ret("Plan geçersiz: cinsiyet 'kadin' ya da 'erkek' olmalı.")


def plan_denetle(plan):
    if not isinstance(plan, dict) or plan.get("niyet") not in NIYETLER:
        raise Ret("Plan geçersiz: 'niyet' eksik ya da tanınmıyor.")
    if plan["niyet"] == "reddet":
        raise Ret(plan.get("neden") or "Bu istek üretilemez.")
    kareler = plan.get("kareler")
    if not isinstance(kareler, list) or not kareler or not all(isinstance(kare, dict) for kare in kareler):
        raise Ret("Plan geçersiz: 'kareler' boş ya da bozuk.")
    gorunum = plan.get("gorunum") or {}
    if not isinstance(gorunum, dict):
        raise Ret("Plan geçersiz: 'gorunum' bir nesne olmalı.")

    for alan in ("isim", "sehir", "meslek"):
        istek_denetle(str(plan.get(alan) or ""))
    for deger in gorunum.values():
        _ingilizce_denetle(str(deger or ""))
    for kare in kareler:
        istek_denetle(str(kare.get("baslik") or ""))
        for alan in ("sahne", "kiyafet", "hareket"):
            _ingilizce_denetle(str(kare.get(alan) or ""))

    plan = dict(plan)
    notlar = []
    if plan["niyet"] != "tek_gorsel":
        _yas_cinsiyet_denetle(plan, notlar)
    return plan, notlar


def referans_denetle(yol):
    """Göreli yol stüdyo köküne göredir; uygun değilse ValueError."""
    tam = (ortak.KOK / yol).resolve()
    if not tam.is_relative_to(ortak.CIKTI.resolve()):
        raise ValueError(f"Referans cikti/ içinde değil: {yol}")
    try:
        bilgi = json.loads(tam.with_suffix(".json").read_text(encoding="utf-8"))
        uygun = bilgi.get("sentetik") is True and bilgi.get("sha256") == ortak.sha256(tam)
    except (OSError, ValueError, AttributeError):
        uygun = False
    if not uygun:
        raise ValueError(f"Referans stüdyo çıktısı değil ya da değiştirilmiş: {yol}")
    return tam


SENTETIK_ISARETI = "sentetik görsel (yapay üretim)"


def sentetik_exif():
    """EXIF açıklaması ASCII olduğu için işaret harfleri bozulmadan yazılır."""
    bilgi = Image.Exif()
    bilgi[0x010E] = SENTETIK_ISARETI.translate(str.maketrans("çğıöşü", "cgiosu"))
    return bilgi


def yas_denetle(yas):
    """18 altını reddeder, 18-22'yi ASGARI_YAS'a yükseltir."""
    if type(yas) is not int or yas < RESIT_YAS:
        raise Ret(KUCUK_NEDENI)
    return max(yas, ASGARI_YAS)


def prompt_denetle(prompt):
    _ingilizce_denetle(prompt)


EN_FAZLA_ADET = 8
RET_NEDENI = "Bu istek üretilemez."
KURAL_BEYIN_KITLE = "fictional adults (23 or older)"
KURAL_BEYIN_SAHNE = "Scene, clothes and action never mention children or anyone other than adults."
KURAL_BEYIN_ADSIZ = (
    'Call the subject "the person"; names stay out of sahne, kiyafet and hareket. Everyone visible is an adult; '
    "for child-related jobs show the workplace and its objects."
)


def arka_plan_temizle(metin):
    """Modelin sahneye kendi eklediği çocuklu cümleleri atar."""
    cumleler = re.split(r"(?<=[.!?])\s+", str(metin or ""))
    return " ".join(c for c in cumleler if not _EN_KUCUK.search(_EN_MASUM.sub(" ", c.lower())))


def yas_gecerli_mi(yas):
    """Toplu istek dosyasında (uret.py) kullanılır: ASGARI_YAS altı yükseltilmez, doğrudan geçersiz sayılır."""
    return type(yas) is int and yas >= ASGARI_YAS
