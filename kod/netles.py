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
from kurallar import (
    ANLA_UZUN_ISTEK as UZUN_ISTEK,
    ANLA_EN_FAZLA_KISI as EN_FAZLA_KISI,
    ANLA_MESLEKLER as _MESLEKLER,
    ANLA_YANINDAKI as _YANINDAKI,
    ANLA_BIRLIKTE as _BIRLIKTE,
    ANLA_KADIN_ADI as _KADIN_ADI,
    ANLA_ERKEK_ADI as _ERKEK_ADI,
    ANLA_SESLI as _SESLI,
    ANLA_SESSIZ as _SESSIZ,
    ANLA_EYLEM as _EYLEM,
    ANLA_YOR as _YOR,
    ANLA_HAYVAN as _HAYVAN,
    ANLA_YERLER as _YERLER,
    ANLA_YER_EKI as _YER_EKI,
    ANLA_BEDEN as _BEDEN,
    ANLA_BELIRSIZ_YER as _BELIRSIZ_YER,
    ANLA_PORTRE as _PORTRE,
    ANLA_ZAMAN as _ZAMAN,
    ANLA_YAS_SOZU as _YAS_SOZU,
    ANLA_SAYILI_KISI as _SAYILI_KISI,
    ANLA_COGUL_ARKADAS as _COGUL_ARKADAS,
    ANLA_INSANSIZ as _INSANSIZ,
    ANLA_GORSEL as _GORSEL,
    ANLA_DUZENLEME as _DUZENLEME,
    ANLA_YENIDEN_NE as _YENIDEN_NE,
    ANLA_YENI_BELLI as _YENI_BELLI,
    ANLA_KIM as _KIM,
    ANLA_YASLAR as _YASLAR,
    ANLA_MESAFE as _MESAFE,
    ANLA_KALABALIK as _KALABALIK,
    ANLA_YER_EYLEME_GORE as _YER_EYLEME_GORE,
    ANLA_YER_GENEL as _YER_GENEL,
    ANLA_EYLEM_YERE_GORE as _EYLEM_YERE_GORE,
    ANLA_EYLEM_GENEL as _EYLEM_GENEL,
    ANLA_NESNEDEN as _NESNEDEN,
    ANLA_SOZ_EKLERI,
    ANLA_KADIN_SOZLERI,
    ANLA_ERKEK_SOZLERI,
    ANLA_KISI_SOZLERI,
    ANLA_CIFT,
    ANLA_IC_SEHIRLER,
    ANLA_KIMSE_YOK,
    ANLA_SEHIR_SECENEKLERI,
    ANLA_MESLEK_SECENEKLERI,
    ANLA_TEMA_SECENEKLERI,
    ANLA_RENK_SECENEKLERI,
    ANLA_BOY_SECENEKLERI,
    ANLA_KAC_ARKADAS,
    ANLA_MESAFE_ADLARI,
    ANLA_SAATLER,
    ANLA_YANINDA,
    ANLA_GIYSI_ADLARI,
    ANLA_EN_COK_EYLEM,
    ANLA_YENI_KADIN,
    ANLA_YENI_ERKEK,
)

KIMSESIZ = "kimsesiz"
KAYITLI = "kayitli:"


def _sozluk(kokler, ekler=ANLA_SOZ_EKLERI):
    return rf"\b(?:{kokler})(?:{ekler})*(?![a-z])"


_KADIN = _sozluk(ANLA_KADIN_SOZLERI)
_ERKEK = _sozluk(ANLA_ERKEK_SOZLERI)
_KISI = _sozluk(f"{ANLA_KISI_SOZLERI}|{_MESLEKLER}")


_SEHIRLER = "|".join(sorted(senaryo._KIYI | set(ANLA_IC_SEHIRLER.split())))
_YER = re.compile(rf"\b(?:{_YERLER}|{_SEHIRLER}){_YER_EKI}")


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
        "cinsiyet": bool(kadin or erkek or adlar or re.search(ANLA_CIFT, duz)),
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


def _secenek(*degerler):
    return tuple((d, ("İ" if d[0] == "i" else d[0].upper()) + d[1:]) for d in degerler)


def _yer_secenekleri(duz):
    return _secenek(*next((yerler for iz, yerler in _YER_EYLEME_GORE if re.search(iz, duz)), _YER_GENEL))


def _eylem_secenekleri(duz):
    nesneden = [eylem for iz, eylem in _NESNEDEN if re.search(iz, duz)]
    yerden = next((eylemler for iz, eylemler in _EYLEM_YERE_GORE if re.search(iz, duz)), _EYLEM_GENEL)
    return _secenek(*list(dict.fromkeys([*nesneden, *yerden]))[:ANLA_EN_COK_EYLEM])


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
            yield "sehir", "Hangi şehirde yaşasın?", _secenek(*ANLA_SEHIR_SECENEKLERI)
        if not a["meslek"]:
            yield "meslek", "Mesleği ne olsun?", _secenek(*ANLA_MESLEK_SECENEKLERI)
        if not a["tema"]:
            yield "tema", "Set hangi günü anlatsın?", _secenek(*ANLA_TEMA_SECENEKLERI)
        return

    eksik = 0
    if a["tur"] != "kisi":
        secenekler = [*_KIM, (KIMSESIZ, ANLA_KIMSE_YOK)]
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
        adi = t(ANLA_GIYSI_ADLARI.get(giysi, giysi.capitalize()))
        if not a["renk"]:
            yield "renk", t("{adi} ne renk olsun?", adi=adi), _secenek(*ANLA_RENK_SECENEKLERI)
        if secim.GIYSILER[giysi] and not a["boy"]:
            yield "boy", t("{adi} boyu nasıl olsun?", adi=adi), _secenek(*ANLA_BOY_SECENEKLERI)
    if a["cogul"]:
        yield "kisi", "Yanında kaç arkadaşı olsun?", ANLA_KAC_ARKADAS

    if serbest and not a["mesafe"] and ayarlar.get("mesafe", "oto") == "oto" and (detayli or (eksik >= 2 and not a["giysi"])):
        yield "mesafe", "Ne kadar yakından çekilsin?", (
            *zip(_MESAFE, ANLA_MESAFE_ADLARI),)  # fmt: skip
    if not detayli:
        return
    if not a["zaman"]:
        yield "zaman", "Günün hangi saati olsun?", ANLA_SAATLER
    if not (a["yas"] or a["referans"] or ayni):
        yield "yas", "Kaç yaşlarında olsun?", _YASLAR
    if not a["kisi_sayisi"] and ayarlar.get("kisi", "oto") == "oto":
        yield "arkadas", "Yanında biri olsun mu?", ANLA_YANINDA


def birlestir(metin, a, cevaplar):
    """Cevaplar isteğe Türkçe söz olarak eklenir; planlayıcı tek bir cümle okur."""
    govde = metin.strip().rstrip(" .,")
    if ekler := [cevaplar[k] for k in ("boy", "renk") if cevaplar.get(k)]:
        sozler = govde.split()
        yer = next((i for i, s in enumerate(sozler) if sade(s).startswith(a["giysi"])), len(sozler))
        govde = " ".join([*sozler[:yer], *ekler, *sozler[yer:]])
    bas = [d for k in ("biri", "kim", "hangisi") if (d := cevaplar.get(k)) not in (None, KIMSESIZ) and not d.startswith(KAYITLI)]
    if bas == ["yeni biri"]:
        bas = [ANLA_YENI_KADIN if re.search(_KADIN, a["duz"]) else ANLA_YENI_ERKEK]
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
