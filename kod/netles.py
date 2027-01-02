"""İstekte eksik olanı, model çalışmadan yazılan Türkçe sözden bulur ve sorar."""

import random
import re

import arayuz
import atif
import dil
import eslik
import sartlar
import secim
import senaryo
import yazar
from dil import t
from kurallar import sade, yaslar

UZUN_ISTEK = 14
KIMSESIZ = "kimsesiz"
KAYITLI = "kayitli:"
EN_FAZLA_KISI = 12


def _sozluk(kokler, ekler="lar|ler|imiz|umuz|miz|muz|sini|sinin|si|nin|nun|in|un|yi|yu|ye|ya|yle|yla|le|la|den|dan|de|da|li|lik|m|i|u|e|a"):
    return rf"\b(?:{kokler})(?:{ekler})*(?![a-z])"


_KADIN = _sozluk("kadin|kiz|abla|hatun|hanimefendi|hanim|teyze|bayan|anne|nine|anneanne|babaanne|yenge|gelin|woman|girl|lady")
_ERKEK = _sozluk("erkek|adam|abi(?!ye)|amca|dayi|herif|beyefendi|bey|delikanli|baba(?!anne)|dede|damat|man|guy")
_MESLEKLER = (
    "doktor|hekim|muhendis|mimar|ogretmen|hemsire|avukat|asci|sef|garson|sofor|ressam|muzisyen|fotografci|ciftci|balikci|kasap|berber|"
    "kuafor|terzi|marangoz|pilot|polis|itfaiyeci|muhasebeci|yazilimci|tasarimci|veteriner|eczaci|disci|akademisyen|memur|esnaf|"
    "firinci|pastaci|barista|gazeteci|yazar|sair|oyuncu|dansci|antrenor|psikolog|diyetisyen|fizyoterapist|manav|bahcivan|comlekci|"
    "demirci|kuyumcu|saatci|sanatci|grafiker|editor|rehber|kaptan|tamirci|boyaci|elektrikci"
)
_KISI = _sozluk(f"kisi|insan|biri|birisi|genc|yasli|model|karakter|turist|cift(?! (?:ayakkabi|corap|eldiven))|ogrenci|emekli|sporcu|usta|person|{_MESLEKLER}")
_YANINDAKI = re.compile(
    r"\b(?:(?:kiz|erkek) )?(?:arkadas\w*|dostu\w*|ablasi\w*|abisi\w*|annesi\w*|babasi\w*|esi(?:yle)?\b|kardesi\w*|sevgilisi\w*|nisanlisi\w*|karisi\w*|kocasi\w*)"
    r"|\byaninda\w*(?: [a-z]+){0,3}"
)
# kimse anılmasa da kişiyi gösteren sözler: "ablasıyla", "köpeğiyle"
_BIRLIKTE = re.compile(
    r"\b(?:arkadas|dost|abla|abi|anne|baba|es|kardes|sevgili|nisanli|kari|koca|aile)\w*(?:iyla|iyle|ile)\b"
    r"|\b(?:kopegiyle|kopegini|kedisiyle|kedisini|bisikletiyle|gitariyla|cantasiyla|bavuluyla|semsiyesiyle|atiyla)\b"
)
_KADIN_ADI = set("ayse fatma zeynep elif selin merve esra ece burcu ipek nazli gizem sevgi emine hatice melek buse irem naz defne ceren pinar sibel yasemin seda".split())
_ERKEK_ADI = set("mehmet mustafa ahmet hasan huseyin mert emre burak kerem arda eren kaan onur serkan murat omer yusuf ibrahim volkan tolga efe berk".split())

