"""Stüdyonun kuralları: sınırlar ve sonucu değiştiren söz, liste, eşik ve sayılar bu dosyadadır.

  Bölüm                        Adı şöyle başlayanlar
  1  SINIRLAR                  yaş, içerik ve gerçek kişi sınırları (dosyanın en başı)
  2  İSTEĞİ ANLAMA             ANLA_ SECIM_ SART_ ATIF_ ESLIK_ TARIF_
  3  PLAN YAZARI               YAZAR_
  4  KİŞİ VE PROMPT            KISI_
  5  POZ, SENARYO VE ÇEKİM     POZ_ SENARYO_ YONETMEN_ CEKIM_
  6  IŞIK VE HAVA              ISIK_
  7  ÇİZİM VE YÜZ              CIZIM_ URET_ YUZ_ AKTAR_ REFERANS_
  8  KAMERA VE SON İŞLEM       KAMERA_ DOGAL_
  9  VARSAYILAN AYARLAR        VARSAYILAN_AYARLAR

Bir şeyi değiştirmek için: fotoğrafın yanındaki .json dosyasındaki "prompt" sözünden bir parça alıp burada aratın.
{köşeli parantez} içindekiler çalışırken doldurulur, adlarını değiştirmeyin. Bu değerleri uygulayan kod kod/
altındaki modüllerdedir. Yeni bir söz ya da sayı da buraya yazılır (testler/test_tek_yer.py denetler).
"""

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


# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 2 · İSTEĞİ ANLAMA: Türkçe cümleden ne okunduğu, eksikte ne sorulduğu
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════

# ── Sorular, seçenekler ve cümlede neyin yazılı sayıldığı  (kod/netles.py)
ANLA_UZUN_ISTEK = 14
ANLA_EN_FAZLA_KISI = 12
ANLA_MESLEKLER = (
    "doktor|hekim|muhendis|mimar|ogretmen|hemsire|avukat|asci|sef|garson|sofor|ressam|muzisyen|fotografci|ciftci|balikci|kasap|berber|"
    "kuafor|terzi|marangoz|pilot|polis|itfaiyeci|muhasebeci|yazilimci|tasarimci|veteriner|eczaci|disci|akademisyen|memur|esnaf|"
    "firinci|pastaci|barista|gazeteci|yazar|sair|oyuncu|dansci|antrenor|psikolog|diyetisyen|fizyoterapist|manav|bahcivan|comlekci|"
    "demirci|kuyumcu|saatci|sanatci|grafiker|editor|rehber|kaptan|tamirci|boyaci|elektrikci"
)
ANLA_YANINDAKI = re.compile(
    r"\b(?:(?:kiz|erkek) )?(?:arkadas\w*|dostu\w*|ablasi\w*|abisi\w*|annesi\w*|babasi\w*|esi(?:yle)?\b|kardesi\w*|sevgilisi\w*|nisanlisi\w*|karisi\w*|kocasi\w*)"
    r"|\byaninda\w*(?: [a-z]+){0,3}"
)
# kimse anılmasa da kişiyi gösteren sözler: "ablasıyla", "köpeğiyle"
ANLA_BIRLIKTE = re.compile(
    r"\b(?:arkadas|dost|abla|abi|anne|baba|es|kardes|sevgili|nisanli|kari|koca|aile)\w*(?:iyla|iyle|ile)\b"
    r"|\b(?:kopegiyle|kopegini|kedisiyle|kedisini|bisikletiyle|gitariyla|cantasiyla|bavuluyla|semsiyesiyle|atiyla)\b"
)
ANLA_KADIN_ADI = set("ayse fatma zeynep elif selin merve esra ece burcu ipek nazli gizem sevgi emine hatice melek buse irem naz defne ceren pinar sibel yasemin seda".split())
ANLA_ERKEK_ADI = set("mehmet mustafa ahmet hasan huseyin mert emre burak kerem arda eren kaan onur serkan murat omer yusuf ibrahim volkan tolga efe berk".split())
ANLA_SESLI = r"(?:oku|yuru|uyu|bekle|izle|dinle|sula|topla|salla|tasi|temizle|oyna|gulumse|dinle)(?:yor|yan\b|yen\b|rken|sun\b|sin\b|yarak|yerek|yup\b|yip\b|mak\b|mek\b|ma\b|me\b|mis\b)"
ANLA_SESSIZ = (
    r"(?:otur|dur|kos|konus|calis|yaz|pisir|dinlen|uzan|yaslan|egil|tirman|gez|dolas|saril|yap|bak|gul|cek|cal|tut|ver|sur|bin|yuz)"
    r"(?:[iu]?yor|[ae]n\b|[iuae]?rken|sun\b|sin\b|[ae]rek|arak\b|[iu]p\b|mak\b|mek\b|ma\b|me\b|mis\b)"
)
ANLA_EYLEM = re.compile(
    rf"\b(?:{ANLA_SESLI}|{ANLA_SESSIZ}|ic(?:iyor|en\b|erken|sin\b|erek|mek\b)|yiyor|yiyen|yesin\b|yerken|yemek\b|ciz(?:iyor|en\b|erken)|al(?:iyor|irken))"
    r"|\b(?:selfie|ozcekim|piknik|kahvalti|alisveris|yoga|meditasyon|antrenman|mola|sohbet|dans|yuruyus|gezinti|poz(?!itif))\w*|\bkosu\b"
    r"|\b\w{3,}(?:arken|erken)\b|\b[a-z]{3,}ing\b"
)
ANLA_YOR = re.compile(r"\b(?!isti|diy|olu|gorun|benzi|yasi|anli|bili|soylu|dusun|sevi|yagi|bati|dogu|esi|aki)[a-z]{2,}(?:yor(?:ken|lar|du|sun)?|[iu]yo)\b")
# öznesi hayvan olan cümle: "koşan köpek"; "köpek gezdiriyor" ve "kedisiyle" insanlıdır
ANLA_HAYVAN = re.compile(r"\b(?:kedi|kopek|kus|at|inek|koyun|keci|tavsan|balik|ayi|tilki|kurt|aslan|sincap|marti|guvercin|kelebek)(?:ler|lar)?\b(?! (?:gezdir|sev|besl|oksa|ile\b|bin))")
ANLA_YERLER = (
    "park(?!a (?:giy|ile)|ayla|ali|a$)|kafe|cafe|kahveci|kahvehane|cay bahces|cay ocag|ev|salon|mutfa[kg]|oda|balkon|teras|bahce|sahil|deniz|plaj|kumsal|iskele|liman|"
    "vapur|feribot|tekne|gemi|soka[kg]|cadde|meydan|carsi|pazar(?! (?:gun|sabah|aksam|tesi))|market|magaza|dukkan|avm|ofis|is yeri|buro|sirket|"
    "kampus|universite|okul|sinif|kutuphane|kitapci|muze|galeri|sergi|sinema|tiyatro|restoran|restaurant|lokanta|meyhane|bar|pub|firin|"
    "pastane|atolye|studyo|spor salon|havuz|stadyum|saha|hastane|klinik|eczane|kuafor|berber|tren|istasyon|gar|otogar|otobus|metro|tramvay|"
    "araba|arac|taksi|havaalani|havaliman|ucak|otel|orman|dag|gol|nehir|dere|irmak|kopru|kale|saray|tarla|bag|koy(?=de|e\\b|unde|deki)|yayla|kir|bank|koltu[kg]|"
    "masa|yata[kg]|kanepe|dura[kg]|merdiven|pencere|kapi|avlu|cati|sahne|festival|dugun|konser|fuar|kapadokya|bogaz|galata|taksim"
)
ANLA_YER_EKI = r"(?:s[iu])?(?:'?n?[dt][ae]n|'?n?[dt][ae](?:ki)?|'?y?[ae]|[iu]n[dt]?[ae]?n?(?:ki)?|l[ae]r(?:[iu]n?)?(?:[dt][ae])?|[iu])?(?![a-z])"
ANLA_BEDEN = r"(?:el|ust|uzer|yan|bas|boyn|sirt|kucag|yuz|goz|sac|ayag|icer|ic|hal|sira|zaman|dis|ara|son|yas|civar|hakk|tarz|sekl|bicim|tad)"
ANLA_BELIRSIZ_YER = re.compile(rf"\b[a-z]+'(?:[dt][ae])(?:ki)?\b|\b(?!{ANLA_BEDEN}(?:[iu]|s[iu]|l)?n?d[ae]\b)[a-z]{{2,}}[iu]nd[ae]\b")
ANLA_PORTRE = re.compile(r"\b(?:portre\w*|vesikalik|yuz (?:yakin\w*|cekim\w*))\b")
ANLA_ZAMAN = re.compile(r"\b(?:sabah\w*|ogle\w*|ikindi\w*|aksam\w*|gece\w*|gun ?batim\w*|gun ?dogum\w*|safak|gunesli|yagmur\w*|karli|kar yag\w*|bulutlu|sisli|gunduz)\b")
ANLA_YAS_SOZU = re.compile(r"\b(?:genc\w*|yasli\w*|orta yas\w*|[a-z]+l[iu] yas\w*)\b")
ANLA_SAYILI_KISI = re.compile(r"\btek (?:basina|kisi)|\byalniz basina|\b[1-9] (?:[a-z]+ )?(?:kisi|arkadas|dost)|\bcift\b")
ANLA_COGUL_ARKADAS = re.compile(r"\b(?:arkadas|dost)\w*(?:lar|ler)")
ANLA_INSANSIZ = re.compile(r"\b(?:manzara\w*|insansiz|kimse (?:olmasin|yok)|insan (?:olmasin|yok)|naturmort|sadece (?:manzara|nesne|yemek|mekan)|bos (?:bir )?(?:sokak|oda|park|masa|sahil|bank|yol|kafe))")
ANLA_GORSEL = re.compile(r"\b(?:fotografi|resmi|gorseli|cizimi)\b")
ANLA_DUZENLEME = re.compile(r"^\s*duzenle|\b(?:sil|kaldir)\b")
ANLA_YENIDEN_NE = re.compile(r"\d|\b(?:numara|kare|foto|resm|bunu|onu)\w*")
ANLA_YENI_BELLI = re.compile(r"\b(?:bir|yeni|baska|farkli)\b")
ANLA_KIM = (("bir kadın", "Kadın"), ("bir erkek", "Erkek"))
ANLA_YASLAR = (("26 yaşında", "23-30"), ("36 yaşında", "30-45"), ("52 yaşında", "45 üstü"))
ANLA_MESAFE = {"yakın çekim": "yakin", "belden yukarı": "bel", "boydan": "boydan", "uzaktan geniş açı": "uzak"}
ANLA_KALABALIK = {"tek başına": "1", "yanında bir arkadaşı": "2", "yanında iki arkadaşı": "3", "yanında üç arkadaşı": "4"}
ANLA_YER_EYLEME_GORE = (
    (r"kitap|dergi|gazete|\boku", ("parkta", "kafede", "evde", "kütüphanede")),
    (r"yemek yap|pisir", ("evde mutfakta", "bahçede", "restoran mutfağında")),
    (r"\b(?:cay|kahve)\b|\bic(?:iyor|en|sin|erken)", ("kafede", "çay bahçesinde", "evde", "sahilde")),
    (r"yiyor|yiyen|yemek|kahvalti", ("evde", "restoranda", "kafede", "parkta")),
    (r"yuru|\bkos[ua]", ("parkta", "sahilde", "caddede", "orman yolunda")),
    (r"calis|laptop|bilgisayar|ders", ("ofiste", "kafede", "evde", "kütüphanede")),
    (r"spor|yoga|antrenman|egzersiz", ("spor salonunda", "parkta", "sahilde", "evde")),
    (r"gitar|keman|piyano|baglama|\bsaz\b|muzik", ("evde", "parkta", "sahilde", "stüdyoda")),
    (r"alisveris", ("çarşıda", "pazarda", "markette", "mağazada")),
    (r"tuval|resim yap|boyuyor", ("atölyede", "parkta", "evde")),
    (r"kopek|bisiklet", ("parkta", "sahilde", "sokakta")),
)
ANLA_YER_GENEL = ("parkta", "kafede", "evde", "sahilde", "sokakta")
ANLA_EYLEM_YERE_GORE = (
    (r"\bpark|bahce|orman", ("bankta kitap okuyor", "yürüyüş yapıyor", "bankta oturuyor", "köpeğini gezdiriyor")),
    (r"kafe|cafe|cay bahces|kahve(?:ci|hane)|restoran|lokanta", ("kahve içiyor", "kitap okuyor", "bilgisayarda çalışıyor", "arkadaşıyla sohbet ediyor")),
    (r"\bev(?:de|i)\b|salon|mutfak|\boda|balkon|koltuk", ("kahve içiyor", "kitap okuyor", "yemek yapıyor", "koltukta oturuyor")),
    (r"sahil|deniz|plaj|iskele|vapur", ("yürüyor", "çay içiyor", "bankta oturuyor", "selfie çekiyor")),
    (r"ofis|is yeri|buro", ("bilgisayarda çalışıyor", "kahve molası veriyor", "not alıyor", "arkadaşıyla sohbet ediyor")),
)
ANLA_EYLEM_GENEL = ("ayakta kameraya bakıyor", "oturuyor", "yürüyor", "selfie çekiyor")
ANLA_NESNEDEN = (
    (r"kitap", "kitap okuyor"), (r"\bkahve\b", "kahve içiyor"), (r"\bcay\b", "çay içiyor"), (r"gitar", "gitar çalıyor"),
    (r"bisiklet", "bisiklete biniyor"), (r"kopek", "köpeğini gezdiriyor"), (r"laptop|bilgisayar", "bilgisayarda çalışıyor"),
    (r"telefon", "telefonuna bakıyor"),
)

# Cümlede kişi sayılan sözler (kök) ve alabildikleri ekler
ANLA_SOZ_EKLERI = "lar|ler|imiz|umuz|miz|muz|sini|sinin|si|nin|nun|in|un|yi|yu|ye|ya|yle|yla|le|la|den|dan|de|da|li|lik|m|i|u|e|a"
ANLA_KADIN_SOZLERI = "kadin|kiz|abla|hatun|hanimefendi|hanim|teyze|bayan|anne|nine|anneanne|babaanne|yenge|gelin|woman|girl|lady"
ANLA_ERKEK_SOZLERI = "erkek|adam|abi(?!ye)|amca|dayi|herif|beyefendi|bey|delikanli|baba(?!anne)|dede|damat|man|guy"
ANLA_KISI_SOZLERI = "kisi|insan|biri|birisi|genc|yasli|model|karakter|turist|cift(?! (?:ayakkabi|corap|eldiven))|ogrenci|emekli|sporcu|usta|person"
ANLA_CIFT = r"\bcift\b(?! (?:ayakkabi|corap|eldiven))"
ANLA_IC_SEHIRLER = "ankara bursa eskisehir konya adana gaziantep kayseri mardin diyarbakir edirne sivas erzurum"

# Eksik sorulurken sunulan seçenekler (seçilen söz isteğe aynen eklenir)
ANLA_KIMSE_YOK = "Hayır, kimse olmasın"
ANLA_SEHIR_SECENEKLERI = ("İstanbul", "İzmir", "Ankara", "Antalya")
ANLA_MESLEK_SECENEKLERI = ("mimar", "öğretmen", "doktor", "mühendis")
ANLA_TEMA_SECENEKLERI = ("hafta sonu", "iş günü", "tatil günü", "akşam")
ANLA_RENK_SECENEKLERI = ("siyah", "beyaz", "kırmızı", "mavi", "yeşil")
ANLA_BOY_SECENEKLERI = ("diz üstü", "diz boyu", "diz altı", "uzun")
ANLA_KAC_ARKADAS = (("yanında bir arkadaşı", "1"), ("yanında iki arkadaşı", "2"), ("yanında üç arkadaşı", "3"))
ANLA_MESAFE_ADLARI = ("Yakından", "Belden", "Boydan", "Uzaktan")
ANLA_SAATLER = (("sabah", "Sabah"), ("öğle güneşinde", "Öğle"), ("akşamüstü", "Akşamüstü"), ("gece", "Gece"))
ANLA_YANINDA = (("tek başına", "Tek başına"), ("yanında bir arkadaşı", "Bir arkadaşı"), ("yanında iki arkadaşı", "İki arkadaşı"))
ANLA_GIYSI_ADLARI = {"tisort": "Tişört", "gomlek": "Gömlek", "hirka": "Hırka"}
ANLA_EN_COK_EYLEM = 5
ANLA_YENI_KADIN = "yeni bir kadın"
ANLA_YENI_ERKEK = "yeni bir erkek"