_SESLI = r"(?:oku|yuru|uyu|bekle|izle|dinle|sula|topla|salla|tasi|temizle|oyna|gulumse|dinle)(?:yor|yan\b|yen\b|rken|sun\b|sin\b|yarak|yerek|yup\b|yip\b|mak\b|mek\b|ma\b|me\b|mis\b)"
_SESSIZ = (
    r"(?:otur|dur|kos|konus|calis|yaz|pisir|dinlen|uzan|yaslan|egil|tirman|gez|dolas|saril|yap|bak|gul|cek|cal|tut|ver|sur|bin|yuz)"
    r"(?:[iu]?yor|[ae]n\b|[iuae]?rken|sun\b|sin\b|[ae]rek|arak\b|[iu]p\b|mak\b|mek\b|ma\b|me\b|mis\b)"
)
_EYLEM = re.compile(
    rf"\b(?:{_SESLI}|{_SESSIZ}|ic(?:iyor|en\b|erken|sin\b|erek|mek\b)|yiyor|yiyen|yesin\b|yerken|yemek\b|ciz(?:iyor|en\b|erken)|al(?:iyor|irken))"
    r"|\b(?:selfie|ozcekim|piknik|kahvalti|alisveris|yoga|meditasyon|antrenman|mola|sohbet|dans|yuruyus|gezinti|poz(?!itif))\w*|\bkosu\b"
    r"|\b\w{3,}(?:arken|erken)\b|\b[a-z]{3,}ing\b"
)
_YOR = re.compile(r"\b(?!isti|diy|olu|gorun|benzi|yasi|anli|bili|soylu|dusun|sevi|yagi|bati|dogu|esi|aki)[a-z]{2,}(?:yor(?:ken|lar|du|sun)?|[iu]yo)\b")
# öznesi hayvan olan cümle: "koşan köpek"; "köpek gezdiriyor" ve "kedisiyle" insanlıdır
_HAYVAN = re.compile(r"\b(?:kedi|kopek|kus|at|inek|koyun|keci|tavsan|balik|ayi|tilki|kurt|aslan|sincap|marti|guvercin|kelebek)(?:ler|lar)?\b(?! (?:gezdir|sev|besl|oksa|ile\b|bin))")

_YERLER = (
    "park(?!a (?:giy|ile)|ayla|ali|a$)|kafe|cafe|kahveci|kahvehane|cay bahces|cay ocag|ev|salon|mutfa[kg]|oda|balkon|teras|bahce|sahil|deniz|plaj|kumsal|iskele|liman|"
    "vapur|feribot|tekne|gemi|soka[kg]|cadde|meydan|carsi|pazar(?! (?:gun|sabah|aksam|tesi))|market|magaza|dukkan|avm|ofis|is yeri|buro|sirket|"
    "kampus|universite|okul|sinif|kutuphane|kitapci|muze|galeri|sergi|sinema|tiyatro|restoran|restaurant|lokanta|meyhane|bar|pub|firin|"
    "pastane|atolye|studyo|spor salon|havuz|stadyum|saha|hastane|klinik|eczane|kuafor|berber|tren|istasyon|gar|otogar|otobus|metro|tramvay|"
    "araba|arac|taksi|havaalani|havaliman|ucak|otel|orman|dag|gol|nehir|dere|irmak|kopru|kale|saray|tarla|bag|koy(?=de|e\\b|unde|deki)|yayla|kir|bank|koltu[kg]|"
    "masa|yata[kg]|kanepe|dura[kg]|merdiven|pencere|kapi|avlu|cati|sahne|festival|dugun|konser|fuar|kapadokya|bogaz|galata|taksim"
)
_SEHIRLER = "|".join(sorted(senaryo._KIYI | set("ankara bursa eskisehir konya adana gaziantep kayseri mardin diyarbakir edirne sivas erzurum".split())))
_YER_EKI = r"(?:s[iu])?(?:'?n?[dt][ae]n|'?n?[dt][ae](?:ki)?|'?y?[ae]|[iu]n[dt]?[ae]?n?(?:ki)?|l[ae]r(?:[iu]n?)?(?:[dt][ae])?|[iu])?(?![a-z])"
_YER = re.compile(rf"\b(?:{_YERLER}|{_SEHIRLER}){_YER_EKI}")
_BEDEN = r"(?:el|ust|uzer|yan|bas|boyn|sirt|kucag|yuz|goz|sac|ayag|icer|ic|hal|sira|zaman|dis|ara|son|yas|civar|hakk|tarz|sekl|bicim|tad)"
_BELIRSIZ_YER = re.compile(rf"\b[a-z]+'(?:[dt][ae])(?:ki)?\b|\b(?!{_BEDEN}(?:[iu]|s[iu]|l)?n?d[ae]\b)[a-z]{{2,}}[iu]nd[ae]\b")

_PORTRE = re.compile(r"\b(?:portre\w*|vesikalik|yuz (?:yakin\w*|cekim\w*))\b")
_ZAMAN = re.compile(r"\b(?:sabah\w*|ogle\w*|ikindi\w*|aksam\w*|gece\w*|gun ?batim\w*|gun ?dogum\w*|safak|gunesli|yagmur\w*|karli|kar yag\w*|bulutlu|sisli|gunduz)\b")
_YAS_SOZU = re.compile(r"\b(?:genc\w*|yasli\w*|orta yas\w*|[a-z]+l[iu] yas\w*)\b")
_SAYILI_KISI = re.compile(r"\btek (?:basina|kisi)|\byalniz basina|\b[1-9] (?:[a-z]+ )?(?:kisi|arkadas|dost)|\bcift\b")
_COGUL_ARKADAS = re.compile(r"\b(?:arkadas|dost)\w*(?:lar|ler)")
_INSANSIZ = re.compile(r"\b(?:manzara\w*|insansiz|kimse (?:olmasin|yok)|insan (?:olmasin|yok)|naturmort|sadece (?:manzara|nesne|yemek|mekan)|bos (?:bir )?(?:sokak|oda|park|masa|sahil|bank|yol|kafe))")
_GORSEL = re.compile(r"\b(?:fotografi|resmi|gorseli|cizimi)\b")
_DUZENLEME = re.compile(r"^\s*duzenle|\b(?:sil|kaldir)\b")
_YENIDEN_NE = re.compile(r"\d|\b(?:numara|kare|foto|resm|bunu|onu)\w*")
_YENI_BELLI = re.compile(r"\b(?:bir|yeni|baska|farkli)\b")


def _yer_var(duz):
    return bool(_YER.search(duz) or _BELIRSIZ_YER.search(duz))


def _adlar(metin):
    return [sade(a) for a in re.findall(r"\b[A-ZÇĞİÖŞÜ][a-zçğıöşü]+", metin) if sade(a) in _KADIN_ADI | _ERKEK_ADI]


def _kisi_secenekleri(kisiler, son_kod):
    """Daha önce çizilenler, yeniden eskiye; son çizilen en üstte."""
    sirali = sorted(reversed(kisiler), key=lambda k: k["kod"] != son_kod)[:EN_FAZLA_KISI]
    sonuc = []
    for k in sirali:
        bilgi = ", ".join(str(k[a]) for a in ("yas", "meslek", "sehir") if k.get(a))
        son = f" · {t('son çizilen')}" if k["kod"] == son_kod else ""
        etiket = f"{k.get('isim') or k['kod']}" + (f" ({bilgi})" if bilgi else "") + son
        sonuc.append((KAYITLI + k["kod"], etiket, k.get("cinsiyet")))
    return sonuc


def secilen_kod(cevaplar):
    return next((d.removeprefix(KAYITLI) for d in cevaplar.values() if d.startswith(KAYITLI)), None)