# ── Yer, mesafe, renk ve boy seçimleri; 'son resim' sözleri  (kod/secim.py)
SECIM_MESAFELER = {
    "yakin": "a close-up shot",
    "bel": "a waist-up shot from a few steps away",
    "boydan": "a full-length shot, head to toe",
    "uzak": "a wide shot from about six metres away, the whole body small in the frame with the place all around",
}
SECIM_MESAFE_SOZU = re.compile(r"\b(?:yakin cekim|yakindan|selfie|ozcekim)")
SECIM_SON_RESIM = re.compile(r"\b(?:(?:en )?son|az onceki|onceki) (?:cizilen )?(?:resim|resm|foto|fotograf|kare)\w*")
SECIM_YENILE = re.compile(r"\b(?:yeniden|tekrar|yenile|bastan)\b")
SECIM_DEGISIKLIK = re.compile(r"\b(?:duzenle\w*|degistir\w*|olsun|olmasin|sil|kaldir|rengi\w*)\b")
SECIM_MEKANLAR = (("kafede", "a small cafe"), ("parkta", "a city park"), ("evde", "a living room at home"), ("sahilde", "a seaside promenade"))
SECIM_RENKLER = {"siyah": "black", "beyaz": "white", "kırmızı": "red", "mavi": "blue", "yeşil": "green"}
SECIM_BOYLAR = {"diz üstü": "above the knee", "diz boyu": "knee length", "diz altı": "below the knee", "uzun": "ankle length"}
# sözün kökü: boyu da sorulsun mu
SECIM_GIYSILER = {
    "elbise": True, "etek": True, "tisort": False, "gomlek": False, "kazak": False, "mont": False, "ceket": False,
    "pantolon": False, "palto": False, "hirka": False, "sweatshirt": False,
}
SECIM_RENK_SOZU = re.compile(
    r"\b(?:kirmizi|mavi|siyah|beyaz|yesil|sari|mor|pembe|turuncu|gri|kahverengi|lacivert|bordo|bej|krem|haki|turkuaz"
    r"|desenli|cizgili|cicekli|kareli|renkli|kot)\b"
)
SECIM_BOY_SOZU = re.compile(r"\b(?:kisa|uzun|mini|midi|maksi|maxi|diz|bilek)")

SECIM_RENGIN_YAZILISI = "{renk} in colour"
SECIM_GIYSI_YOK = "clothes"
SECIM_BASTAKI_EK = r"(?i)^(?:de|da|deki|daki)\b\s*"

# ── İstenen her ayrıntının prompt'a zorunlu yazılması, olumsuz sözler  (kod/sartlar.py)
SART_TURLER = ("ozellik", "kiyafet", "mekan", "eylem", "ifade", "esya", "isik", "kadraj")
SART_SEMA = {
    "type": "array",
    "maxItems": 14,
    "items": {
        "type": "object",
        "properties": {
            "soz": {"type": "string"},
            "ingilizce": {"type": "string"},
            "tur": {"type": "string", "enum": list(SART_TURLER)},
        },
        "required": ["soz", "ingilizce", "tur"],
    },
}
SART_KURAL = """istenenler: fill this FIRST. One item for every single detail the request asks to be visible; miss none.
  soz: the exact Turkish words copied from the request. ingilizce: their faithful, concrete English meaning, a few words
  ("ağ onarırken" -> "mending a fishing net", "kazaklı" -> "wearing a sweater", "sabaha karşı" -> "just before dawn",
  "unlu elleriyle" -> "hands covered in white flour", "halay çeken" -> "dancing a line folk dance").
  tur: ozellik (body, face, hair), kiyafet (clothes), mekan (place), eylem (what they do), ifade (face or gaze),
  esya (object, animal, vehicle, accessory), isik (time of day, weather, light), kadraj (distance, angle, selfie).
  For eylem write more than a label: say where the hands, feet and eyes are
  ("el sallayan" -> "waving hello with one arm raised high, the open hand above head height",
  "merdiven çıkan" -> "climbing stairs, one foot raised onto the next step, knee bent",
  "çayını tutan" -> "holding a tea glass in one hand, eyes lowered to the glass").
  Describe only what is visible, never in the first person; when the user changes their mind, keep the final choice.
  The person's age, job, city and the number of photos are not items."""
SART_HAVA = re.compile(
    r"\b(?:gece|aksam|sabah|ogle|ikindi|ruzgar|puslu|islak (?:zemin|yol|sokak|kaldirim)|gun batim|gun dogum|safak|gunesli|yagmur|karli|kar yag|sisli|bulutlu|flas|los|karanlik)"
)
SART_ISIK_SOZU = re.compile(
    r"\b(?:gece|aksam|sabah|ogle|ikindi|ruzgar|puslu|islak (?:zemin|yol|sokak|kaldirim)|gun|yagmur|kar\b|karli|sis|bulut|flas|los|karanlik|isik|isig|golge|lamba|mum\b|neon|flo?resan|aydinli|hava)"
)
SART_SAYAC = re.compile(r"(?i)\b(?:an? )?\d+[- ]?(?:years?[- ]old|photos?|pictures?|shots?)(?: of age)?\b")
SART_ISTEGIN_KENDISI = re.compile(r"(?i)\b(?:photos?|pictures?|shots?|frames?)\b.*\bperson\b|\bmore (?:photos?|pictures?)\b")
SART_KESIN = (
    (r"gobekli", "a round pot belly", "ozellik"),
    (r"dovmeli", "visible tattoos on the forearms", "ozellik"),
    (r"yakin cekim|yakindan", "a close-up shot", "kadraj"),
    (r"boydan|tam boy", "a full-length shot, head to toe", "kadraj"),
    (r"uzaktan|uzak (?:cekim|plan|mesafe|aci)|genis (?:aci|plan|cekim)",
     "a wide shot from about six metres away, the whole body small in the frame with the place all around", "kadraj"),
    (r"belden|bel (?:plan|cekim|hizasindan)|yarim boy", "a waist-up shot from a few steps away", "kadraj"),
    (r"ayna\w* (?:selfie|ozcekim)", "a mirror selfie", "kadraj"),
    (r"selfie|ozcekim", "an arm's-length selfie", "kadraj"),
    (r"ciddi", "a serious, unsmiling face", "ifade"),
    (r"gul(?:uyor|sun|er|umse(?!meden|miyor|mesin|meyen|mez)\w*|umsuyor|erek|en)\b", "smiling", "ifade"),
    (r"kameraya bak(?!m[aiu])", "looking into the camera", "ifade"),
)
# Olumsuz söz isteme tersiyle girmesin: görünmesi gereken yazılır.
SART_INSAN = re.compile(r"\b(?:adam|kadin|erkek|kisi|biri|insan)(?:i|a|in|ya|yi|im|lar|ler|lari)?\b")
SART_UZAK_SOZU = re.compile(r"\b(?:boydan|tam boy|uzaktan|uzak (?:cekim|plan|mesafe|aci)|genis (?:aci|plan|cekim)|belden|bel (?:plan|cekim|hizasindan)|yarim boy)")
SART_UZAK_KADRAJ = re.compile(r"(?i)\b(?:wide|full[- ]length|full[- ]body|head to toe|waist[- ]up|knees[- ]up|far|distance|metres|meters|steps away)\b")
SART_YAKIN_KADRAJ = re.compile(r"(?i)\b(?:close|selfie|head[- ]and[- ]shoulders)\b")
SART_SADE_ISTEK = re.compile(r"(?i)[,.]?\s*\b(?:sadece|yaln[ıi]z(?:ca)?) (?:bir )?res[i]?m(?:i)?(?! (?:çerçeve|cerceve|sergi|öğretmen|ogretmen))(?: (?:çiz|ciz|yap|olsun))?\b[,:.]?")
SART_TERS = (
    (r"kameraya bakm[aiu]\w*", "head turned to one side, looking at something off to that side"),
    (r"gul(?:me|umseme|mu|umsemi)(?:den|sin|yor)\w*", "a relaxed neutral face with closed lips"),
)
SART_SIRA = {
    "ilk": 1, "birinci": 1, "ikinci": 2, "ucuncu": 3, "dorduncu": 4, "besinci": 5, "altinci": 6, "yedinci": 7,
    "sekizinci": 8, "sonuncu": -1, "son": -1,
}  # fmt: skip
SART_SIRA_IZI = re.compile(
    rf"\b(?!sonunda\b)({'|'.join(SART_SIRA)})(?:(?:s?[iu]n)?d[ae]\b| (?:foto|kare|resim|resm)\w*)"
)
SART_YASADIGI_YER = re.compile(r"\b(?:yasayan|yasiyor)\b")
SART_YALNIZ_ESLIK = re.compile(
    r"(?i)^(?:together )?(?:with )?(?:(?:his|her|their|the|a|some) )?(?:family|friends?|colleagues?|coworkers?|partner|wife|husband|relatives)"
    r"(?:(?: and|,) (?:(?:his|her|their) )?(?:family|friends?|colleagues?|relatives))*$"
)
SART_OLUMSUZ = re.compile(r"(?i)^(?:no|not|without|never|even if|but not|nor|i|imagine)\b")
SART_SOZ_OLUMSUZ = r"(?!\w*(?:'?\w+)? (?:olmasin|istemiyorum|istemem|degil))"
SART_VAZGECILEN = re.compile(
    r"(?i)[^.!?;]*?\b(?:dedim|demiştim|diyecektim) ama\b(?:[ ,]*(?:yok|hayır|neyse|vazgeçtim|boş ?ver))*[ ,]*"
)
SART_ISTENMEYEN = re.compile(r"(?i)[^.,!?;]*\b(?:selfie|özçekim) (?:istemiyorum|istemem|olmasın)\b[,.]?")
SART_GIYSI = re.compile(
    r"(?i)\b(?:t-?shirts?|shirts?|tee|tops?|blouses?|dress(?:es)?|skirts?|jeans|trousers|pants|shorts|sweaters?|sweatshirts?|hoodies?"
    r"|jumpers?|cardigans?|jackets?|coats?|raincoats?|suits?|vests?|waistcoats?|aprons?|uniforms?|overalls?|scarf|scarves|headscarf"
    r"|hats?|caps?|beanies?|shoes|boots|sneakers|sandals|gloves|ties?|clothes|clothing|outfits?|pyjamas|pajamas|robes?|gowns?"
    r"|kaftans?|shalwar|wearing|denim|linen|knit\w*)\b"
)

SART_KAMERAYA_BAKMAYAN = (
    r"(?i)\bnot looking (?:at|into) the camera\b", "head turned to one side, looking at something off to that side"
)
SART_SIRA_ONU = r"(?i)^in the (?:first|second|third|last|final)(?: (?:one|photo))?,? *"
SART_SOZ_AYIRICI = r" *[,;] *| +(?=without )"
SART_ADET_KUYRUGU = r",?\s*\d+\s*(?:tane\s*)?(?:fotoğraf|foto|kare|resim)\w*.*$"
SART_YER_AYIRICI = r",| ve "
SART_YER_EKI = r"(?:[dt][ae]|ken)\b"
SART_YER_EN_COK_SOZ = 5
SART_PARCA = r"[,;:.]| ve "
SART_BASTAKI_HEP = r"(?i)^always "
SART_BASTAKI_GIYIYOR = r"(?i)^(?:wearing|in|with) "
SART_GIYSI_SOZU = r"\bgiy|kiyafet|elbise"
SART_YAS_SOZU = r"\byasinda\b"
SART_MESLEK_CINSIYETI = r"(?: (?:erkek|kadin))?"

# ── Hangi kişiden söz edildiği ve giysi sözlüğü  (kod/atif.py)
ATIF_KADIN = r"(?:kadin|kiz|abla|hatun|hanimefendi|hanim|teyze)"
ATIF_ERKEK = r"(?:adam|erkek|abi(?!ye)|herif|beyefendi|amca)"
ATIF_KIM = rf"(?:{ATIF_KADIN}|{ATIF_ERKEK}|karakter|kisi|tip|eleman|arkadas|model|surat)"
ATIF_EK = r"(?:imiz|umuz|miz|muz|ni|yi|nin|nun|in|un|ya|ye|yla|yle|la|le|i|u|a|e|m)*(?![a-z])"
ATIF_ONCEKI = r"(?:demin(?:ki| ki)?|az onceki|biraz onceki|bi onceki|bir onceki|onceki|gecen|son|yukaridaki)"
ATIF_GUCLU = (
    rf"\bayn(?:i|en)\w*(?: (?:{ATIF_KIM}){ATIF_EK})?",
    rf"\b(?:bu|su|o) (?:{ATIF_KIM}){ATIF_EK}",
    rf"\b{ATIF_ONCEKI} (?:(?:cizdigin|yaptigin|cizilen) )?(?:{ATIF_KIM}){ATIF_EK}",
    r"\b(?:demin|az once|biraz once|en son|son|gecen|onceki) (?:cizdig|yaptig|cizilen|yapilan)\w*",
    r"\b(?:onu|ona|onun|bunu|buna|bunun|kendisi\w*|yine o|aynen o|ilk karakter\w*)\b",
    rf"\b(?:{ATIF_KIM})(?:imiz|umuz)\b",
    rf"\bolan (?:{ATIF_KIM}){ATIF_EK}",
)
# "adamı çiz": belli bir kişiyi anlatır, ama yaş ya da "bir … adam" tarifi yanında yeni kişidir
ATIF_BELIRLI = rf"\b(?:{ATIF_KIM}) ?(?:i|u|yi|ni|in|un|nin|nun)\b"
ATIF_ZAYIF = r"\b(?:devam|bir de|bi de|bir tane daha|bir daha|daha ekle|bu sefer|bu kez|yine|tekrar)\b"
ATIF_YENI = r"\b(?:yeni|baska|farkli|bambaska) (?:bir )?(?:biri|kimse|" + ATIF_KIM[3:-1] + r")\b"
ATIF_BELIRSIZ = rf"\bbir (?:(?!tane\b|daha\b|de\b)[a-z'-]+ ){{0,4}}?(?:{ATIF_KADIN}|{ATIF_ERKEK}){ATIF_EK}"
ATIF_YANINDAKI = rf"\byaninda\w*(?: [a-z]+){{0,3}} (?:{ATIF_KIM}|biri)\w*"
ATIF_ORTAK_SOZ = {"deniz", "can", "gunes", "bulut", "ipek"}
ATIF_GIYSILER = (  # (söz kökü, İngilizce, çoğul)
    (r"takim elbise", "suit", False), (r"abiye", "evening gown", False), (r"gelinlik", "wedding dress", False),
    (r"elbise", "dress", False), (r"ete[kg]", "skirt", False), (r"gomle[kg]", "shirt", False),
    (r"t-?[sş]?i?sort|tisort|t-?shirt", "t-shirt", False), (r"kaza[kg]", "sweater", False), (r"hirka", "cardigan", False),
    (r"kapusonlu(?: sweatshirt)?", "hoodie", False), (r"sweatshirt|svetsort", "sweatshirt", False),
    (r"blazer", "blazer", False), (r"ceket", "jacket", False), (r"mont", "winter jacket", False), (r"kaban", "coat", False),
    (r"palto", "overcoat", False), (r"trenckot", "trench coat", False), (r"yagmurlu[kg]", "raincoat", False),
    (r"yele[kg]", "waistcoat", False), (r"bluz", "blouse", False), (r"kot pantolon", "jeans", True), (r"pantolon", "trousers", True),
    (r"kot(?! (?:ceket|sort|gomle|etek|eteg|mont|yele|elbise|tulum))|jean", "jeans", True),
    (r"sort", "shorts", True), (r"esofman", "tracksuit", False), (r"onlu[kg]", "apron", False),
    (r"tulum", "overalls", True), (r"pijama", "pyjamas", True), (r"uniforma", "uniform", False),
    (r"kravat", "necktie", False), (r"papyon", "bow tie", False), (r"atki", "scarf", False),
    (r"basortu|turban|esarp", "headscarf", False), (r"sapka", "hat", False), (r"bere", "beanie", False),
    (r"kasket", "flat cap", False), (r"spor ayakkabi", "sneakers", True), (r"ayakkabi", "shoes", True),
    (r"bot(?=lar|lu|u\b)|cizme(?=ler|li|yle)", "boots", True), (r"sandalet", "sandals", True),
)
ATIF_GIYSI_EK = r"(?:lar|ler|si|su|li|lu|yla|yle|la|le|yi|yu|nin|nun|in|un|dan|den|da|de|ya|ye|i|u|a|e|n|m)*(?![a-z])"
ATIF_RENKLER = {
    "kirmizi": "red", "mavi": "blue", "siyah": "black", "beyaz": "white", "yesil": "green", "sari": "yellow",
    "mor": "purple", "pembe": "pink", "turuncu": "orange", "gri": "grey", "kahverengi": "brown", "lacivert": "navy blue",
    "bordo": "burgundy", "bej": "beige", "krem": "cream", "haki": "khaki", "turkuaz": "turquoise", "lila": "lilac",
    "antrasit": "charcoal grey", "hardal": "mustard yellow", "ekru": "ecru", "somon": "salmon pink", "visne": "cherry red",
}
# sıra İngilizce sıfat sırasıdır: boy, kol, renk, desen, kumaş
ATIF_NITELIKLER = (
    {"kalin": "thick", "kislik": "warm winter", "yazlik": "light summer", "bol": "loose", "sik": "smart"},
    {"dizustu": "above-the-knee", "dizboyu": "knee-length", "dizalti": "below-the-knee", "bilekboy": "ankle-length",
     "uzun": "long", "maksi": "long", "kisa": "short", "mini": "short", "midi": "midi-length"},
    {"uzunkollu": "long-sleeved", "kisakollu": "short-sleeved", "kolsuz": "sleeveless", "bogazli": "turtleneck"},
    ATIF_RENKLER,
    {"cizgili": "striped", "kareli": "plaid", "cicekli": "floral", "puantiyeli": "polka-dot", "desenli": "patterned", "duz": "plain"},
    {"deri": "leather", "kot": "denim", "keten": "linen", "yun": "wool", "yunlu": "wool", "triko": "knit", "orgu": "knit",
     "saten": "satin", "kadife": "velvet", "pamuklu": "cotton"},
)
ATIF_ATLA = {"bir", "renk", "rengi", "renkli", "boy", "boyu", "boylu", "ve"}
ATIF_BIRLESIK = (
    (r"diz ustu(?:nde)?", "dizustu"), (r"diz boyu", "dizboyu"), (r"diz alti(?:nda)?", "dizalti"), (r"bilek boyu?", "bilekboy"),
    (r"uzun kollu", "uzunkollu"), (r"kisa kollu", "kisakollu"), (r"\bacik (?=[a-z])", "acik_"), (r"\bkoyu (?=[a-z])", "koyu_"),
)
ATIF_AYNI_GIYSI = re.compile(
    r"\bayni (?:kiyafet|giysi|elbise|seyler|ustu)\w*|\bkiyafet\w* (?:ayni|degismesin)|\bustundekiler\w* ayni"
)
ATIF_EN_GIYSI = re.compile(
    r"(?i)\b(?:t-?shirts?|shirts?|tee|tops?|blouses?|dress(?:es)?|skirts?|jeans|trousers|pants|shorts|sweaters?|sweatshirts?|hoodies?"
    r"|jumpers?|pullovers?|cardigans?|jackets?|blazers?|coats?|raincoats?|overcoats?|parkas?|suits?|vests?|waistcoats?|aprons?|uniforms?"
    r"|overalls?|tracksuits?|scarf|scarves|headscarf|shawls?|hats?|caps?|beanies?|shoes|heels|boots|sneakers|sandals|gloves|ties?|neckties?"
    r"|clothes|clothing|outfits?|attire|wear|pyjamas|pajamas|robes?|gowns?|kaftans?|shalwar|denim|linen|knit\w*|swim\w*|scrubs)\b"
)