def coz(metin, kisiler=(), son_kod=None, hedef=None):
    """Cümlede neyin yazılı olduğu."""
    duz = sade(metin)
    kisiler = list(kisiler)
    son = next((k for k in kisiler if k["kod"] == son_kod), None)
    karar = "mevcut" if hedef else atif.kisi_karari(metin, kisiler, son_kod)[0]
    yalin = _YANINDAKI.sub(" ", duz)
    kadin, erkek = bool(re.search(_KADIN, yalin)), bool(re.search(_ERKEK, yalin))
    adlar = _adlar(metin)
    giysi = secim.giysi(metin) if atif.giysi(metin) else None
    portre = bool(_PORTRE.search(duz))
    eylem = bool(_EYLEM.search(duz) or _YOR.search(duz))
    kimlik = bool(kadin or erkek or adlar or karar == "mevcut" or re.search(_KISI, duz) or yaslar(metin) or giysi or _BIRLIKTE.search(duz))
    hayvan = not kimlik and bool(_HAYVAN.search(duz))
    yer = _yer_var(duz)
    referans = karar == "mevcut"
    insan = kimlik or eylem or portre
    arkadas = eslik.istek(metin)
    return {
        "duz": duz,
        "atla": hayvan or bool(_DUZENLEME.search(duz) or (secim._YENILE.search(duz) and _YENIDEN_NE.search(duz)))
        or (not insan and bool(_INSANSIZ.search(duz) or _GORSEL.search(duz))),
        "set": senaryo.set_istegi(metin),
        "tur": "kisi" if insan else "mekan" if yer else "nesne",
        "cinsiyet": bool(kadin or erkek or adlar or re.search(r"\bcift\b(?! (?:ayakkabi|corap|eldiven))", duz)),
        "referans": referans,
        "son_ad": (son or {}).get("isim", "").split(" ")[0] if son else "",
        "kayitli": _kisi_secenekleri(kisiler, son_kod),
        "yeni_belirsiz": bool(
            son and not referans and (kadin ^ erkek) and son.get("cinsiyet") == ("kadin" if kadin else "erkek")
            and not _YENI_BELLI.search(duz) and not yaslar(metin) and not adlar
        ),
        "yer": yer,
        "eylem": eylem or portre,
        "portre": portre,
        "bos": referans and not (yer or eylem or giysi or _ZAMAN.search(duz) or re.search(atif._ZAYIF, duz)),
        "devam": bool(re.search(atif._ZAYIF, duz)),
        "uzun": len(metin.split()) >= UZUN_ISTEK,
        "coklu": (yazar.metinden_adet(metin) or 1) > 1 or len(sartlar.mekan_listesi(metin)) > 1,
        "giysi": giysi,
        "renk": bool(secim._RENK_SOZU.search(duz) or any(re.search(rf"\b{r}\b", duz) for r in atif._RENKLER)),
        "boy": bool(secim._BOY_SOZU.search(duz)),
        "mesafe": bool(portre or sartlar.UZAK_SOZU.search(duz) or secim._MESAFE_SOZU.search(duz)),
        "zaman": bool(_ZAMAN.search(duz)),
        "yas": bool(yaslar(metin) or _YAS_SOZU.search(duz)),
        "kisi_sayisi": arkadas is not None or bool(_SAYILI_KISI.search(duz)),
        "cogul": bool(_COGUL_ARKADAS.search(duz)) and not _SAYILI_KISI.search(eslik.rakamla(duz)),
        "sehir": bool(re.search(rf"\b(?:{_SEHIRLER})\w*", duz)),
        "meslek": bool(re.search(_sozluk(_MESLEKLER), duz)),
        "tema": any(re.search(iz, duz) for _, iz in senaryo._TEMA_IZLERI),
    }


_KIM = (("bir kadın", "Kadın"), ("bir erkek", "Erkek"))
_YASLAR = (("26 yaşında", "23-30"), ("36 yaşında", "30-45"), ("52 yaşında", "45 üstü"))
_MESAFE = {"yakın çekim": "yakin", "belden yukarı": "bel", "boydan": "boydan", "uzaktan geniş açı": "uzak"}
_KALABALIK = {"tek başına": "1", "yanında bir arkadaşı": "2", "yanında iki arkadaşı": "3", "yanında üç arkadaşı": "4"}


def _secenek(*degerler):
    return tuple((d, ("İ" if d[0] == "i" else d[0].upper()) + d[1:]) for d in degerler)


_YER_EYLEME_GORE = (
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
_YER_GENEL = ("parkta", "kafede", "evde", "sahilde", "sokakta")
_EYLEM_YERE_GORE = (
    (r"\bpark|bahce|orman", ("bankta kitap okuyor", "yürüyüş yapıyor", "bankta oturuyor", "köpeğini gezdiriyor")),
    (r"kafe|cafe|cay bahces|kahve(?:ci|hane)|restoran|lokanta", ("kahve içiyor", "kitap okuyor", "bilgisayarda çalışıyor", "arkadaşıyla sohbet ediyor")),
    (r"\bev(?:de|i)\b|salon|mutfak|\boda|balkon|koltuk", ("kahve içiyor", "kitap okuyor", "yemek yapıyor", "koltukta oturuyor")),
    (r"sahil|deniz|plaj|iskele|vapur", ("yürüyor", "çay içiyor", "bankta oturuyor", "selfie çekiyor")),
    (r"ofis|is yeri|buro", ("bilgisayarda çalışıyor", "kahve molası veriyor", "not alıyor", "arkadaşıyla sohbet ediyor")),
)
_EYLEM_GENEL = ("ayakta kameraya bakıyor", "oturuyor", "yürüyor", "selfie çekiyor")
_NESNEDEN = (
    (r"kitap", "kitap okuyor"), (r"\bkahve\b", "kahve içiyor"), (r"\bcay\b", "çay içiyor"), (r"gitar", "gitar çalıyor"),
    (r"bisiklet", "bisiklete biniyor"), (r"kopek", "köpeğini gezdiriyor"), (r"laptop|bilgisayar", "bilgisayarda çalışıyor"),
    (r"telefon", "telefonuna bakıyor"),
)


def _yer_secenekleri(duz):
    return _secenek(*next((yerler for iz, yerler in _YER_EYLEME_GORE if re.search(iz, duz)), _YER_GENEL))


def _eylem_secenekleri(duz):
    nesneden = [eylem for iz, eylem in _NESNEDEN if re.search(iz, duz)]
    yerden = next((eylemler for iz, eylemler in _EYLEM_YERE_GORE if re.search(iz, duz)), _EYLEM_GENEL)
    return _secenek(*list(dict.fromkeys([*nesneden, *yerden]))[:5])


def _mi(ad):
    sesli = next((h for h in reversed(ad.lower()) if h in "aıoueiöüâ"), "i")
    return {"a": "mı", "ı": "mı", "â": "mı", "o": "mu", "u": "mu", "ö": "mü", "ü": "mü"}.get(sesli, "mi")


def sirayla(a, cevaplar, ayarlar=None, detayli=False):
    """(alan, soru, seçenekler); sıradaki soru o ana kadarki cevaplara göre seçilir."""
    ayarlar = ayarlar or {}
    if a["atla"]:
        return
    if a["set"]:
        if not a["cinsiyet"]:
            yield "kim", "Kadın mı, erkek mi olsun?", _KIM
        if not a["yas"]:
            yield "yas", "Kaç yaşlarında olsun?", _YASLAR
        if not a["sehir"]:
            yield "sehir", "Hangi şehirde yaşasın?", _secenek("İstanbul", "İzmir", "Ankara", "Antalya")
        if not a["meslek"]:
            yield "meslek", "Mesleği ne olsun?", _secenek("mimar", "öğretmen", "doktor", "mühendis")
        if not a["tema"]:
            yield "tema", "Set hangi günü anlatsın?", _secenek("hafta sonu", "iş günü", "tatil günü", "akşam")
        return

    eksik = 0
    if a["tur"] != "kisi":
        secenekler = [*_KIM, (KIMSESIZ, "Hayır, kimse olmasın")]
        secenekler[2:2] = [(d, e) for d, e, _ in a["kayitli"]]
        yield "biri", "Karede biri olsun mu?", tuple(secenekler)
        if cevaplar.get("biri") in (None, KIMSESIZ):
            return
        eksik += 1
    elif not (a["cinsiyet"] or a["referans"]):
        secenekler = list(_KIM)
        secenekler += [(d, e) for d, e, _ in a["kayitli"]]
        yield "kim", "Kadın mı, erkek mi olsun?", tuple(secenekler)
        eksik += 1
    elif a["yeni_belirsiz"]:
        ad = a["son_ad"]
        cins = "kadin" if re.search(_KADIN, a["duz"]) else "erkek"
        yield "hangisi", t("Yeni biri mi, yoksa {ad} {ek} olsun?", ad=ad, ek=_mi(ad)), (
            ("yeni biri", "Yeni biri"), *[(d, e) for d, e, c in a["kayitli"] if c == cins])  # fmt: skip

    ayni = bool(secilen_kod(cevaplar))
    serbest = not (a["portre"] or a["uzun"] or a["coklu"] or a["devam"]) and (a["bos"] or not a["referans"])
    if serbest and not a["yer"] and ayarlar.get("mekan", "oto") == "oto":
        eksik += 1
        yield "yer", "Nerede olsun?", _yer_secenekleri(a["duz"])
    if serbest and not a["eylem"]:
        eksik += 1
        yield "eylem", "Ne yapıyor olsun?", _eylem_secenekleri(f"{a['duz']} {sade(cevaplar.get('yer', ''))}")

    if giysi := a["giysi"]:
        adi = t({"tisort": "Tişört", "gomlek": "Gömlek", "hirka": "Hırka"}.get(giysi, giysi.capitalize()))
        if not a["renk"]:
            yield "renk", t("{adi} ne renk olsun?", adi=adi), _secenek("siyah", "beyaz", "kırmızı", "mavi", "yeşil")
        if secim.GIYSILER[giysi] and not a["boy"]:
            yield "boy", t("{adi} boyu nasıl olsun?", adi=adi), _secenek("diz üstü", "diz boyu", "diz altı", "uzun")
    if a["cogul"]:
        yield "kisi", "Yanında kaç arkadaşı olsun?", (("yanında bir arkadaşı", "1"), ("yanında iki arkadaşı", "2"), ("yanında üç arkadaşı", "3"))

    if serbest and not a["mesafe"] and ayarlar.get("mesafe", "oto") == "oto" and (detayli or (eksik >= 2 and not a["giysi"])):
        yield "mesafe", "Ne kadar yakından çekilsin?", (
            *zip(_MESAFE, ("Yakından", "Belden", "Boydan", "Uzaktan")),)  # fmt: skip
    if not detayli:
        return
    if not a["zaman"]:
        yield "zaman", "Günün hangi saati olsun?", (("sabah", "Sabah"), ("öğle güneşinde", "Öğle"), ("akşamüstü", "Akşamüstü"), ("gece", "Gece"))
    if not (a["yas"] or a["referans"] or ayni):
        yield "yas", "Kaç yaşlarında olsun?", _YASLAR
    if not a["kisi_sayisi"] and ayarlar.get("kisi", "oto") == "oto":
        yield "arkadas", "Yanında biri olsun mu?", (("tek başına", "Tek başına"), ("yanında bir arkadaşı", "Bir arkadaşı"), ("yanında iki arkadaşı", "İki arkadaşı"))


def birlestir(metin, a, cevaplar):
    """Cevaplar isteğe Türkçe söz olarak eklenir; planlayıcı tek bir cümle okur."""
    govde = metin.strip().rstrip(" .,")
    if ekler := [cevaplar[k] for k in ("boy", "renk") if cevaplar.get(k)]:
        sozler = govde.split()
        yer = next((i for i, s in enumerate(sozler) if sade(s).startswith(a["giysi"])), len(sozler))
        govde = " ".join([*sozler[:yer], *ekler, *sozler[yer:]])
    bas = [d for k in ("biri", "kim", "hangisi") if (d := cevaplar.get(k)) not in (None, KIMSESIZ) and not d.startswith(KAYITLI)]
    if bas == ["yeni biri"]:
        bas = ["yeni bir " + ("kadın" if re.search(_KADIN, a["duz"]) else "erkek")]
    son = [cevaplar[k] for k in ("sehir", "meslek", "tema", "yas", "yer", "eylem", "kisi", "arkadas", "mesafe", "zaman") if cevaplar.get(k)]
    if (yer := cevaplar.get("yer")) and not _yer_var(sade(yer)):
        son[son.index(yer)] = f"yer: {yer}"
    # set sözü başta kalmalı
    if a["set"]:
        bas, son = [], bas + son
    return ", ".join(p for p in (*bas, govde, *son) if p)


def sor(metin, a, ayarlar, soran, detayli=False):
    """(tamamlanmış istek, cevaplar). soran: '' oto, None kalan hepsi oto."""
    cevaplar = {}
    for alan, soru, secenekler in sirayla(a, cevaplar, ayarlar, detayli):
        cevap = soran(soru, secenekler)
        if cevap is None:
            break
        # çıplak sayı yaş denetiminden kaçmasın
        if alan == "yas" and cevap.isdigit():
            cevap = f"{cevap} yaşında"
        if cevap:
            cevaplar[alan] = cevap
    # boş "/set" oto bırakılınca da kişi tarifi olsun
    if a["set"] and not a["cinsiyet"] and "kim" not in cevaplar:
        cevaplar["kim"] = random.choice(_KIM)[0]
    return (birlestir(metin, a, cevaplar) if cevaplar else metin), cevaplar


def yeni_kisi_mi(a, cevaplar):
    """Anılmayan kişi geçmişten alınmaz, yeni kişidir."""
    if a["atla"] or a["referans"] or a["devam"] or secilen_kod(cevaplar):
        return False
    return a["tur"] == "kisi" or any(cevaplar.get(k) in dict(_KIM) for k in ("kim", "biri"))


def secimler(cevaplar):
    """Plan kurulduktan sonra kesin uygulanacak yakınlık ve kişi sayısı."""
    kalabalik = cevaplar.get("kisi") or cevaplar.get("arkadas")
    sonuc = {"mesafe": _MESAFE.get(cevaplar.get("mesafe")), "kisi": _KALABALIK.get(kalabalik)}
    return {a: d for a, d in sonuc.items() if d}


def duz_soran(oku=input, yaz=print):
    """Menüsüz uçbirim: numara ya da yazı; Enter oto, o kalan hepsi oto."""
    ilk = [True]

    def soran(soru, secenekler):
        if ilk and ilk.pop():
            yaz(t("  Eksikleri sorayım. Enter = oto, o = kalanların hepsi oto, ya da kendin yaz."))
        etiketler = [t(e) for _, e in secenekler]
        satirlar = [f"{no}) {e}" for no, e in enumerate(etiketler, 1)]
        yaz(f"  {t(soru)}  " + ("\n    " + "\n    ".join(satirlar) if len(satirlar) > 5 else "  ".join(satirlar)))
        try:
            cevap = " ".join(oku("  › ").split())[:60]
        except EOFError:
            return None
        if sade(cevap) == "o":
            return None
        if not cevap or sade(cevap) == "oto":
            return ""
        if cevap.isdigit() and 1 <= int(cevap) <= len(secenekler):
            return secenekler[int(cevap) - 1][0]
        return next((d for (d, _), e in zip(secenekler, etiketler) if sade(cevap) in (sade(d), sade(e))), cevap)

    return soran


def menu_soran():
    ilk = [True]

    def soran(soru, secenekler):
        if ilk and ilk.pop():
            print(arayuz.boya("\n  " + t("Birkaç ayrıntı eksik. İlk seçenek oto; Esc kalan hepsini oto yapar."), "soluk"))
        satirlar = [(d, t(e)) for d, e in [("", arayuz.ETIKET["oto"]), *secenekler, (arayuz.YAZ, arayuz.YAZ)]]
        cevap = arayuz.menu(t(soru), satirlar)
        return arayuz.yazi_iste(t(soru)) if cevap == arayuz.YAZ else cevap

    return soran