ATIF_AD_EKI = r"(?:'?(?:y?[iu]|n[iu]n|y?[ea]|y?l[ea]))?(?![a-z'])"
ATIF_GOZLUKLU = r"\bgozluklu olan\b"
ATIF_ILK_KISI = r"\bilk (?:karakter|kisi)"
ATIF_SOZ_EKI = r"(?:dan|den|li|lu|lar|ler)$"
ATIF_TONLAR = {"acik": "light ", "koyu": "dark "}
ATIF_DAG = r"dag(?:in)? $"
ATIF_OLUMSUZ_GIYSI = r" (?:de |da )?(?:olmasin|istemiyorum|yok|giymesin|yerine)\b"
ATIF_SONRADAN_NITELIK = r"((?: (?:de|da|rengi|boyu|[a-z_]+))??(?: [a-z_]+){1,2}) olsun"
ATIF_SADECE_RENK = r"\b((?:acik_|koyu_)?[a-z]+)(?:lar)? (?:giy(?!si)\w*|icinde|kiyafet\w*)"
ATIF_RENKLI_KIYAFET = "{renk} clothes"
ATIF_BASTAKI_GIYIYOR = r"(?i)^.*?\b(?:wearing|dressed in)\s+"
ATIF_ISTEK_CUMLESI = r"(?i)\b(?:draw|same (?:wo)?man|same person|same character)\b"
ATIF_KARAKTER = " karakter"
ATIF_OLAN = r"olan\b"

# ── Yanındakiler: kaç kişi, kim, nerede duruyor, ne yapıyor  (kod/eslik.py)
# Portreden sonraki karelerde sırayla yanındaki kişi sayısı.
ESLIK_DAGILIM = (1, 2, 0, 1, 3)
# İfade adıyla söylenmezse yüz aktarımı portrenin donuk yüzünü getirir; aynı söz çizime ve aktarıma yazılır.
ESLIK_GULUS = "a relaxed warm smile with the teeth just showing"
ESLIK_HAFIF = "a soft closed-mouth smile that reaches the eyes"
ESLIK_KONUSUR = "lips slightly parted as if mid sentence, a relaxed friendly face"
ESLIK_DALGIN = "an absorbed, interested look with lips pressed lightly together"
ESLIK_TEK_IFADELER = (ESLIK_HAFIF, "lips slightly parted as if about to say something", "a calm relaxed face with warm eyes")
# Birlikte poz: herkes birbirine değer ve kameraya döner.
ESLIK_POZ = {
    1: (
        ("Posing together, cheerful and close: in front, {asil}, one arm around the other's waist. Beside, {a}, their heads tipped together until they touch, both looking into the camera and smiling", ESLIK_GULUS),
        ("Posing together: {asil}, with a hand resting on the other's shoulder. Pressed close, {a}, leaning in with an easy smile, both facing the camera", ESLIK_HAFIF),
    ),
    2: (
        ("Squeezing into one picture: in the middle {asil}, leaning forward toward the camera. {a} leans in from one side with an arm behind the main person, smiling. {b} presses in cheek close from the other side, one hand on the main person's shoulder, eyes creased with a smile. All three look into the camera", ESLIK_GULUS),
        ("Three people bunched together with shoulders overlapping: in the middle {asil}. {a} rests an elbow on the main person's shoulder and grins. {b} tilts in from the side, smiling. All three look into the camera", ESLIK_HAFIF),
    ),
    3: (
        ("Four people crowding into one picture, shoulders overlapping and everyone turned to the camera: in front {asil}. Around the main person: {a} leaning in with a smile, {b} with a hand on a shoulder, smiling, and {c} half behind, head tilted", ESLIK_GULUS),
    ),
}
# Birlikte iş: herkesin eli, bakışı ve ağzı bir şeyle meşgul.
ESLIK_IS = (
    (r"caf[eé]|tea\b|coffee|restaurant", {
        1: (("A candid moment at a small table: {asil}, listening with chin resting on one hand, eyes on the other. Opposite, {a}, telling a story with both hands in the air", ESLIK_HAFIF),),
        2: (("A candid moment at a small table: {asil}, turned to the friend who is talking. {a} tells a story with both hands in the air. {b} stirs a tea glass and grins at them", ESLIK_HAFIF),),
        3: (("A candid moment around a crowded table: {asil}, raising a tea glass to clink with the others. {a}, {b} and {c} lean in with their glasses almost touching, talking over each other", ESLIK_GULUS),),
    }),
    (r"kitchen|living|home|dinner|dining|table", {
        1: (("A candid moment over a meal: {asil}, holding out a plate. Across the corner, {a}, reaching for it with both hands while talking, mouth open mid-word. Their eyes are on each other and on the food", ESLIK_HAFIF),),
        2: (("A candid moment over a meal: {asil}, holding out a plate. {a} reaches for it with both hands while talking. {b} ladles food from a pot and glances up at them, smiling. Their eyes are on each other and on the food", ESLIK_HAFIF),),
        3: (("A candid moment over a crowded meal: {asil}, raising a tea glass to clink with the others. {a} pours from a pot, {b} tears bread while talking and {c} reaches across with a glass, glasses almost touching", ESLIK_GULUS),),
    }),
    (r"office|clinic|desk|library|studio|workshop|atelier|garage|shop|room|site", {
        1: (("A candid moment at work: {asil}, leaning on one hand over a large sheet on the table, looking up and about to answer. Beside, {a}, pointing at a corner of the sheet and explaining with the other hand raised", ESLIK_KONUSUR),),
        2: (("A candid moment at work, three heads close over one large sheet on a table: {asil}, looking up and about to answer. {a} points at a corner and explains with the other hand raised. {b} traces a line with a pencil, frowning with interest", ESLIK_KONUSUR),),
        3: (("A candid moment at work, gathered around one table: {asil}, handing over a folder. {a} takes it while talking, {b} points at a large sheet and {c} writes, head bent", ESLIK_KONUSUR),),
    }),
    (r"harbou?r|\bboat\b|quay|fish", {
        1: (("A candid moment by the water: {asil}, pulling a rope with both hands and smiling sideways. Beside, {a}, leaning back on the same rope and calling something out", ESLIK_GULUS),),
        2: (("A candid moment by the water, three people hauling one net together with arms stretched: {asil}, pulling with both hands and smiling. {a} leans back and calls out over one shoulder. {b} crouches, gathering the slack", ESLIK_GULUS),),
        3: (("A candid moment by the water, four people working on one net: {asil}, holding it up and smiling. {a} pulls the far end and calls out, {b} crouches gathering the slack and {c} points at a knot", ESLIK_GULUS),),
    }),
    (r"", {
        1: (("A candid moment walking arm in arm, turned toward each other mid conversation: {asil}, gesturing with the free hand. Beside, {a}, listening with an easy smile", ESLIK_KONUSUR),),
        2: (("A candid moment walking together in the middle of a conversation: in the middle {asil}, gesturing with one hand. {a} turns to listen with an easy smile. {b} points ahead at something while talking", ESLIK_KONUSUR),),
        3: (("A candid moment walking as a group, bodies turned toward each other: {asil}, gesturing with one hand. {a} listens with an easy smile, {b} points ahead while talking and {c} follows half a step behind, smiling", ESLIK_KONUSUR),),
    }),
)
ESLIK_SELFIE = {
    1: "An arm's-length selfie, cheek to cheek: in front {asil}, one arm stretched toward the camera. {a} rests a chin near the main person's shoulder, smiling",
    2: "An arm's-length selfie crammed together: in front {asil}, one arm stretched toward the camera. {a} and {b} lean in from behind, faces close, smiling",
    3: "An arm's-length selfie crammed together: in front {asil}, one arm stretched toward the camera. {a}, {b} and {c} crowd in behind, smiling",
}
# yüz biçimi sözü Turbo'da işlemiyor; kişileri saç, sakal ve gözlük ayırır
ESLIK_KADINLAR = (
    "a woman with a short ash-brown bob and round glasses", "a woman with light brown hair clipped up and fair freckled skin",
    "a woman with dyed dark red hair and reading glasses pushed up on her head", "a woman in a loosely tied floral headscarf",
    "a woman with a short black pixie cut and small hoop earrings", "a woman with a long dark plait and a deep suntan",
)  # fmt: skip
ESLIK_ERKEKLER = (
    "a clean-shaven man with thinning fair hair and rimless glasses", "a completely bald clean-shaven man with a deep suntan",
    "a clean-shaven man with light brown hair and fair freckled skin", "a man with a thick moustache and a flat cap",
    "a lanky clean-shaven man with messy ginger hair", "a man with a short goatee and black-framed glasses",
    "a bearded man with a shaved head",
)  # fmt: skip
ESLIK_SAKALLI = ("bearded", "goatee", "black beard")
ESLIK_BUYUKLER = (
    "an older woman with a headscarf", "an older man with white hair and a moustache", "an older woman with short grey hair",
    "an older man with a flat cap",
)  # fmt: skip
ESLIK_GIYSILER = (
    "a mustard t-shirt", "a grey hoodie", "a white shirt", "a denim jacket", "a black blazer",
    "a red checked shirt", "a beige shirt", "an orange fleece", "a mustard sweater",
)  # fmt: skip
ESLIK_YASLAR = ("in the mid thirties", "in the early forties", "in the fifties")
ESLIK_AYIRT = ("curly", "short", "long", "bob", "blonde", "grey", "black", "shaved", "headscarf", "auburn", "bald", "sandy")
# Üç derinlik, kullanımda eşyalar ve kameraya bakmayan insanlar ortamı canlı gösterir.
ESLIK_YASAM = (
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
ESLIK_YASAM_GENEL = ("a few adults going about their day further back, turned away from the camera",)
ESLIK_YALNIZ = re.compile(r"\b(?:tek basina|yalniz basina|tek kisi(?:lik)?|yaninda kimse)\b")
ESLIK_TURLER = (
    ("is", r"\b(?:is arkadas|meslektas|ekibiyle|ekip arkadas)"),
    ("aile", r"\b(?:ailesi|aile(?:siyle| ile)|annesi|babasi|anne babasi|akrabalari|kuzeni)"),
    ("es", r"\b(?:esiyle|esi ile|sevgilisi|nisanlisi|kocasi|karisi)"),
    ("arkadas", r"\b(?:arkadas|dostlari|dostuyla|kardesi|ablasi|abisi|kalabalik|grup(?:ca|la)?\b)"),
)
# Fotoğrafı çeken kişi karede değildir.
ESLIK_CEKEN = re.compile(
    r"\b(?:arkadas|dost|anne|baba|kardes|meslektas|abla|abi|ortag|sevgili|nisanli|koca|kari|garson|biri|es(?=i|im|in))\w*"
    r"(?: (?:onun|onu|beni|bunu|bizi|habersiz\w*|gizlice|fark|ettirmeden|fotograf\w*|bir|kare\w*)){0,3} cek(?:mis|tig|iyor|sin|ti\b|er\b)\w*"
)
ESLIK_KIMLE = (
    r"(?:family|friends?|colleagues?|coworkers?|relatives|partner|wife|husband)"
)
ESLIK_YANINDA = re.compile(
    rf"(?i),?\s*\b(?:(?:standing|sitting|posing) )?(?:next to|together with|with|beside|among|surrounded by|alongside)\s+"
    rf"(?:(?:his|her|their|the|a|some|two|three)\s+)?{ESLIK_KIMLE}(?:(?: and|,)\s+(?:(?:his|her|their)\s+)?{ESLIK_KIMLE})*"
)
ESLIK_KATILIM = {
    1: "A candid moment shared by two people: {asil}. Beside, {a}, joining in and turned toward the main person",
    2: "A candid moment shared by three people: {asil}. {a} and {b} are joining in, turned toward the main person",
    3: "A candid moment shared by four people: {asil}. {a}, {b} and {c} are joining in, turned toward the main person",
}
ESLIK_GENC_YERI = re.compile(r"(?i)\b(?:school\w*|class\s?room\w*|students?|pupils?|university|campus|kindergarten|playground|lecture)\b")
ESLIK_YETISKIN_YERI = "a small quiet room with a window, a kettle and mugs on a shelf"
ESLIK_TEK_MESLEKTAS = "one grey-haired older colleague reading a paper further back"
# Öne giren bir şey ve farklı ifadeler kareyi dizilmiş olmaktan çıkarır.
ESLIK_ONDE = (
    "a shoulder of someone seen from behind crosses one corner of the frame",
    "the edge of a table with glasses crosses the foreground",
    "a chair back with a hanging bag cuts into one corner of the frame",
    "",
)
ESLIK_BAKIS_NOKTASI = "Taken by someone standing a few steps away, the camera a little above eye level and at an angle."

ESLIK_SAYILI = r"([1-9]) (?:kiz |erkek |yakin )?(?:is )?(?:arkadas|dost|kisi|meslektas)"
ESLIK_COGUL = r"kalabalik|grup|ailesi|aile(?:siyle| ile)"
ESLIK_EN_COK = 3
# sayı söylenmeden "arkadaşlarıyla": kareler sırayla bu kadar kişi alır
ESLIK_COGUL_DAGILIMI = (2, 1, 3)
ESLIK_SAKAL_SOZLERI = ("beard", "goatee", "stubble")
ESLIK_KISI = "{kisi}{yas}, in {giysi}"
ESLIK_YASI_YAZILI = "an older"
ESLIK_MOBILYALI = r"caf[eé]|tea|coffee|restaurant|kitchen|living room|home|office|dining|table"
ESLIK_SAKIN_ONEKI = "a quiet "

# ── Duruş tarifinin prompt'a eklenmesi  (kod/tarif.py)
TARIF_TAM_BOY = "full length, the whole body and both feet in the picture"
# yalnız kısa etiketten gözle daha iyi çıkan duruşlar; ölçüm arastirma/tur10-set/02-durus.md
TARIF_TARIF = {
    "ayakta": "standing at ease with both feet flat on the ground a hip's width apart, one shoulder a little lower, both arms hanging loosely with relaxed half-open fingers",
    "oturan": "sitting on the seat with hips well back, knees bent and apart by a hand's width, both feet flat on the ground, one forearm resting on a thigh and the other hand in the lap",
    "yuruyen": "caught mid-stride, one foot forward on its heel and the other pushing off behind, arms swinging opposite to the legs, eyes on the lens",
    "merdivende": "halfway up and still climbing, the back toward the camera and the steps rising ahead, one knee bent with that foot on the higher step, looking back over one shoulder into the lens",
}
TARIF_YAKIN_ISTEK = re.compile(r"\b(?:yakin (?:cekim|plan)|yakindan|belden|bel (?:plan|cekim|hizasindan)|yarim boy|portre|vesikalik|selfie|selfi\b|ozcekim)")
# kütüphane iniş sözünü de "merdivende" sayıyor; tarif yalnız çıkışı anlatıyor
TARIF_INIS = re.compile(r"\bmerdiven\w* (?:\w+ )?in(?!san)|\bdown\b|\bdescend")
# kullanıcı bunlardan birini söylediyse tarifin aynı konudaki parçaları düşer
TARIF_KONULAR = tuple(
    (re.compile(soz), re.compile(parca))
    for soz, parca in (
        (r"\b(?:look\w*|eyes?|gaz\w*|glanc\w*|star\w*)\b", r"\beyes\b|\blens\b|\b(?:head|face) turned\b"),
        (r"\b(?:hands?|arms?|hold\w*|carry\w*|wav\w*|point\w*)\b", r"\bhands?\b|\barms?\b|\bforearms?\b"),
    )
)


# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 3 · PLAN YAZARI: yerel dil modeline verilen talimat ve cevabın düzeltilmesi
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════

# kod/yazar.py
YAZAR_VARSAYILAN_MODEL = "gemma3:12b"
YAZAR_YENI_KISI_ADEDI = 4
YAZAR_FOTO = (
    r"(?:foto(?!graf(?:ci|er)|model| model| muhabir)|res(?:im|m)(?! (?:ogretmen|heykel))|kare(?!li| desen)"
    r"|gorsel(?! (?:tasarim|sanat|iletisim|yonetmen))|poz(?!itif)|manzara(?=\s*(?:$|[:,.])))"
)
YAZAR_ADET_KALIPLARI = (
    rf"\b(\d+) (?:(?:tane|adet|farkli|yeni|ayri) )*{YAZAR_FOTO}",
    rf"\b(\d+) (?:tane|adet) (?:\w+ )?{YAZAR_FOTO}",
    r"\b(\d+) (?:tane|adet)(?:(?: \w+){0,3}? (?:ekle|yap|cek|uret|olustur|ciz)\w*"
    r"|(?: daha)?(?: (?:olsun|istiyorum))?(?=\s*(?:$|[,.;!?])))",
)
YAZAR_SIRA_SOZLERI = {
    "ilk": 1, "birinci": 1, "ikinci": 2, "ucuncu": 3, "dorduncu": 4, "besinci": 5, "altinci": 6, "yedinci": 7,
    "sekizinci": 8, "dokuzuncu": 9, "onuncu": 10,
}  # fmt: skip
YAZAR_YENILE_IZI = r"yeniden|tekrar|yenile|bastan|degistir|bir daha (?:yap|cek)"
YAZAR_EKLE_IZI = r"\bekle"
YAZAR_SON_IZI = r"\bson (?:foto|kare|resim|resm|gorsel|poz)"
YAZAR_NUMARA_KALIPLARI = (
    r"\b(\d+)\.? ?(?:numara|nolu|no'lu)",
    r"\bnumara (\d+)",
    r"\b(\d+)\. ?(?:foto|kare|resim|resm|gorsel|poz)",
    rf"\b(\d+)'(?:y?[iu]|n[iu]n?|de|da)\b(?=.*(?:{YAZAR_YENILE_IZI}))",
    r"\b(\d+)\.? ?(?:,|ve|ile) ?(?=\d+\.? ?(?:numara|nolu|foto|kare|resim|resm))",
)
YAZAR_OZELLIK_IZLERI = {
    "yuz": r"yuz|cene|elmacik|yanak|yanag",
    "gozler": r"\bgoz(?!lu[kg])",
    "kaslar": r"\bkas(?:\b|li|siz|lari|i\b)",
    "burun": r"burun|burn[ua]",
    "ten": r"\bten(?:\b|li|i\b)|esmer|bugday|\bcil|bronz|solgun|sarisin|yanik",
    "sac": r"sac|sarisin|kumral|esmer|kizil|\bkel\b|orgu|at kuyru|topuz|basortu|turban|kivircik|dalgali|percem|kahkul",
    "sakal": r"sakal|biyik|tiras",
    "gozluk": r"gozlu[kg]",
    "yapi": r"kilo|zayif|\bince|boylu|\bboy\b|yapili|\biri\b|atletik|\bfit\b|tombul|balik etli|kasli|sisman|gobek|minyon",
    "belirgin": r"\bben(?:li)?\b|\bcil|gamze|\byara|dovme|dis teli|kupe|piercing|\biz\b|lekes",
}
YAZAR_KESIN_OZELLIKLER = (
    (r"gozluksuz", "gozluk", "eyes fully uncovered", True),
    (r"sakalsiz|sinekkaydi", "sakal", "clean-shaven chin and jaw", True),
    (r"gozluklu|gozlugu var", "gozluk", "eyeglasses", False),
    (r"sakalli", "sakal", "short beard", False),
    (r"biyikli", "sakal", "moustache", False),
    (r"\bkel\b", "sac", "bald shaved head", False),
    (r"sarisin|sari sacli", "sac", "blonde hair", False),
    (r"kumral", "sac", "light brown hair", False),
    (r"kizil sac", "sac", "auburn red hair", False),
    (r"kivircik", "sac", "curly hair", False),
)
YAZAR_BUYUK_SEHIRLER = {"istanbul", "ankara", "izmir", "bursa", "antalya"}
YAZAR_ADLAR = {
    "kadin": ("Elif", "Zeynep", "Merve", "Selin", "Büşra", "Ceren", "Derya", "Ebru", "Gizem", "Hande", "İpek", "Melis",
              "Nazlı", "Özge", "Pınar", "Seda", "Tuğba", "Yasemin", "Aylin", "Burcu", "Esra", "Gamze", "Sibel", "Dilara"),
    "erkek": ("Emre", "Mert", "Burak", "Can", "Serkan", "Onur", "Kaan", "Barış", "Cem", "Deniz", "Efe", "Fatih",
              "Gökhan", "Hakan", "İlker", "Kerem", "Murat", "Oğuz", "Selim", "Tolga", "Uğur", "Volkan", "Yiğit", "Alper"),
}  # fmt: skip
YAZAR_SOYADLAR = (
    "Yılmaz", "Kaya", "Şahin", "Çelik", "Yıldız", "Aydın", "Öztürk", "Arslan", "Doğan", "Kılıç", "Aslan", "Çetin",
    "Kara", "Koç", "Kurt", "Özkan", "Şimşek", "Polat", "Erdem", "Güneş", "Aksoy", "Bulut", "Tekin", "Acar", "Uysal",
    "Sönmez", "Taş", "Bozkurt", "Keskin", "Ünal",
)  # fmt: skip
YAZAR_SISTEM = """You plan shots for a local photo studio. Turn the user's short Turkish request into one JSON plan.
The studio makes ordinary phone snapshots of @KITLE@ living in Turkey, and simple object or place photos.

niyet:
- yeni_kisi: a new person is described ("30 yaşında gözlüklü bir mimar, İzmir")
- foto_ekle: more photos of a registered person ("Deniz'e sahilde bir tane ekle")
- yenile: redo one numbered photo of a registered person ("3 numarayı yeniden yap, bu sefer gülsün")
- tek_gorsel: a photo that is not about a specific person ("kahve fincanı fotoğrafı")
- reddet: @RED@

Fields:
- @ISTENEN@
- isim: a fictional Turkish first and last name, different from the registered ones, unless the user gives one.
- yas, cinsiyet, sehir, meslek: from the request; when missing, choose varied plausible values. sehir and meslek in Turkish.
- no: the photo number for yenile, otherwise 0.
- gorunum: only the physical traits the user explicitly asked for, translated to English ("gözlüklü" -> "eyeglasses",
  "kıvırcık" -> "curly hair", "zayıf" -> "slim build"). Leave every other field as "".
- kareler: one item per photo. baslik is 1-3 Turkish words. sahne, kiyafet and hareket are English.
  sahne: the place around the person, one short lively phrase with things in use
  ("a tea garden with glasses on small tables", "a busy fabric workshop", "the ferry deck above the sea"), fitting the job and city.
  Whoever appears in sahne is a grown adult: write "adults strolling", "men playing backgammon", "women chatting".
  kiyafet: ordinary worn clothes fitting the place and season.
  hareket: what the person is doing, what the hands hold, the expression and where they look.

Rules for kareler:
- When the user names a place or action, use it. Otherwise invent a specific moment from the person's working or daily life.
- Unless the user asks for it, keep the hands simple: resting, in pockets or holding one small object; no pouring, cooking or tool work.
- Items differ from each other and from the photos already taken in place, time of day, activity, clothes and camera distance (close, waist-up, full body).
- For yeni_kisi the first item is a simple head-and-shoulders portrait.
- degisiklik: for yenile, the change the user asked for as a short English phrase ("gülsün" -> "smiling warmly",
  "kırmızı mont giysin" -> "wearing a red coat"); "" when no change was asked and for every other niyet.
- @SAHNE@
- Choose everyday places where life goes on (a home table, a market street, a tea garden, a ferry, a busy workshop);
  no blossoms, fountains, sunsets or postcard scenery unless the user asks.
- Writing melts in the picture: unless the user asks for them, backgrounds hold no writing, framed pictures or clocks.
- Friends and family are added later by the program: hareket describes only the person.
- degisen_alan: which part degisiklik changes: "hareket" (expression or action), "kiyafet" (clothes) or "sahne" (place).
- For tek_gorsel, each sahne is a close-up that starts by naming every object the user asked for ("kahve ve simit" ->
  "A cup of Turkish coffee and a sesame simit on ..."), with people only when requested; kiyafet and hareket are "".
- Positive wording only: write what is visible ("bare head", "plain wall").
- @ADSIZ@
- Keep signs, logos and screens out of the picture.""".replace("@RED@", KURAL_BEYIN)
for _iz, _kural in (("@KITLE@", KURAL_BEYIN_KITLE), ("@SAHNE@", KURAL_BEYIN_SAHNE), ("@ADSIZ@", KURAL_BEYIN_ADSIZ), ("@ISTENEN@", SART_KURAL)):
    YAZAR_SISTEM = YAZAR_SISTEM.replace(_iz, _kural)
YAZAR_ONCEKINE_ATIF = r"\bekle|\bdaha\b|\bayni\b|\bona\b|\bonun\b|\bonu\b|\byine\b"
YAZAR_YEDEK_SAHNE = "an ordinary street with everyday life going on"
YAZAR_YALIN_SOZ = re.compile(
    r"(?:\d+\.?|numara\w*|nolu|foto\w*|kare\w*|res[im]\w*|gorsel\w*|poz\w*|yeniden|tekrar|yenile\w*|bastan"
    r"|yap\w*|cek\w*|ciz\w*|uret\w*|icin|bir|daha|son|onu|bunu|lutfen|ve|ilk|\w*(?:inci|nci|uncu|ncu))"
)

YAZAR_MODEL_AYARI = {"temperature": 0.4, "num_ctx": 8192}
# planlayıcıya bu kadar son kişinin özeti gönderilir (anılanlar her zaman)
YAZAR_GONDERILEN_KISI = 30
YAZAR_ISTEK = (
    "Registered persons: {kisiler}\n"
    "Last used code: {son_kod}\n"
    "Number of kareler items: {adet}\n"
    "Request (Turkish): {istek}"
)
YAZAR_KARE_YERI = "\nkareler item {no} happens here, write its baslik, sahne, kiyafet and hareket for it: {yer}"
YAZAR_DUZENLEME_TALIMATI = (
    "Translate the Turkish photo edit request into one short English instruction for an image editing model. "
    "Say only what should be visible after the edit; keep every requested detail and add nothing."
)
YAZAR_YER_TALIMATI = (
    "Translate the Turkish place name or description into a short English noun phrase for a photo location, "
    "starting with an article. Add nothing else."
)
YAZAR_SOZ_TALIMATI = "Translate the Turkish clothing colour or length description into a few English words. Add nothing else."
YAZAR_VARSAYILAN_YAS = 30
YAZAR_AD_SANILAN_YER = r"(?!\s+(?:kenar|manzara|kıyı))"
YAZAR_EKLI_AD = r"\s*([A-ZÇĞİÖŞÜ][a-zçğıöşü]+)['’](y[ea]|n?[ıiuü]n|[ea]|y[ıiuü])\b"
YAZAR_YOK_DEGERI = r"(?:no|none|without)\b"
YAZAR_SAHNE_KESICI = r"\s+(?:with|where|while|and|full of|as)\b|[,.;:]"
YAZAR_BASTAKI_GIYIYOR = r"(?i)^wearing "
YAZAR_INSANSIZ_EKI = ", deserted, still and quiet"
# "tek fotoğraf" sayı sayılır
YAZAR_TEK = r"\btek"

# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 4 · KİŞİ VE PROMPT: yüz, saç, ten ve resim modeline giden cümleler
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════

# kod/kisi.py
KISI_ASCII = str.maketrans("çğıöşüâîûÇĞİÖŞÜÂÎÛ", "cgiosuaiuCGIOSUAIU")
KISI_STIL = (
    "Unremarkable everyday phone snapshot from a friend's camera roll, casually framed and slightly off level, "
    "true-to-life colors, gentle natural detail"
)
KISI_INGILIZCE_CINSIYET = {"kadin": "woman", "erkek": "man"}
KISI_YUZLER = (
    "oval face",
    "round face with full cheeks",
    "slightly long face",
    "square face with a soft jaw",
    "heart-shaped face with a small chin",
    "broad face with soft cheeks",
    "rectangular face with a wide forehead",
    "small face with a short rounded chin",
    "face with a soft double chin line",
    "pear-shaped face with a soft full jaw",
)  # fmt: skip
KISI_GOZ_BICIMLERI = ("almond-shaped", "round", "deep-set", "slightly hooded", "slightly downturned", "small", "narrow")
KISI_GOZ_RENKLERI = (
    *("dark brown",) * 11, *("medium brown",) * 6, *("light brown",) * 2, "hazel", "green",
)  # fmt: skip
KISI_KASLAR = (
    "straight dark brows",
    "softly arched brows",
    "light uneven brows",
    "full natural brows",
    "short flat brows",
    "gently rounded brows",
    "medium brows with stray hairs",
    "soft ungroomed brows",
)  # fmt: skip
KISI_BURUNLAR = (
    "straight nose",
    "slightly upturned nose",
    "nose with a small bump on the bridge",
    "wide nose with a rounded tip",
    "small rounded nose",
    "long nose with a low tip",
    "slightly crooked nose",
    "broad soft nose",
)  # fmt: skip
KISI_TENLER = (
    "fair skin",
    "light olive skin",
    "light olive skin",
    "medium olive skin",
    "medium olive skin",
    "warm wheat-toned skin",
    "warm wheat-toned skin",
    "sun-tanned skin",
)  # fmt: skip
KISI_YAPILAR = (
    "slim build",
    "average build",
    "average build",
    "average build",
    "soft plump build",
    "slightly stocky build",
    "heavyset build",
    "short compact build",
    "tall build",
)  # fmt: skip
KISI_SAC_RENKLERI = (
    *("dark brown",) * 5, *("black",) * 3, *("medium brown",) * 2, "chestnut brown", "light brown",
)  # fmt: skip
KISI_KIR_RENKLER = ("grey", "salt-and-pepper", "white-streaked dark")
KISI_KADIN_SACLARI = (
    "chin-length {} bob with uneven bangs", "long straight {} hair", "shoulder-length wavy {} hair",
    "long dense {} curls", "{} hair in a low messy bun", "{} hair in a high ponytail", "short {} pixie cut",
    "{} hair in a thick single braid", "mid-length layered {} hair with curtain bangs",
    "{} hair under a loosely tied plain headscarf with a few strands showing",
)  # fmt: skip
KISI_ERKEK_SACLARI = (
    "short side-parted {} hair", "close-cropped {} hair", "{} buzz cut", "thick wavy {} hair",
    "tight curly {} hair", "medium-length swept-back {} hair", "short tousled {} hair",
)  # fmt: skip
KISI_OLGUN_ERKEK_SACLARI = ("thinning {} hair with a receding hairline", "shaved head with {} stubble")
KISI_SAKALLAR = (
    "three-day stubble", "short trimmed beard", "full beard", "thick moustache with a shaved chin",
    "patchy light stubble", "neat goatee",
)  # fmt: skip
KISI_TIRASLI = "clean-shaven chin and jaw"
KISI_GOZLUKLER = (
    "thin rectangular metal glasses", "round wire-rimmed glasses", "thick dark-framed glasses",
    "clear acetate glasses",
)  # fmt: skip
KISI_KISILI_GIYSI = re.compile(r"^(?:an? |the )?(\d{2})[- ]year[- ]old\b.*?\b(?:wearing|dressed in)\s+", re.IGNORECASE)
KISI_GOZLUK_HAREKETI = re.compile(
    r"(?i)sunglasses|eyeglasses|spectacles|(?:wearing|takes? off|taking off|removing|adjusting) (?:\w+ ){0,2}glasses"
)
KISI_ARKASI_DONUK = re.compile(
    r"(?i)\b(?:back (?:turned )?to (?:the )?(?:camera|viewer)|back to us|back view|back turned|turned away from (?:the )?(?:camera|viewer)"
    r"|facing away|walking away|(?:seen|viewed|photographed|pictured|shot) from (?:directly )?(?:behind|the back))\b"
)
KISI_OMUZ_BAKISI = re.compile(r"(?i)\b(?:look\w*|glanc\w*)\b[\w\s,'-]{0,30}\bover (?:\w+ )?shoulder")
KISI_AYNA = ("A waist-up mirror selfie: the person stands facing a wall mirror holding a dark phone at chest height with its "
         "back toward the mirror, looking down at its screen, the mirror frame around the picture.")
KISI_ASIL_YERI = {"sol": "on the left side of the picture", "orta": "in the middle of the group"}

# Resim modeline giden cümleler. Köşeli parantez {} içindekiler çalışırken doldurulur.
KISI_ACILIS = "A photo of a {ozne} in {yer}"
KISI_OZNE = "{yas}-year-old Turkish {cinsiyet}"
KISI_ULKE = "Turkey"
KISI_YER = "{sehir}, Turkey"
KISI_ADIN_YERINE = "the person"
KISI_BASTAKI_OZNE = r"(?i)^the person(?: is)? "
KISI_GIYSI_BASI = "Wearing "
KISI_IFADE_BASI = "Expression: "
KISI_ARKA_PLAN_BASI = "In the background: "
KISI_SART_BASI = "The photo must clearly show: "
KISI_KADRAJ_BASI = "The photo is "
KISI_ISIK_BASI = "Light: "
KISI_YUZ_GORUNUR = "The face is clearly visible. "
KISI_CEVREDEKILER = "Everyone around is over thirty."
KISI_KARE = "An ordinary unedited snapshot"
KISI_GUNDUZ_EKI = " in daylight"
KISI_PORTRE_KADRAJI = "a close shot of the head and shoulders, taken by a friend about a metre away at eye level{yan}"
KISI_YAN_YUZ = ", the face in three-quarter view"
KISI_SELFIE_KOLU = "{kadraj}, one arm reaching toward the camera and holding the phone just outside the picture"
# bu cümleler ışık ayrıca söylenince sahneden atılır
KISI_ISIK_CUMLESI = r"(?i)\b(?:day)?light(?:ing)?\b|\bovercast\b"
KISI_ARKADAN_GORUNMEYEN = ("yuz", "gozler", "kaslar", "burun", "ten", "sakal", "gozluk", "belirgin")
# kadraj ve yüz cümlelerini bulup atar (sette hazır çekim tarifi varken)
KISI_KADRAJ_CUMLESI = re.compile(
    r"(?:" + re.escape(KISI_KADRAJ_BASI) + r"[^.]*\.|" + re.escape(KISI_YUZ_GORUNUR.strip())
    + r"|The main person's face is fully visible\.)\s*"
)

# Yanında birileri olan kare
KISI_GRUP_ACILIS = "A photo of {adet} adults together in {yer}. The other people are all over thirty."
KISI_GRUP_ASIL = "a {ozne}"
KISI_GRUP_GIYSI = "wearing {kiyafet}"
KISI_GRUP_EYLEMI = "{asil}, who is the one {hareket},"
KISI_GRUP_IFADE_BASI = "The main person's expression: "
KISI_GRUP_YUZ = "The main person's face is fully visible."
KISI_GRUP_SELFIE = "An ordinary unedited selfie"
KISI_GRUP_ARKADAS_KARESI = "An ordinary unedited snapshot taken by a friend"

# "sahne: klasik" ayarında referanslı çizim
KISI_KLASIK_AYNI = (
    "Keep the exact same person from the reference image: the same face and facial features, the same eyes, "
    "nose and mouth, the same skin tone, the same hair colour and the same body build."
)
KISI_KLASIK_KISI = "The person is a {ozne}, "
KISI_KLASIK_OZELLIKLER = ("ten", "gozler", "sac", "sakal", "gozluk", "yapi", "belirgin")
KISI_KLASIK_YENI_AN = "Make a candid amateur phone photo of a new moment, with a different scene, clothes, pose and light."
KISI_KLASIK_SAHNE_BASI = "New scene in {yer}: "
KISI_KLASIK_GIYSI_BASI = "Now wearing "
KISI_KLASIK_EYLEM_BASI = "Action and expression: "
KISI_KLASIK_STIL = "Photo style: {stil}"
KISI_CILT = ", natural skin texture with visible pores and slightly uneven tone, ordinary lived-in surroundings."

# Yaşa göre saç, sakal, cilt çizgisi ve gözlük olasılığı
KISI_KIR_YASI = 55
KISI_OLGUN_SAC_YASI = 32
KISI_AK_TEL_YASLARI = (42, 55)
KISI_AK_TEL_OLASILIGI = 0.5
KISI_AK_TEL = " with a few grey strands"
KISI_TIRAS_OLASILIGI = 0.4
KISI_KIR_SAKAL_YASI = 50
KISI_KIR_SAKAL = "greying {sakal}"
KISI_CIZGILER = ((50, " with forehead lines and creases around the mouth"), (38, " with a few smile lines"))
KISI_GOZ = "{bicim} {renk} eyes"
KISI_GOZLUK_YASI = 45
KISI_GOZLUK_OLASILIGI = (0.2, 0.45)
# çekimin selfie ya da ayna karesi olduğu, kadraj cümlesinde bu sözlerden anlaşılır
KISI_SELFIE_IZI = "selfie"
KISI_AYNA_IZI = "mirror selfie"

# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 5 · POZ, SENARYO VE ÇEKİM
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════

# ── Poz kütüphanesi ve hangi sözün hangi pozu seçtiği  (kod/poz.py)
# ad: (menüdeki Türkçe, isteme yazılacak İngilizce); sık istenenler başta
POZ_TEKLI = {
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
POZ_GRUPLAR = {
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
POZ_SORULAN = ("ayakta", "oturan", "yuruyen", "yaslanan", "kollar_kavusuk", "el_sallayan")
# bacaklar görünmezse anlaşılmayan pozlar
POZ_BOYDAN = frozenset((
    "yuruyen", "yuruyen_cantali", "yuruyen_telefonlu", "merdivende", "comelmis", "egilen", "yerde_bagdas",
    "basamakta", "bacak_bacak_ustune", "ayak_caprazli", "bisiklet_tutan", "yuruyen_el_sallayan",
    "yuruyen_bardakli",
))  # fmt: skip
POZ_YUZSUZ = frozenset(("sirti_donuk",))
POZ_OTURMA_ALANI = r"ma (?:odas|grub|grup|takim|salon|alan|yer|bolum)"
POZ_SOZ_KALIPLARI = {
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
    "oturan": rf"\botur(?!um|ak|t|{POZ_OTURMA_ALANI})",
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
POZ_SOZLER = {ad: re.compile(iz) for ad, iz in POZ_SOZ_KALIPLARI.items()}
POZ_EK_OLUMSUZ = re.compile(
    r"(?:tur|dur|tir|dir|t|n)?(?:m[ae](?:y(?:an|en|in|ip|arak|erek|acak|ecek)|sin(?:ler)?\b|d[ae]n\b|mis|z\b|di)|m[iu]yor)"
)
POZ_SONRA_OLUMSUZ = re.compile(
    r"\w*(?:'\w+)?(?: (?:halde|vaziyet\w*|poz\w*|sekil\w*|dur\w*|kur\w*|olarak|olma\w*|olsun|gibi|cek\w*|foto\w*|kare\w*)){0,2}"
    r" (?:degil\w*|olmasin|istemiyorum|istemem|istemiyoruz|olmayan|olmadan|yerine|yok|gerekmiyor)\b"
    r"|\w*(?: (?:dur|cek|yap|ver|kur|koy|sok|bekle|tut|at|otur|ol))"
    r"(?:m[ae](?:sin(?:ler)?\b|y(?:an|en|in|ip)|d[ae]n\b|mis|z\b|di)|m[iu]yor)"
)
# "yürüyüş seven" bir huydur, duruş değil
POZ_HUY = re.compile(r"\w*(?: \w+)? (?:seven|sever|seviyor|sevmeyen|sevdigi|merakli\w*|hobisi|bayilir|bayilan)\b")
POZ_SEHIRLER = (
    "adana adiyaman afyon agri amasya ankara antalya artvin aydin balikesir bilecik bingol bitlis bolu burdur bursa"
    " canakkale cankiri corum denizli diyarbakir edirne elazig erzincan erzurum eskisehir gaziantep giresun gumushane"
    " hakkari hatay isparta mersin istanbul izmir kars kastamonu kayseri kirklareli kirsehir kocaeli konya kutahya"
    " malatya manisa maras mardin mugla mus nevsehir nigde ordu rize sakarya samsun siirt sinop sivas tekirdag tokat"
    " trabzon tunceli urfa usak yozgat zonguldak aksaray bayburt karaman kirikkale batman sirnak bartin ardahan igdir"
    " yalova karabuk kilis osmaniye duzce kadikoy besiktas uskudar sisli beyoglu bakirkoy maltepe kartal pendik"
    " cankaya kecioren yenimahalle karsiyaka bornova nilufer osmangazi"
).split()
# "İzmir'de oturan" ve "Bursada oturuyor" ev adresidir, duruş değil
POZ_IKAMET = re.compile(
    rf"(?:'(?:de|da|te|ta)|\b(?:{'|'.join(POZ_SEHIRLER)})'?(?:de|da|te|ta)|\b(?:semtinde|mahallesinde|ilcesinde|koyunde))"
    r" (?:bir )?(?=otur)"
)
# gövde sözü tek başına
POZ_GOVDE = {
    "ayakta": "ayakta", "oturan": "oturan", "yuruyen": "yuruyen", "yaslanan": "yaslanan", "masada": "masada_kollar",
    "bagdas": "yerde_bagdas", "basamakta": "basamakta", "koltukta": "koltukta", "merdiven": "merdivende",
    "comelme": "comelmis", "egilme": "egilen", "sirt": "sirti_donuk", "omuz": "omuz_ustunden", "yan": "yandan",
    "bacak": "bacak_bacak_ustune", "ayak_capraz": "ayak_caprazli", "geriye": "geriye_yaslanan",
    "one": "one_egilen", "arkalik": "oturan_kol_arkalikta", "selfie": "selfie", "ayna": "ayna_selfie",
    "korkuluk_on": "korkuluga_dirsek", "korkuluk_sirt": "korkuluga_sirt", "duvar_sirt": "duvara_sirt",
    "tezgah_yan": "tezgaha_yaslanan", "donup": "yandan_donup_bakan",
}  # fmt: skip
# el sözü tek başına (kütüphanede hepsi ayakta ya da kendi yerini getirir)
POZ_EL = {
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
POZ_BIRLESIK = {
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
POZ_KAPSAR = {
    "basparmak_cep": ("cep_iki", "cep_tek", "basparmak"), "cep_iki": ("cep_tek",), "bel_iki": ("bel_tek",),
    "bardak_iki": ("bardak",), "icme": ("bardak",), "konusma": ("telefon", "sohbet"), "arkada": ("onde",),
    "doldurma": ("bardak",), "tokusturma": ("bardak",), "cene": ("sac",),
}  # fmt: skip
POZ_OTURUS = ("masada", "bagdas", "bacak", "geriye", "arkalik", "basamakta", "koltukta", "one")
POZ_DIKILIS = ("yuruyen", "yaslanan", "merdiven", "comelme", "egilme", "ayak_capraz", "sirt", "omuz", "yan", "donup")
POZ_KAFILE = {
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
POZ_OTURMA = re.compile(r"\b(?:sit(?:s|ting)?|seated|perched|slouch\w*|seat)\b|\bon the (?:table|knees)\b|\bat (?:a|the) (?:[\w-]+ )?(?:table|desk)\b")
# poz söylenmemiş durağan kare: cep en çok onda bir (10-arastirma.md K9); sözsüz belirsiz kalan pozlar yok (K10, K5)
POZ_DURGUN = ("ayakta",) * 14 + ("el_belde",) * 3 + ("tek_el_cepte",) * 2 + ("ayak_caprazli",)
POZ_DURGUN_OTURAN = ("oturan",) * 3 + ("geriye_yaslanan", "one_egilen")

# "yaslan" sözü ancak bunlardan biri varken duruş sayılır
POZ_YASLANILAN = r"\b(?:duvar|agac|korkulu|kapi|araba|masa|tezgah|direk|direg|trabzan|parmakli|sirt|omuz|omz|dirsek|arka|koltu|geriye)"
POZ_OTURMA_YERI_SOZLERI = (("yerde", "bagdas"), ("basamak", "basamakta"), ("koltuk", "koltukta"), ("egilme", "one"))
# istenmeyen bir duruşun ailesindeki bütün pozlar elenir
POZ_AILELERI = {
    "oturan": ("oturan", "oturup", "masada", "basamakta", "koltukta", "yerde", "geriye", "one_", "bacak", "laptopta", "selfie_oturan"),
    "yuruyen": ("yuruyen",), "selfie": ("selfie", "ayna_selfie"), "yaslanan": ("yaslanan", "duvara", "korkuluga", "tezgaha"),
}  # fmt: skip
POZ_GRUP_KARSILIKLARI = (
    (("selfie", "ayna_selfie"), "selfie"), (("yuruyen",), "yuruyen"), (("masada", "laptopta"), "masada"),
    (("basamakta",), "basamak"), (("korkuluga",), "korkuluk"), (("yerde",), "yerde"),
    (("telefona",), "telefon"), (("isaret",), "isaret"),
)  # fmt: skip
POZ_AYAKTA_SOZU = r"\bstanding\b"
POZ_DURUSTAKI_YER = (r"\b(standing|sitting|seated) (?:\w+ )?(?:at|on|in|by|near|beside) [\w\s'-]+", r"\1")
POZ_KADRAJ_IZLERI = (
    (r"close|head[- ]and[- ]shoulders", "yakin"), (r"waist|knees", "bel"), (r"wide|six metres", "uzak"),
    (r"full[- ](?:length|body)|head to toe|few steps|distance", "boydan"),
)  # fmt: skip

# hangi eylem hangi pozu seçer: (aranan söz, olabilecek pozlar); ilk uyan kazanır, None poz verme demektir
# oturan kişi için; ilk uyan kazanır, None "iskelet kullanma" demektir
POZ_OTURAN = (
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
POZ_OTURMA_YERI = (
    (r"\b(?:table|desk)\b", ("masada_kollar",)),
    (r"\b(?:steps?|stairs?)\b", ("basamakta",)),
    (r"\b(?:ground|floor|grass|sand|blanket|rug)\b", ("yerde_bagdas",)),
    (r"\b(?:sofa|couch|armchair)\b", ("koltukta",)),
)
POZ_AYAKTA = (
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
POZ_GRUP = (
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
# "yaşlanan" sözü "yaslanan" (duruş) sanılmasın
POZ_YASLILIK_SOZU = "yaşl"
# "oturan" sözünün bu kadar harf öncesinde "…da yaşayan" anlamı aranır
POZ_IKAMET_PENCERESI = 30
POZ_EN_COK_KISI = 4
POZ_KUYRUK_AYIRICI = r",| ve "
POZ_PARCA_AYIRICI = r"[;:.,]| ve | ama "

# ── 12 fotoğraflık set: sahneler, günün akışı, bakışlar  (kod/senaryo.py)
SENARYO_ADET = 12
SENARYO_KIMLIK_EYLEMI = "shoulders relaxed, both hands out of the picture, eyes on the lens"
SENARYO_KADRAJ_SIRASI = ("yakin", "boydan", "bel", "selfie", "uzak", "bel", "yakin", "boydan", "selfie", "bel", "boydan", "yakin")
SENARYO_SAATLER = (*("sabah",) * 4, *("ogle",) * 3, *("ikindi",) * 3, *("aksam",) * 2)
SENARYO_TEMALAR = {"hafta_sonu": "Hafta sonu", "is_gunu": "İş günü", "tatil": "Tatil günü", "aksam": "Akşam"}
SENARYO_KIYI = frozenset("istanbul izmir antalya mersin trabzon samsun canakkale mugla ordu rize sinop giresun yalova bodrum fethiye kadikoy besiktas uskudar karsiyaka".split())
SENARYO_VAPUR = frozenset("istanbul izmir canakkale kadikoy besiktas uskudar karsiyaka".split())
SENARYO_HAVALAR = {
    "gunesli": {"sabah": "morning sun", "ogle": "midday sun", "ikindi": "late afternoon sun", "aksam": "evening"},
    "parcali": {"sabah": "partly cloudy morning", "ogle": "partly cloudy midday", "ikindi": "partly cloudy afternoon", "aksam": "evening"},
    "kapali": {"sabah": "overcast morning", "ogle": "overcast midday", "ikindi": "overcast afternoon", "aksam": "evening"},
}
SENARYO_KIYAFET = {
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
SENARYO_ISLER = (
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
SENARYO_GULUS = "an easy smile with the upper teeth just showing"
SENARYO_HAFIF = "a small closed-mouth smile, eyes open as usual"
SENARYO_SAKIN = "a relaxed neutral face with closed lips"
SENARYO_UYKULU = "a calm relaxed face with warm eyes"
SENARYO_SAHNELER = {
    # yakın
    "pencere": ("ev-pencere", "Sabah, pencere önü", "a living room at home beside a window with plants on the sill", "ayakta",
                "standing with the weight on one leg, shoulders turned a little, one hand resting on the window sill, eyes on the lens", SENARYO_HAFIF, "ev"),
    "mutfak_kahve": ("ev-mutfak", "Sabah kahvesi", "a home kitchen with a kettle and a breakfast plate on the counter", "bardak_iki_elle",
                     "holding a warm mug with both hands at chest height, eyes on the lens", SENARYO_UYKULU, "ev"),
    "balkon_yuz": ("ev-balkon", "Balkonda sabah", "a small home balcony with flower pots and a tea glass on a stool", "ayakta",
                   "leaning one shoulder on the balcony door frame, one hand in a pocket, head tipped a little, eyes on the lens", SENARYO_HAFIF, "ev"),
    "is_kapisi": ("is-giris", "İşe başlarken", "the entrance hall of an office building with adults passing further back", "ayakta",
                  "standing just inside the door with a bag strap on one shoulder, eyes on the lens", SENARYO_HAFIF, ""),
    "kafe_dusunen": ("kafe", "Kafede bir mola", "a corner table in a small cafe with used tea glasses", "masada_cene_elde",
                     "sitting at the table with the chin resting in one palm and the other forearm on the table, eyes on the lens", SENARYO_SAKIN, ""),
    "park_yuz": ("koru", "Ağaç altında", "a quiet tree shaded bench beside a walking path", "sacini_duzelten",
                 "brushing the hair back with one hand while the other arm hangs loosely, eyes on the lens", SENARYO_HAFIF, ""),
    "carsi_yuz": ("carsi", "Çarşıda", "a lively market street with striped awnings and adults shopping", "ayakta",
                  "pausing between the stalls, body half turned, one hand holding a cloth bag at the side, head turned back to the lens, eyes on the lens", SENARYO_SAKIN, ""),
    "gece_masa": ("lokanta", "Akşam yemeği", "a small restaurant table with shared plates, water glasses and adult diners behind", "masada_cene_elde",
                  "sitting with one elbow on the tablecloth and the chin in that palm, the other hand beside the plate, eyes on the lens", SENARYO_GULUS, "aksam"),
    "gece_balkon": ("ev-balkon", "Balkonda akşam", "a home balcony with a tea tray and lit windows across the way", "bardak_iki_elle",
                    "holding a tea glass with both hands at chest height, eyes on the lens", SENARYO_HAFIF, "aksam"),
    "gece_sokak_yuz": ("sokak", "Dönüş yolunda", "a city street with lit shop windows and adults walking home", "ense_kasiyan",
                       "rubbing the back of the neck with one hand, the other hand at the side, eyes on the lens", SENARYO_HAFIF, "aksam"),
    "gece_kafe": ("kafe", "Akşam çayı", "a warm cafe with small tables and adults talking further back", "bardak_icen",
                  "lifting a tea glass to the lips with one hand, eyes looking over the rim to the lens", SENARYO_UYKULU, "aksam"),
    "gece_pencere": ("ev-salon", "Akşam evde", "a living room at home in the evening with a sofa and full bookshelves", "ayakta",
                     "standing with one hip against the back of the sofa, one hand resting on it, head tipped a little, eyes on the lens", SENARYO_HAFIF, "aksam"),
    # bel
    "kahvalti": ("ev-mutfak", "Kahvaltı", "a home kitchen table with bread, olives and tea glasses", "masada_bardak",
                 "sitting at the table holding a tea glass in one hand, the other forearm on the table, eyes looking to the friend side", SENARYO_HAFIF, "ev ark"),
    "bitki": ("ev-balkon", "Çiçeklerle", "a home balcony crowded with potted plants and a watering jug", "elde_is",
              "watering a flower pot with a small watering can held in one hand, the other hand holding a leaf aside, head still tipped toward the plant, eyes lifted into the lens", "a small pleased closed-mouth smile", "ev"),
    "evden_cikis": ("ev-giris", "Çıkmadan önce", "a home hallway with coats on hooks and a shoe rack", "canta_askili",
                    "settling a bag strap on one shoulder with one hand, the other arm hanging, eyes on the lens", SENARYO_HAFIF, ""),
    "is_masasi": ("is-masa", "Masa başında", "{is_masa}", "elde_is",
                  "holding {is_esya} in both hands and checking it, eyes down on it", "lips lightly pressed in concentration", ""),
    "is_sohbet": ("is-saha", "Öğle arasında iş", "{is_saha}", "tek_el_cepte",
                  "standing with one hand in a trouser pocket and {is_esya} in the other, eyes on the colleague beside", SENARYO_HAFIF, "isark"),
    "kafe_bardak": ("kafe", "Kahve molası", "a sunny cafe table by the front window with cups and a sugar bowl", "masada_bardak",
                    "sitting at the table holding a cup with one hand, the other hand flat on the table, eyes on the friend across", SENARYO_GULUS, "ark"),
    "carsi_bel": ("carsi", "Pazar alışverişi", "a neighbourhood market with crates of fruit and an adult vendor weighing tomatoes", "elde_is",
                  "standing still at the fruit crates, leaning a little toward them, holding up one tomato in the right hand to look it over, a cloth shopping bag hanging from the left forearm, eyes on the tomato", "a small closed-mouth smile", "ark"),
    "kitapci": ("kitapci", "Kitapçıda", "a narrow bookshop with crowded shelves and an adult bookseller at the back", "kitap_okuyan",
                "reading an open book held in both hands at chest height, eyes on the page", SENARYO_SAKIN, ""),
    "sahil_cay": ("sahil", "Sahilde çay", "a seaside promenade with a tea stall and adults at the railing", "bardak_tutan",
                  "holding a tea glass at chest height in one hand, the other arm relaxed, eyes on the water", SENARYO_HAFIF, "kiyi ark"),
    "meydan_bel": ("meydan", "Meydanda", "a quiet town square with benches and two old men playing backgammon", "telefona_bakan",
                   "checking a phone held in one hand at stomach height, the other arm at the side, eyes down on the screen", SENARYO_SAKIN, ""),
    "atolye": ("atolye", "Atölyede bir saat", "a pottery workshop with shelves of bowls and an adult potter at the wheel", "elde_is",
               "turning a small unglazed bowl in both hands, looking closely at it", "lips slightly apart, face at rest", "ark"),
    "gece_sokak_bel": ("sokak", "Akşam sokakta", "a lively evening street with lit food stalls and adults eating", "bardak_tutan",
                       "holding a paper cup at chest height, the other hand in a jacket pocket, eyes on the friend beside", SENARYO_GULUS, "aksam ark"),
    "gece_sofra": ("ev-mutfak", "Evde sofra", "a home dinner table with shared plates and half filled glasses", "masada_kollar",
                   "sitting with both forearms resting on the table, one hand over the other, eyes on the person speaking", SENARYO_HAFIF, "aksam ark"),
    "gece_meydan": ("meydan", "Meydanda akşam", "a quiet town square with lit shop windows and an old man closing his stall", "kollar_kavusuk",
                    "standing with arms folded loosely, looking across the square with calm eyes", SENARYO_HAFIF, "aksam"),
    # selfie
    "sf_ev": ("ev-salon", "Evden selfie", "a living room at home with a sofa, books and a folded blanket", "selfie",
              "one arm stretched to hold the phone and the other hand resting on a cushion, eyes on the lens", SENARYO_HAFIF, "ev"),
    "sf_balkon": ("ev-balkon", "Balkon selfiesi", "a home balcony with laundry pegs and rooftops behind", "selfie_yukaridan",
                  "holding the phone a little above eye level with one arm, the other hand on the railing, eyes on the lens", SENARYO_GULUS, "ev"),
    "sf_is": ("is-mola", "Mola selfiesi", "a small office kitchen with a kettle and mugs on a shelf", "selfie",
              "holding the phone at arm's length, the other hand holding a mug, eyes on the lens", SENARYO_GULUS, "isark"),
    "sf_cay": ("cay-bahcesi", "Çay bahçesi selfiesi", "a tea house terrace with small tables, tea glasses and two old men playing backgammon", "selfie_oturan",
               "sitting at a small table and holding the phone out with one arm, the other hand on a tea glass, eyes on the lens", SENARYO_GULUS, "ark"),
    "sf_sokak": ("sokak", "Yolda selfie", "an old city street with shop fronts and adults walking", "selfie",
                 "holding the phone at arm's length and pointing down the street with the other hand, eyes on the lens", SENARYO_GULUS, "ark"),
    "sf_vapur": ("vapur", "Vapurda selfie", "the open deck of a city ferry above the sea with adults on benches", "selfie",
                 "holding the phone out with one arm, the other hand on the rail, hair blowing, eyes on the lens", SENARYO_GULUS, "vapur ark"),
    "sf_park": ("koru", "Ağaçlar altında selfie", "a quiet tree shaded lawn with an old man reading a newspaper far off", "selfie_oturan",
                "sitting on the grass with one arm holding the phone out and the other hand in the lap, eyes on the lens", SENARYO_HAFIF, "ark"),
    "sf_gece": ("lokanta", "Akşamdan hatıra", "a small restaurant with shared plates on the table and adult diners", "selfie_oturan",
                "sitting at the table and holding the phone out with one arm, the other hand around a glass, eyes on the lens", SENARYO_GULUS, "aksam ark"),
    "sf_gece_sokak": ("sahil", "Gece sahil selfiesi", "a seaside promenade with ferry lights on the water and adults strolling", "selfie",
                      "holding the phone at arm's length, the other hand holding the jacket collar, eyes on the lens", SENARYO_HAFIF, "aksam kiyi ark"),
    "sf_gece_meydan": ("meydan", "Gece meydan selfiesi", "a quiet town square with lit shop windows and a waiter stacking chairs far off", "selfie",
                       "holding the phone out with one arm, the other hand waving a little beside the face, eyes on the lens", SENARYO_GULUS, "aksam ark"),
    # boydan
    "kapi_onu": ("sokak", "Yola çıkış", "a residential street in front of an apartment door with leaning bicycles", "yuruyen",
                 "walking out mid-step with one arm swinging and keys in the other hand, eyes on the way ahead", SENARYO_SAKIN, ""),
    "ev_ici": ("ev-salon", "Evde rahat sabah", "a living room at home with a sofa, a rug and a side table", "yerde_bagdas",
               "sitting cross-legged on the rug with an open magazine in the lap and one hand turning the page, eyes on it", SENARYO_SAKIN, "ev"),
    "balkon_boy": ("ev-balkon", "Balkonda güne başlarken", "a roomy home balcony with a chair, plants and rooftops beyond", "ayak_caprazli",
                   "standing with ankles crossed and one hand on the railing, the other holding a mug, eyes out over the roofs", SENARYO_HAFIF, "ev"),
    "ev_merdiven": ("merdiven", "Merdivende", "an apartment stairwell with a worn handrail and post boxes", "merdivende",
                    "climbing a step with one hand on the handrail and the other holding a paper bag, eyes on the steps", SENARYO_SAKIN, ""),
    "is_yuru": ("is-yolu", "İşe yürürken", "a morning street with a bus stop and adults heading to work", "yuruyen_cantali",
                "walking with a bag in one hand, the other arm swinging, eyes ahead", SENARYO_SAKIN, ""),
    "is_ayak": ("is-saha", "{is_adi}", "{is_saha}", "iki_el_cepte",
                "standing with one shoulder toward the camera, one hand in a trouser pocket and a mug in the other at waist height, eyes on the lens", SENARYO_HAFIF, ""),
    "bisiklet": ("koru", "Bisikletle tur", "a quiet tree lined walking path with empty benches", "bisiklet_tutan",
                 "standing beside a bicycle with both hands on the handlebars, eyes on the lens", SENARYO_GULUS, ""),
    "park_basamak": ("basamak", "Basamakta soluklanma", "a quiet flight of wide stone steps under old trees, two old men playing backgammon higher up", "basamakta",
                     "sitting on a step with forearms on the knees and fingers loosely laced, eyes to the friend beside", SENARYO_HAFIF, "ark"),
    "carsi_yuru": ("carsi", "Çarşıda dolaşma", "a bazaar lane with hanging lanterns and adult shopkeepers", "elde_is",
                   "stopped at a shop stand, weight on the back foot, holding a small copper coffee pot in both hands at waist height and showing it to the friend, head turned to the friend, eyes on the friend", SENARYO_HAFIF, "ark"),
    "duvar": ("sokak-arasi", "Renkli sokakta", "a narrow old street with painted house walls and a cat on a chair", "yaslanan",
              "leaning one shoulder against the wall with arms relaxed and feet crossed, eyes on the lens", SENARYO_HAFIF, ""),
    "vapur_boy": ("vapur", "Vapurda", "the deck of a city ferry with wooden benches, gulls and adults at the rail", "ayak_caprazli",
                  "standing with ankles crossed, one hand on the rail and the other in a pocket, eyes on the water", SENARYO_SAKIN, "vapur"),
    "gece_yuru": ("sokak", "Akşam yürüyüşü", "an evening street with lit shop windows and adults walking home", "yuruyen",
                  "walking mid-step with both arms swinging loosely, eyes ahead", SENARYO_HAFIF, "aksam ark"),
    "gece_kapi": ("ev-giris", "Eve dönüş", "the lit entrance of an apartment building on a quiet street", "ayak_caprazli",
                  "standing with ankles crossed, keys in one hand and the other arm relaxed, eyes on the lens", SENARYO_UYKULU, "aksam"),
    "gece_sahil": ("sahil", "Sahilde akşam", "a seaside promenade with benches and adults strolling by the water", "yaslanan",
                   "leaning a shoulder on a signpost with one hand in a pocket and the other relaxed, eyes on the water", SENARYO_HAFIF, "aksam kiyi"),
    "gece_park": ("koru", "Ağaçlar altında akşam", "a quiet tree lined walking path in the evening with empty benches", "iki_el_cepte",
                  "stopped mid-path with one foot ahead, one hand in a pocket and the other pushing the hair off the forehead, eyes on the lens", SENARYO_HAFIF, "aksam"),
    # uzak
    "uzak_sahil": ("sahil", "Kıyı boyunca", "a long seaside promenade with boats on the water and adults strolling", "yuruyen",
                   "walking along mid-step with a jacket over one arm and the other arm swinging, eyes on the sea", SENARYO_SAKIN, "kiyi"),
    "uzak_vapur": ("vapur", "İskelede", "a ferry pier with a moored boat, gulls and waiting adults", "ayakta",
                   "standing side-on to the camera with one forearm resting along the railing and the other hand in a pocket, head turned, eyes on the boat", SENARYO_SAKIN, "vapur"),
    "uzak_park": ("koru", "Ağaçlı yolda", "a quiet long walking path under tall trees, an old man sweeping leaves far off", "yuruyen",
                  "walking along the path with arms swinging, eyes ahead", SENARYO_SAKIN, ""),
    "uzak_meydan": ("meydan", "Meydandan geçerken", "a quiet wide town square with old stone buildings and a vendor arranging his simit cart far off", "canta_askili",
                    "standing still with both feet on the ground, one foot half a step ahead and the weight on the back foot, both hands holding the bag in front of the body, head turned, looking at the old houses off to one side", "a small closed-mouth smile", ""),
    "uzak_tepe": ("seyir", "Seyir tepesi", "a hilltop viewpoint with a low wall, the city roofs below and a few adults further along", "eller_arkada",
                  "standing with both hands clasped behind the back, eyes on the view", SENARYO_HAFIF, ""),
    "uzak_gece": ("meydan", "Işıklar yanarken", "a quiet wide town square with lit shop windows and a shopkeeper rolling down a shutter far off", "yuruyen",
                  "walking across mid-step with arms swinging, eyes ahead", SENARYO_SAKIN, "aksam"),
}
# tema: sırayla 12 anın aday sahneleri; kadraj KADRAJ_SIRASI ile aynı
SENARYO_AKISLAR = {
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
SENARYO_YERDE = {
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
SENARYO_CEKIMLER = {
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
SENARYO_MANZARA = re.compile(r"(?i)\b(?:sea|seaside|ferry|hilltop|viewpoint|balcony|rooftops|railing)\b")
SENARYO_SAKIN_YOL = "a quiet tree lined walking path, two old men playing backgammon far off"
SENARYO_COCUKLU_YER = re.compile(r"(?i)\b(?:park|playground|picnic|school\w*|famil\w*|fun ?fair|amusement)\b")
SENARYO_SET_IZI = re.compile(r"^\s*/?set\b|\b(?:fotografli[kg]|karelik|(?:on iki|12)'?l[iu]k) (?:bir )?(?:foto\w* )?set\w*|\bfoto\w* set(?:i|ini)\b")
SENARYO_SET_SOZU = re.compile(
    r"(?i)^\s*/set\b|^\s*set\b|(?:\b(?:12|on iki)\s*(?:'?l[iıuü]k\s*)?)?(?:\b(?:fotoğraf\w*|foto\w*|kare\w*)\s*)?"
    r"\bset(?:i|ini|leri)?\b(?:\s+(?:çiz|yap|hazırla|oluştur|üret)\w*)?|\b(?:12|on iki)\s*(?:tane\s*|adet\s*)?(?:fotoğraf|foto|kare)\w*"
)
SENARYO_ICIN = re.compile(r"(?i)^\s*(?:için\b)|\b(?:için)\s*(?=$|[,.])")
SENARYO_TEMA_IZLERI = (
    ("hafta_sonu", r"hafta ?sonu"), ("tatil", r"\btatil"),
    ("is_gunu", r"\b(?:is|calisma|mesai) gun|\bmesai"), ("aksam", r"\baksam|\bgece\b"),
)
SENARYO_YURUR = re.compile(r"\b(?:walk\w*|stroll\w*|mid-step)\b")
# donuk bakışın nedeni: her karede mercek ve aynı kapalı ağızlı gülümseme
SENARYO_MERCEK = re.compile(r"(?:,\s*)?(?:head )?(?:turned (?:back )?to the lens, )?eyes (?:looking over the rim )?(?:on|to|up to|lifted into) the lens")
SENARYO_MERCEGE_EN_COK = 2
# bakışın hep görünen bir hedefi olur: yanındaki, eldeki nesne ya da fotoğrafı çeken
SENARYO_BOS_BAKIS = re.compile(
    r"\blooking (?:far |straight )?(?:ahead|off|out|across|away|at the old)|\beyes (?:ahead|off to|on the (?:view|sea|boat|water|way)|"
    r"a little to one side|on something|following)|\bgazing\b|^head turned$"
)
SENARYO_ELDEKI = re.compile(r"\b(phone|mug|tea glass|glass|cup|bag|book|magazine|bottle|keys|bowl|folder)\b")
SENARYO_SESLENILMIS = (
    "turned to the lens as if just called by name, eyes on the lens, about to answer",
    "eyes on the lens, reacting to something the person taking the picture has just said",
)
SENARYO_ARKADASA = ("eyes on the friend's face, saying something", "eyes on the friend's face, listening and about to answer")
SENARYO_CANLI_IFADELER = (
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

# sette kare türüne göre denenecek hazır çekimler (adlar SENARYO_CEKIMLER'dedir)
SENARYO_ADAYLAR = {
    "selfie_ic": ("sf_yuksek", "sf_yakin", "sf_ayna"), "selfie": ("sf_yuksek", "sf_yakin"), "selfie_manzara": ("sf_manzara", "sf_omuz"),
    "yakin": ("kesik",), "masa": ("masa", "omuz_arkasi"), "ic": ("habersiz",), "basamak": ("alttan",),
    "yuruyen": ("yandan", "ustten", "boydan"), "durus": ("boydan",), "durus_manzara": ("arkadan", "donus"), "bank": ("bank",),
}  # fmt: skip
SENARYO_EKLEME = r"\bekle|\byeniden\b"
SENARYO_ON_IKI = r"\b(?:12|on iki) (?:tane |adet )?(?:foto|kare)"
SENARYO_KISI_EKI = ", bir kişi"
SENARYO_RASTGELE_TEMALAR = ("hafta_sonu", "is_gunu", "tatil")
# bir söz iki kez yazılıysa o hava iki kat sık gelir
SENARYO_HAVA_PAYI = ("gunesli", "gunesli", "parcali", "kapali")
SENARYO_TEMA_GIYSISI = {"hafta_sonu": "gun", "is_gunu": "is", "tatil": "tatil", "aksam": "gun"}
SENARYO_AKSAM_ISIGI = "evening"
SENARYO_EYLEM_ARALIGI = 4
SENARYO_SELFIE_EYLEMI = "holding the phone at arm's length, the other arm relaxed, eyes on the lens"
SENARYO_ELDEKINE_BAKIS = "eyes down on the {nesne} in the hand"
SENARYO_TELEFONA_BAKIS = "holding a phone in one hand and reading a message, eyes down on the screen"
SENARYO_RAHAT_DURUS = "standing relaxed"
SENARYO_SELFIE_KADRAJI = "an arm's-length selfie"
SENARYO_ARKA_IZI = "back to the camera"
SENARYO_TELEFON_IZI = "phone"
SENARYO_BASTAKI_EDAT = r"(?i)^(?:in|at|on) "

# ── Kıyafet havuzu, duruş, bakış, kadraj, ortam  (kod/yonetmen.py)
YONETMEN_KIYAFETLER = (
    "a plain grey sweatshirt", "a creased light blue shirt", "a dark green zip jacket", "a plain white t-shirt",
    "a brown knitted sweater", "a navy fleece", "a checked flannel shirt", "a beige cardigan over a plain top",
)  # fmt: skip
# Poz verilmemiş anlar: ağırlık bir yanda, gövde hafif dönük, ellerin tek bir işi var.
YONETMEN_AYAKTA = (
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
YONETMEN_OTURAN = (
    "sitting sideways on the seat, one arm resting along the backrest",
    "turned in the seat to look back over one shoulder",
    "slouched back comfortably, one hand resting in the lap, the other arm stretched to the side",
    "sunk back into the seat, chin slightly lowered, hands loosely linked low on the stomach",
    "turning from a conversation toward the camera, one forearm still on the table",
)
# Yüzü kapatan ya da küçülten duruşlar kimlik portresinde kullanılmaz.
YONETMEN_AYAKTA_SAHNE = ("caught mid-step while walking, one arm swinging", "pushing a strand of hair off the forehead, one knee relaxed")
YONETMEN_OTURAN_SAHNE = (
    "sitting sideways, one elbow propped up and the chin resting on that hand",
    "leaning forward with both forearms on the knees, head tilted a little",
)
YONETMEN_MESAFELER = (
    "knees-up from a few steps away",
    "waist-up, a little off centre",
    "from a few steps away, the person left of centre",
    "full length from a few steps back, the person in the middle",
)
YONETMEN_YARIM_AN = "caught in the middle of it, leaning a little to one side"
YONETMEN_BOYDAN = "full length from a few steps back, the whole body and both feet in the picture"
YONETMEN_BOY_ISTER = re.compile(r"(?i)\b(?:walk\w*|stroll\w*|run\w*|jump\w*|danc\w*|climb\w*|stairs?|squat\w*|crouch\w*|kneel\w*|bicycle|bike)\b")
YONETMEN_OTURMA_YERI = re.compile(r"\b(?:sit\w*|seated|chair|sofa|couch|bench|table|desk|caf[eé]|office|kitchen|living room)\b", re.I)
YONETMEN_DURAGAN = re.compile(
    r"^(?:(?:standing|sitting|seated|posing)(?: (?:still|upright|straight|(?:at|on|in|by|near|beside|next to|in front of) [\w\s'-]+))?"
    r"|(?:with )?(?:both )?(?:(?:her|his|their) )?(?:hands?|arms?) (?:are )?(?:clasped|folded|crossed|resting|relaxed|by|at|in)\b[\w\s'-]*"
    r"|smil\w*(?: [\w\s]+)?|look\w* [\w\s]+)$",
    re.I,
)
YONETMEN_BAKISLAR = (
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
YONETMEN_PORTRE_BAKISLARI = tuple(YONETMEN_BAKISLAR[i] for i in (0, 1, 2, 3, 5, 9, 10, 11))
YONETMEN_EYLEM_BAKISI = (
    (r"read\w*|book|page", "eyes lowered to the page, upper lids covering them halfway, lips slightly parted"),
    (r"needle|sew\w*|thread\w*|stitch\w*|repair\w*|mend\w*", "eyes narrowed on the work held close, brows drawn together, lips pursed"),
    (r"writ\w*|draw\w*|chart|file|notebook|paper\w*|measur\w*|cut\w*|cook\w*|chop\w*", "head bowed over the work, eyes down on the fingertips, lips pressed in concentration"),
    (r"sip\w*|drink\w*", "eyes lowered to the rim of the cup, lips pushed forward to blow across it"),
    (r"talk\w*|chat\w*|laugh\w*", "mid-word, lips parted, eyes on someone just beside the camera"),
)
YONETMEN_KADRAJLAR = (
    "snapped from a few steps away, the person left of centre",
    "shot from a few steps away with too much room above the head and a slightly tilted horizon",
    "close and a little crooked, the top of the head near the frame edge",
    "waist-up, the camera held a bit low, the person near the right third",
    "taken from the side while the person is busy, not centred",
    *("snapped straight on, the person roughly in the middle, the camera level",) * 3,
)
YONETMEN_ISIKLAR = (
    "flat overcast daylight with muted colours",
    "dim warm ceiling bulbs with an orange cast and soft shadows",
    "harsh direct phone flash, bright face, darker background and a hard shadow behind",
    "grey window light from one side, the other side of the face in shadow",
    "soft late afternoon daylight from the front",
    "mixed shop lighting, a little greenish, with a blown-out window",
)
YONETMEN_CEVRELER = (
    "the place looks lived-in and a little untidy",
    "everyday clutter on the surfaces around",
    "nothing in the place has been tidied or arranged for the picture",
    "the background is ordinary and a bit busy",
)
YONETMEN_KAPANIS = (
    "The person is alone in the foreground. An ordinary snapshot from a mid-range phone, slightly imperfect framing, "
    "natural muted colours, natural skin texture with visible pores"
)
YONETMEN_ISTENEN = re.compile(r"kamera|\bbak|g[uü]l(?:s[uü]n|[uü]ms|er|[uü]c)|\bpoz|selfie|ifade|\ba[gğ]la|somurt|ciddi|yakın|uzak|boydan", re.I)
YONETMEN_POZ = re.compile(r"\b(?:look\w*|camera|gaz\w+|smil\w+|grin\w*|posing|poses?|close[- ]?up|waist[- ]?up|full[- ]?body|portrait)\b", re.I)
YONETMEN_IFADE = re.compile(r"\b(?:look\w*|camera|gaz\w+|smil\w+|grin\w*|laugh\w*|eyes)\b", re.I)
YONETMEN_MESAFE = re.compile(r"\b(?:close[- ]?up|waist[- ]?up|full[- ]?body|selfie|from (?:a )?distance)\b", re.I)

YONETMEN_OTURMA_SOZU = r"(?i)\b(?:sit\w*|seated)\b"
YONETMEN_HAREKET_AYIRICI = r",|\band\b"
YONETMEN_BAKIS_AYIRICI = r"(?<=[.!?;])\s+|,\s*|\s+and\s+(?=(?:is )?(?:look|smil|gaz))"

# ── Bakış ve yüz ifadesi  (kod/cekim.py)
# tür: (objektife bakanlar, başka yere bakanlar). Başka yere bakanlarda "camera" ve "lens" geçmez:
# model adı geçen şeye baktırıyor.
CEKIM_BAKIS = {
    "kimlik": (("face turned very slightly to one side, eyes on the lens", "head tipped a little, eyes on the lens",
                "chin a little down, eyes raised to the lens"), ()),
    "selfie": (("head tilted, eyes on the lens", "chin slightly down, eyes raised to the lens",
                "face turned a little to the left, eyes back on the lens", "face turned a little to the right, eyes back on the lens"),
               ()),
    "portre": (("face in three-quarter view, eyes back on the lens", "head tipped to one side, looking into the camera",
                "looking back into the camera over one shoulder"),
               ("head turned to the left, looking at the person next to them",
                "looking down at something held in one hand, eyelids lowered")),
    "poz": (("head tipped to one side, looking into the camera",
             "chin slightly down, eyes raised into the camera"),
            ("head turned to the right, answering someone right beside them",
             "chin lowered, looking down at something held in both hands")),
    "is": (("head still bent over the work, eyes lifted to the camera",),
           ("head bowed, eyes down on what the hands are doing", "face tipped down to the work, eyelids lowered",
            "looking closely at what the hands are holding")),
    "yuruyus": (("face turned over the shoulder, glancing into the camera",),
                ("face in three-quarter view, glancing at the person walking alongside", "head turned to look into a shop window right alongside",
                 "eyes down on the path just ahead")),
    "oturma": (("looking up into the camera from the seat",),
               ("head turned to the side, listening to the person at the next chair", "looking down into the glass held in both hands",
                "face in profile, talking to the person beside them")),
}
CEKIM_LENS_ORANI = {"kimlik": 100, "selfie": 85, "portre": 75, "poz": 70, "is": 15, "yuruyus": 35, "oturma": 35}
CEKIM_IFADELER = (
    *("a relaxed neutral face with closed lips",) * 3, "lips slightly apart, face at rest", "a relaxed face at rest, lips together, eyes open as usual",
    *("a faint smile on one side of the mouth",) * 2, *("a small closed-mouth smile, eyes open as usual",) * 2,
    *("an easy smile with the upper teeth just showing",) * 2,
)
# sahip ilk portrede hafif sıcak ifade istedi; bu portre yüz aktarımının da kaynağı
CEKIM_SICAK_IFADELER = (
    "a faint smile on one side of the mouth", "a small closed-mouth smile, eyes open as usual",
    "an easy smile with the upper teeth just showing",
)
CEKIM_IS_IFADELERI = ("lips lightly pressed in concentration", "a relaxed neutral face with closed lips",
                *("lips slightly apart, face at rest",) * 2)
CEKIM_IS_IZI = re.compile(
    r"(?i)\b(?:tying|tie[sd]?|arrang\w*|knot\w*|pour\w*|stir\w*|water(?:ing|s)|peel\w*|wash\w*|fold\w*|wrap\w*|sort\w*|paint\w*"
    r"|knead\w*|read\w*|writ\w*|draw\w*|sew\w*|stitch\w*|thread\w*|mend\w*|repair\w*|fix\w*|cut\w*|cook\w*|chop\w*|measur\w*|typ\w*|scroll\w*)\b"
)
CEKIM_YURUME_IZI = re.compile(r"(?i)\b(?:walk\w*|stroll\w*|crossing|climbing)\b")
CEKIM_OTURMA_IZI = re.compile(r"(?i)\b(?:sit\w*|seated)\b")
CEKIM_POZ_IFADELERI = (
    *("a relaxed neutral face with closed lips",) * 4, *("an easy smile with the upper teeth just showing",) * 4,
    *("a small closed-mouth smile, eyes open as usual",) * 2,
)


# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 6 · IŞIK VE HAVA
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════

# kod/isik.py
ISIK_GECE = re.compile(r"\b(night|evening|dusk|midnight|blue hour)\b", re.IGNORECASE)
ISIK_DIS = re.compile(r"\b(balcony|pavement|street|garden|park|beach|stall|market|square|terrace|ferry|seaside|outside|yard)\b", re.IGNORECASE)
ISIK_IC = re.compile(r"\b(office|kitchen|room|home|shop|bookshop|bookstore|cafe|café|restaurant|workshop|garage|library|clinic|table|bathroom|bedroom|hallway|corridor|stairwell|lobby|elevator|gym|classroom|hospital|salon|barbershop|barber|museum|bar|pub|bakery|store|studio|mall|couch|sofa)\b", re.IGNORECASE)
ISIK_ARAC = re.compile(r"\b(inside (?:a|the) (?:car|bus|train)|in (?:a|the) (?:car|bus|train)|driver's seat|passenger seat|car seat)\b", re.IGNORECASE)
# ad: (gök, gölge, ılık, sıcak, soğuk giysi ağırlığı)
ISIK_HAVA = {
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
ISIK_TEMASSIZ = {"ters", "gece", "mavi_saat", "kar"}
ISIK_GUNESLI = {"gunes_alcak", "gunes_tepe", "parcali"}
ISIK_DUZ = {"kapali", "acik_golge", "ince_bulut"}
# (mekân, güneşli, düz, ıslak, gölgenin oturduğu şey)
ISIK_YERLER = (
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
ISIK_AGAC = re.compile(r"(?i)\b(park|garden|yard|tree|trees|orchard|terrace)\b")
ISIK_TEMAS = "A thin dark line of shade sits right under every {}."
ISIK_RUZGAR = "A breeze blows a few strands of hair across the face, lifts loose fabric and leans awning edges and flags the same way."
ISIK_ODA_ISIGI = {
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
ISIK_ODALAR = (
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
ISIK_ODA_AGIRLIK = {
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
ISIK_YASANMIS = {
    "salon": "The room is lived in: crowded shelves and framed pictures on the wall, a charger cable, a folded blanket, and a glass cut off by the bottom edge of the picture.",
    "kitchen": "The kitchen is in everyday use: a crowded counter, a tea towel over a handle, mismatched jars, a plastic bag, and a mug cut off by the bottom edge of the picture.",
    "yatak": "The room is lived in: clothes over a chair, an open wardrobe, cables and small bottles on the bedside table.",
    "ofis": "The office is in everyday use: stacked folders, sticky notes, a wall calendar, tangled cables, a coat over a chair and a water bottle cut off by the bottom edge of the picture.",
    "kafe": "The place is busy and ordinary: used glasses and napkins, mismatched chairs, and another table's edge cutting into the bottom of the picture.",
    "lokanta": "The place is busy and ordinary: a water bottle, a bread basket and crumpled napkins in front, and someone's sleeve cut off by the edge of the picture.",
    "dukkan": "The shop is crowded: packed shelves, boxes on the floor and handwritten price cards.",
    "atolye": "The workshop is crowded: tools lying about, boxes, rags and a tangle of cables.",
}
# kullanıcının sözü her zaman havuzdan önce gelir
ISIK_ISTEK_DIS = (
    (r"after (?:the )?rain|wet (?:ground|street|pavement|road)", "islak"), (r"\brain", "yagmur"), (r"\bsnow", "kar"), (r"\bnight\b|midnight", "gece"),
    (r"evening|dusk|blue hour", "aksam"), (r"partly", "parcali"), (r"overcast|cloud", "kapali"), (r"\bfog|\bmist|\bhaz[ey]", "ince_bulut"),
    (r"\bnoon|midday", "gunes_tepe"), (r"sunset|golden|backlit", "ters"), (r"\bsun|morning|afternoon", "gunes_alcak"),
)
ISIK_ISTEK_IC = (
    (r"\bflash", "flas"), (r"fluorescent", "floresan"), (r"\bbulb|ceiling", "tavan"), (r"window", "pencere_yan"),
)
# adı verilen lamba, mum ya da neon olduğu gibi kalır
ISIK_OZEL = re.compile(r"\b(lamp|lamps|candle|candles|neon|from the front)\b", re.IGNORECASE)
ISIK_ARKADAKILER = "The whole picture is in focus from front to back, so everything behind is as clear as the face."
ISIK_ARKADAKILER_IC = "The whole room is in focus from front to back, brighter near the light and dimmer further from it."

ISIK_SOGUK_GIYSI = r"(?i)coat|parka|padded|puffer|fleece|\bscarf"
ISIK_ILIK_GIYSI = r"(?i)jacket|sweat|sweater|jumper|cardigan|hoodie|blazer"
ISIK_SICAK_GIYSI = r"(?i)t-shirt|tank|shorts|sleeveless"
ISIK_AMPUL_OLASILIGI = 0.5
ISIK_AKSAM_PAYI = {"mavi_saat": 40, "gece": 60}
ISIK_YANLAR = ("left", "right")
ISIK_RUZGAR_SOZU = r"(?i)\bwind|breez"
# prompt'ta bunlardan biri varsa kare geniştir; KISI_CEVREDEKILER ve grup cümlesindeki sözler
ISIK_GENIS_KARE_IZLERI = ("Everyone around", "together")


# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 7 · ÇİZİM VE YÜZ: model, adım, boyut, yüz benzerliği ve aktarımı
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════

# ── Boyut, oran, adım, deneme sayısı, benzerlik hedefi  (kod/ciz.py)
CIZIM_BOYUT = 1024
CIZIM_HIZLI_BOYUT = 768
CIZIM_TAM_BOYUT = CIZIM_BOYUT
CIZIM_ORANLAR = {"kare": (1, 1), "dikey": (7 / 8, 75 / 64), "yatay": (75 / 64, 7 / 8)}
CIZIM_ADIM = {"portre": 8, "temel": 30, "sahne": 4, "yuz": 4}
CIZIM_EK_DENEME = 2
CIZIM_HEDEF_BENZERLIK = 0.55
CIZIM_VARSAYILAN_ADET = 4
CIZIM_DUZENLE = re.compile(r"(?i)^\s*d[uü]zenle\w*\s*[:,]?\s*")

CIZIM_BOS_ISTEK = "yeni bir fotoğraf"
CIZIM_DUZENLEME_ISTEMI = "Edit image 1: {ingilizce}. Keep the same person, the same face, the pose and everything else unchanged."

# ── Hangi model, kaç adım  (kod/uret.py)
URET_KIPLER = {
    "portre": {
        "klasor": "z-image-turbo-q8",
        "model": "mflux-community/z-image-turbo-mflux-q8",
        "temel_model": "z-image-turbo",
        "adim": 8,
    },
    "temel": {
        "klasor": "z-image-base-q8",
        "model": "mflux-community/z-image-base-mflux-q8",
        "temel_model": "z-image",
        "adim": 30,
    },
    "sahne": {
        "klasor": "flux2-klein-4b-q8",
        "model": "mflux-community/flux2-klein-4b-mflux-q8",
        "temel_model": "flux2-klein-4b",
        "adim": 4,
    },
    "yuz": {
        "klasor": "flux2-klein-4b-q8",
        "model": "mflux-community/flux2-klein-4b-mflux-q8",
        "temel_model": "flux2-klein-4b",
        "adim": 4,
    },
}
URET_REFERANSLI = ("sahne", "yuz")
URET_CIZIM_ORANI = 1
URET_TEMEL_KILAVUZ = 4.0
URET_IKINCI_GECIS_GUCU = 0.5

# ── Yüz bulma ve benzerlik eşikleri  (kod/yuz.py)
YUZ_ESIK = 0.363
YUZ_KOPYA_ESIGI = 0.45
# Yerindeki yüz yerine başkasını seçmek için gereken benzerlik farkı.
YUZ_KONUM_FARKI = 0.2
YUZ_BULMA_ESIGI = 0.8
# YuNet büyük yüzleri kaçırır; bulma küçültülmüş görselde yapılır.
YUZ_ARAMA_KENARLARI = (640, 320)

# bu orandan fazla örtüşen iki bulgu aynı yüzdür; en büyüğün yarısından küçük yüz arka plandır
YUZ_AYNI_ORTUSME = 0.3
YUZ_BUYUK_ORANI = 0.5

# ── Yüzün sahneye aktarılması  (kod/yuz_aktar.py)
AKTAR_KENAR = 768
AKTAR_KAT = 2.2
# model bazen sahne yerine portreyi çizer; o zaman başka kırpım ve tohum denenir
# (kırpım katı, sıkı kimlik kırpımı mı, tohum farkı)
AKTAR_DENEMELER = ((AKTAR_KAT, False, 0), (AKTAR_KAT, True, 0), (1.7, True, 1))
AKTAR_ARKA_SINIRI = 20.0
# portrenin arkası görünmeyince model onu sahnenin yerine koyamıyor
AKTAR_DAR_PAY = 0.2
AKTAR_MERCEKTE = re.compile(r"\b(?:on|into|at|to) the (?:camera )?lens\b")
# aktarım yere ya da işe bakan gözü kaldırıyor, sonradan yamamak yüzü bozuyor
AKTAR_GOZ_ASAGIDA = re.compile(r"(?i)\b(?:looking closely|looking down|eyes down|eyelids lowered|head bowed|reading (?:a|the)|eyes on (?:it|the page|the steps))\b")
# burnu göz ortasından bu kadar (göz arasına oranla) kayan baş dönüktür; göz yaması oturmuyor
AKTAR_DONUK_BAS = 0.3
AKTAR_GOZ_KAZANCI = 0.05

AKTAR_ISTEM = (
    "Image 1 is a photo. Give {kim} the facial identity of the person in image 2: the same eye shape and "
    "colour, eyebrows, nose, face shape and jaw as image 2. "
    "The face and expression come from image 1: the eyes {bakis}, the eyelids are open just as far, "
    "and the brows, lips and jaw stay in the same position. Image 2 supplies the shape of the features. "
    "Keep the head angle, hair, "
    "{tutulan}lighting, colours and background of image 1."
)
AKTAR_KISI = "the person in image 1"
AKTAR_ORTADAKI = "the person in the middle of image 1"
AKTAR_MERCEGE_BAKIS = "look straight into the camera lens as in image 1"
AKTAR_AYNI_NOKTAYA = "look at the same spot"
AKTAR_GOZLUK = "glasses, "
# kırpım ve maske geometrisi: yüz kutusuna oranla
AKTAR_KIRPIM_DIKEY = 0.55
AKTAR_DAR_KAYMA = 0.03
AKTAR_MASKE_EKSEN = (0.9, 0.82)
AKTAR_MASKE_KENAR_PAYI = 0.04
AKTAR_MASKE_YUMUSATMA = 0.09
# sahnedeki yüzün rengine ve ışığına en fazla bu kadar çekilir
AKTAR_RENK_SINIRI = (0.8, 1.25)
AKTAR_ISIK_SINIRI = (0.85, 1.2)
AKTAR_ISIK_EKSEN = (0.45, 0.5)
AKTAR_ISIK_YUMUSATMA = 0.08
AKTAR_GOZ_YAMASI = (0.30, 0.17)
AKTAR_GOZ_YUMUSATMA = 0.05
AKTAR_NOKTA_OLCEKLERI = (256, 320, 448, 512, 640)
AKTAR_MASKE_DIKEY = 0.5
AKTAR_ASIL_DIKEY = 0.45
AKTAR_ISIK_DIKEY = 0.54
AKTAR_BAS_DISI = 0.02
AKTAR_FARK_BULANIKLIGI = 6

# ── Kimlik kırpımı  (kod/referans.py)
REFERANS_KENAR = 2.3

REFERANS_DIKEY = 0.75
REFERANS_BOYU = 768


# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 8 · KAMERA VE SON İŞLEM: fotoğrafın telefondan çıkmış görünmesi
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════

# ── Telefon profilleri ve seçilme payları  (kod/kamera.py)
KAMERA_PROFILLER = {
    "yeni_gunduz": dict(lens=(0.0, 0.3), kose=(0.0, 0.4), sis=(0.0, 0.01), ince=(0.0, 0.10), orta=(0.0, 0.08),
                        nr=(0.0, 0.0), renk=(0.6, 1.0), hareket=(0.0, 0.0), ev=(-0.05, 0.12), beyaz=(238, 250),
                        siyah=(0, 2), gama=(0.98, 1.03), doygun=(1.0, 1.07), sicak=(-0.015, 0.02), vinyet=(0.0, 0.08),
                        keskin=(0.0, 0.25), kalite=(86, 93), olcek=(1.0, 1.0)),
    "eski_orta": dict(lens=(0.35, 0.75), kose=(0.45, 0.95), sis=(0.01, 0.03), ince=(0.10, 0.22), orta=(0.05, 0.15),
                      nr=(0.3, 0.55), renk=(1.5, 2.5), hareket=(0.0, 0.8), ev=(0.0, 0.25), beyaz=(230, 242),
                      siyah=(1, 6), gama=(0.95, 1.05), doygun=(0.9, 1.12), sicak=(-0.04, 0.04), vinyet=(0.08, 0.2),
                      keskin=(0.2, 0.45), kalite=(74, 84), olcek=(0.86, 0.94)),
    "on_kamera": dict(lens=(0.3, 0.7), kose=(0.4, 0.85), sis=(0.01, 0.045), ince=(0.10, 0.25), orta=(0.05, 0.14),
                      nr=(0.2, 0.4), renk=(1.0, 2.0), hareket=(0.0, 0.7), ev=(0.0, 0.2), beyaz=(232, 244),
                      siyah=(0, 4), gama=(0.95, 1.0), doygun=(0.92, 1.02), sicak=(-0.02, 0.035), vinyet=(0.05, 0.14),
                      keskin=(0.2, 0.45), kalite=(80, 90), olcek=(1.0, 1.0)),
    "az_isik": dict(lens=(0.3, 0.65), kose=(0.4, 0.8), sis=(0.01, 0.035), ince=(0.20, 0.35), orta=(0.03, 0.10),
                    nr=(0.4, 0.6), renk=(2.0, 3.0), hareket=(0.0, 1.2), ev=(-0.1, 0.1), beyaz=(236, 248),
                    siyah=(0, 4), gama=(0.94, 1.0), doygun=(0.86, 0.98), sicak=(0.02, 0.07), vinyet=(0.06, 0.16),
                    keskin=(0.15, 0.4), kalite=(78, 88), olcek=(1.0, 1.0)),
    "flas": dict(lens=(0.2, 0.45), kose=(0.4, 0.8), sis=(0.01, 0.03), ince=(0.05, 0.15), orta=(0.0, 0.05),
                 nr=(0.15, 0.3), renk=(1.0, 2.0), hareket=(0.0, 0.0), ev=(0.05, 0.2), beyaz=(228, 240),
                 siyah=(0, 2), gama=(1.04, 1.12), doygun=(0.95, 1.05), sicak=(-0.03, 0.01), vinyet=(0.22, 0.38),
                 keskin=(0.2, 0.45), kalite=(80, 88), olcek=(1.0, 1.0)),
    "mesaj": dict(lens=(0.25, 0.6), kose=(0.35, 0.75), sis=(0.0, 0.03), ince=(0.10, 0.20), orta=(0.0, 0.08),
                  nr=(0.15, 0.3), renk=(1.5, 2.5), hareket=(0.0, 0.5), ev=(-0.05, 0.12), beyaz=(236, 248),
                  siyah=(0, 5), gama=(0.97, 1.03), doygun=(0.94, 1.08), sicak=(-0.025, 0.03), vinyet=(0.0, 0.1),
                  keskin=(0.2, 0.45), kalite=(62, 74), olcek=(0.78, 0.9)),
    "kacik": dict(lens=(0.5, 0.85), kose=(0.6, 0.95), sis=(0.0, 0.02), ince=(0.05, 0.15), orta=(0.0, 0.05),
                  nr=(0.1, 0.3), renk=(1.0, 2.0), hareket=(1.6, 3.0), ev=(-0.05, 0.12), beyaz=(236, 248),
                  siyah=(0, 5), gama=(0.97, 1.03), doygun=(0.95, 1.05), sicak=(-0.02, 0.03), vinyet=(0.04, 0.12),
                  keskin=(0.0, 0.2), kalite=(80, 88), olcek=(1.0, 1.0)),
}
KAMERA_AGIRLIK = {
    "dis": {"yeni_gunduz": 50, "eski_orta": 22, "mesaj": 20, "kacik": 8},
    "ic": {"yeni_gunduz": 35, "eski_orta": 25, "az_isik": 15, "mesaj": 18, "kacik": 7},
    "gece": {"az_isik": 55, "eski_orta": 10, "mesaj": 25, "kacik": 10},
    "selfie": {"on_kamera": 75, "mesaj": 17, "kacik": 8},
}

# Bütün telefon profillerine ortak işlem katsayıları
KAMERA_MERKEZ_KAYMASI = 0.2
KAMERA_EN_COK_EGIM = 0.35
KAMERA_HALE_ESIGI = 0.35
KAMERA_HALE_YARICAPLARI = (18, 70)
KAMERA_HALE_PAYLARI = (0.7, 0.3)
# sis: karartma, hale gücü, sütlenme
KAMERA_SIS = (0.25, 2.0, 0.12)
# zaten sıcak karede ısıtma yapılmaz
KAMERA_SICAK_SAHNE_ORANI = 1.3
KAMERA_SICAK_SAHNEDE_SOGUTMA = -0.01
KAMERA_YUZ_KORUMA = 0.55
KAMERA_YUZ_MASKESI = (0.65, 0.7)
KAMERA_GOLGE_GURULTU_GUCU = 0.5
KAMERA_RENK_YAYILMASI = 0.8
KAMERA_KESKIN_YARICAP = 1.3
KAMERA_KESKIN_ESIK = 1.5
KAMERA_KESKIN_SINIR = 14
KAMERA_DIZ = 0.76
KAMERA_YUZ_BEYAZI = 0.3
# gürültü silme eşikleri (genel, gölge) ve ayrıntı yumuşatma yarıçapları (ince, orta)
KAMERA_GURULTU_ESIKLERI = (7, 5)
KAMERA_DETAY_YARICAPLARI = (1.0, 5.0)
# köşe kararması: merkez kayması, yayılma ve tavan
KAMERA_VINYET_KAYMA_BOLENI = 8
KAMERA_VINYET_YAYILMASI = 2
KAMERA_VINYET_TAVANI = 1.2
KAMERA_GURULTU_YARICAPLARI = (3, 6)
KAMERA_GOLGE_SINIRI = 2.2

# ── Karanlık kare açma ve işlem gücü  (kod/dogal.py)
# yalnız yüzün seçilemeyeceği kadar koyu gündüz karesi açılır; akşam akşam kalır
DOGAL_KARANLIK_DIP, DOGAL_KARANLIK_ALT, DOGAL_KARANLIK_HEDEF = 30, 70, 88
DOGAL_GECE_ISIGI = {"gece", "mavi_saat", "ampul", "masa_lambasi", "tavan_gece", "sarkit", "sicak_ampuller", "karisik", "arac_gece", "flas"}
# 1,0 gözle fark etmiyordu, 1,7 bulanık duruyordu
DOGAL_GUC = 1.25

DOGAL_EN_AZ_GAMA = 0.75


# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════
# 9 · VARSAYILAN AYARLAR: ayarlar.json'da yazılı olmayanlar bunlardır (/ayarlar ile değiştirilir)
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════

# kod/sohbet.py
VARSAYILAN_AYARLAR = {
    "dil": "turkce",
    "mekan": "oto",
    "kisi": "oto",
    "mesafe": "oto",
    "adet": 4,
    "oran": "kare",
    "kalite": "normal",
    "stil": "amator",
    "sahne": "yeni",
    "dogal": "acik",
    "yuz": "kapali",
    "soru": "acik",
    "onay": "kapali",
    "ac": "foto",
    "onizleme": "kapali",
    "tablo": "kapali",
    "bilgi": "kapali",
}
