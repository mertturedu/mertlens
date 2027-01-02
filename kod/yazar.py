import contextlib
import json
import os
import random
import re
import subprocess
import time
import urllib.request

import atif
import eslik
from dil import t
import kisi
import platform_
import sartlar
import yonetmen
from kurallar import (
    EN_FAZLA_ADET,
    KURAL_BEYIN,
    KURAL_BEYIN_ADSIZ,
    KURAL_BEYIN_KITLE,
    KURAL_BEYIN_SAHNE,
    RET_NEDENI,
    arka_plan_temizle,
)
from kurallar import (
    YAZAR_VARSAYILAN_MODEL as VARSAYILAN_MODEL,
    YAZAR_YENI_KISI_ADEDI as YENI_KISI_ADEDI,
    YAZAR_FOTO as _FOTO,
    YAZAR_ADET_KALIPLARI as _ADET_KALIPLARI,
    YAZAR_SIRA_SOZLERI as _SIRA_SOZLERI,
    YAZAR_YENILE_IZI as _YENILE_IZI,
    YAZAR_EKLE_IZI as _EKLE_IZI,
    YAZAR_SON_IZI as _SON_IZI,
    YAZAR_NUMARA_KALIPLARI as _NUMARA_KALIPLARI,
    YAZAR_OZELLIK_IZLERI as _OZELLIK_IZLERI,
    YAZAR_KESIN_OZELLIKLER as _KESIN_OZELLIKLER,
    YAZAR_BUYUK_SEHIRLER as _BUYUK_SEHIRLER,
    YAZAR_ADLAR as _ADLAR,
    YAZAR_SOYADLAR as _SOYADLAR,
    YAZAR_SISTEM as _SISTEM,
    YAZAR_ONCEKINE_ATIF as _ONCEKINE_ATIF,
    YAZAR_YEDEK_SAHNE as YEDEK_SAHNE,
    YAZAR_YALIN_SOZ as _YALIN_SOZ,
    YAZAR_MODEL_AYARI,
    YAZAR_GONDERILEN_KISI,
    YAZAR_ISTEK,
    YAZAR_KARE_YERI,
    YAZAR_DUZENLEME_TALIMATI,
    YAZAR_YER_TALIMATI,
    YAZAR_SOZ_TALIMATI,
    YAZAR_VARSAYILAN_YAS,
    YAZAR_AD_SANILAN_YER,
    YAZAR_EKLI_AD,
    YAZAR_YOK_DEGERI,
    YAZAR_SAHNE_KESICI,
    YAZAR_BASTAKI_GIYIYOR,
    YAZAR_INSANSIZ_EKI,
    YAZAR_TEK,
)

ADRES = "http://127.0.0.1:11434"
ACILIS_SURESI = 60
YANIT_SURESI = 600
_ACICI = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class YazarHatasi(Exception):
    pass


def _istek(yol, govde=None, sure=YANIT_SURESI):
    veri = None if govde is None else json.dumps(govde).encode()
    istek = urllib.request.Request(ADRES + yol, data=veri, headers={"Content-Type": "application/json"})
    with _ACICI.open(istek, timeout=sure) as yanit:
        return json.load(yanit)


def _ayakta():
    try:
        _istek("/api/version", sure=2)
    except (OSError, ValueError):
        return False
    return True


@contextlib.contextmanager
def _sunucu():
    if _ayakta():
        yield
        return
    try:
        surec = subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        raise YazarHatasi(t("Ollama bulunamadı. Kurulum: {k}", k=platform_.OLLAMA_KURULUMU)) from None
    try:
        son = time.monotonic() + ACILIS_SURESI
        while not _ayakta():
            if surec.poll() is not None or time.monotonic() >= son:
                raise YazarHatasi("Ollama açılamadı.")
            time.sleep(0.5)
        yield
    finally:
        surec.terminate()
        try:
            surec.wait(10)
        except subprocess.TimeoutExpired:
            surec.kill()


def _sor(mesajlar, sema):
    model = os.environ.get("STUDYO_BEYIN") or VARSAYILAN_MODEL
    govde = {
        "model": model,
        "messages": mesajlar,
        "format": sema,
        "stream": False,
        "keep_alive": 0,
        "options": {**YAZAR_MODEL_AYARI, "seed": random.randrange(2**31)},
    }
    with _sunucu():
        try:
            if "thinking" in _istek("/api/show", {"model": model}).get("capabilities", []):
                govde["think"] = False
            return _istek("/api/chat", govde)["message"]["content"]
        except (OSError, ValueError, KeyError) as hata:
            raise YazarHatasi(t("Yerel model ({model}) yanıt vermedi: {hata}", model=model, hata=hata)) from None


def _sema(kare_sayisi):
    yazi = {"type": "string"}
    sayi = {"type": "integer"}
    kare = {"type": "object", "properties": dict.fromkeys(kisi.KARE_ALANLARI, yazi), "required": list(kisi.KARE_ALANLARI)}
    alanlar = {
        "niyet": {"type": "string", "enum": list(kisi.NIYETLER)},
        "neden": yazi,
        "istenenler": sartlar.SEMA,
        "no": sayi,
        "degisiklik": yazi,
        "degisen_alan": {"type": "string", "enum": ["hareket", "kiyafet", "sahne"]},
        "isim": yazi,
        "yas": sayi,
        "cinsiyet": {"type": "string", "enum": ["kadin", "erkek"]},
        "sehir": yazi,
        "meslek": yazi,
        "gorunum": {"type": "object", "properties": dict.fromkeys(kisi.ALANLAR, yazi)},
        "kareler": {"type": "array", "items": kare, "minItems": kare_sayisi, "maxItems": kare_sayisi},
    }
    return {"type": "object", "properties": alanlar, "required": list(alanlar)}


def _mesajlar(metin, kisiler, son_kod, ilgili_kodlar, kare_sayisi, yerler=()):
    kayitlar = []
    for sira, kayit in enumerate(kisiler):
        ilgili = kayit["kod"] in ilgili_kodlar
        if not ilgili and sira < len(kisiler) - YAZAR_GONDERILEN_KISI:
            continue
        ozet = {alan: kayit.get(alan) for alan in ("kod", "isim", "yas", "cinsiyet", "sehir", "meslek")}
        if ilgili:
            ozet["kareler"] = [
                {alan: kare.get(alan) for alan in ("no", *kisi.KARE_ALANLARI)} for kare in kayit.get("kareler", [])
            ]
        kayitlar.append(ozet)
    icerik = YAZAR_ISTEK.format(kisiler=json.dumps(kayitlar, ensure_ascii=False), son_kod=son_kod or "-", adet=kare_sayisi, istek=metin)
    ilk = 2 if kare_sayisi > len(yerler) else 1
    for no, yer in enumerate(yerler[: kare_sayisi - ilk + 1], ilk):
        icerik += YAZAR_KARE_YERI.format(no=no, yer=yer)
    return [{"role": "system", "content": _SISTEM}, {"role": "user", "content": icerik}]


def _coz(cevap):
    try:
        plan = json.loads(cevap[cevap.find("{") : cevap.rfind("}") + 1])
    except ValueError:
        plan = None
    if not isinstance(plan, dict) or plan.get("niyet") not in kisi.NIYETLER:
        raise YazarHatasi("Yerel modelin yanıtı okunamadı, isteği tekrar yazın.")
    return plan


def _plan_iste(mesajlar, sema):
    try:
        return _coz(_sor(mesajlar, sema))
    except YazarHatasi:
        return _coz(_sor(mesajlar, sema))


def cevir(metin):
    """Düzenleme isteğini görsel modeli için kısa İngilizce talimata çevirir."""
    atif.soyma_denetle(metin)
    sema = {"type": "object", "properties": {"ingilizce": {"type": "string"}}, "required": ["ingilizce"]}
    cevap = _sor([{"role": "system", "content": YAZAR_DUZENLEME_TALIMATI}, {"role": "user", "content": metin}], sema)
    try:
        ingilizce = str(json.loads(cevap)["ingilizce"]).strip().rstrip(".")
    except (ValueError, KeyError, TypeError):
        raise YazarHatasi("Yerel modelin yanıtı okunamadı, isteği tekrar yazın.") from None
    if not ingilizce or not ingilizce.isascii():
        raise YazarHatasi("Düzenleme isteği anlaşılamadı, başka türlü yazın.")
    atif.soyma_denetle(metin, ingilizce)
    return ingilizce


def cevir_yer(metin):
    """Seçilen yeri sahne cümlesine girecek kısa İngilizce söze çevirir."""
    sema = {"type": "object", "properties": {"ingilizce": {"type": "string"}}, "required": ["ingilizce"]}
    cevap = _sor([{"role": "system", "content": YAZAR_YER_TALIMATI}, {"role": "user", "content": metin}], sema)
    try:
        ingilizce = str(json.loads(cevap)["ingilizce"]).strip().rstrip(".")
    except (ValueError, KeyError, TypeError):
        raise YazarHatasi("Yer anlaşılamadı, başka türlü yazın.") from None
    if not ingilizce or not ingilizce.isascii():
        raise YazarHatasi("Yer anlaşılamadı, başka türlü yazın.")
    return arka_plan_temizle(ingilizce)


def cevir_soz(metin):
    """Soruya elle yazılan renk ya da boy sözünü kısa İngilizceye çevirir."""
    sema = {"type": "object", "properties": {"ingilizce": {"type": "string"}}, "required": ["ingilizce"]}
    cevap = _sor([{"role": "system", "content": YAZAR_SOZ_TALIMATI}, {"role": "user", "content": metin}], sema)
    try:
        ingilizce = str(json.loads(cevap)["ingilizce"]).strip().rstrip(".")
    except (ValueError, KeyError, TypeError):
        ingilizce = ""
    return ingilizce if ingilizce.isascii() else ""


def metinden_adet(metin):
    duz = kisi.rakamla(kisi.sade(metin))
    duz = re.sub(rf"{YAZAR_TEK}(?= {_FOTO})", "1", duz)
    for kalip in _ADET_KALIPLARI:
        if bulunan := re.findall(kalip, duz):
            return int(bulunan[-1])
    return None


def metinden_numaralar(metin):
    duz = kisi.rakamla(kisi.sade(metin))
    duz = re.sub(rf"\b(?:{'|'.join(_SIRA_SOZLERI)})\b", lambda m: f"{_SIRA_SOZLERI[m[0]]}.", duz)
    return sorted({int(no) for kalip in _NUMARA_KALIPLARI for no in re.findall(kalip, duz)})


def _adlar(kayit):
    return [parca for parca in (kayit.get("isim") or "").split() if len(parca) > 1]


def _kesin_anilanlar(metin, kisiler):
    duz = kisi.sade(metin)

    def meslege(kayit):
        meslek = kisi.sade(kayit.get("meslek") or "")
        return meslek and re.search(rf"\b{re.escape(meslek)}y?[ea]\b", duz)

    olcutler = (
        lambda k: kisi.sade(k["kod"]) in duz,
        lambda k: len(_adlar(k)) > 1 and kisi.sade(k["isim"]) in duz,
        lambda k: any(re.search(rf"\b{re.escape(kisi.sade(ad))}'", duz) for ad in _adlar(k)),
        meslege,
    )
    for olcut in olcutler:
        if uyanlar := [kayit for kayit in kisiler if olcut(kayit)]:
            return uyanlar
    return []


def _anilanlar(metin, kisiler):
    return _kesin_anilanlar(metin, kisiler) or [
        kayit
        for kayit in kisiler
        if any(re.search(rf"\b{re.escape(ad)}\b{YAZAR_AD_SANILAN_YER}", metin) for ad in _adlar(kayit))
    ]


def _liste(kisiler):
    return ", ".join(f"{k.get('isim')} ({k['kod']})" for k in kisiler)


def _hedef_kisi(metin, kisiler, son_kod):
    if not kisiler:
        raise YazarHatasi("Kayıtlı kişi yok, önce bir kişi oluşturun.")
    if adaylar := _anilanlar(metin, kisiler):
        if len(adaylar) == 1:
            return adaylar[0]
        for kayit in adaylar:
            if kayit["kod"] == son_kod:
                return kayit
        raise YazarHatasi(t("Birden fazla kişi uyuyor: {liste}. Kodunu yazın.", liste=_liste(adaylar)))
    for kayit in kisiler:
        if kayit["kod"] == son_kod:
            return kayit
    if len(kisiler) == 1:
        return kisiler[0]
    raise YazarHatasi(t("Hangi kişi olduğu anlaşılmadı. Adını yazın: {liste}", liste=_liste(kisiler)))


def _yeni_tarif(metin, kisiler):
    """Kayıtlı birine atıf yoksa ve yaş yazılmışsa (ya da hiç kayıt yoksa) istek yeni bir kişidir."""
    if _anilanlar(metin, kisiler) or re.search(_ONCEKINE_ATIF, kisi.sade(metin)):
        return False
    return bool(kisi.yaslar(metin)) or not kisiler


def _bilinmeyen_ad_denetle(metin, kisiler, niyet):
    uyan = re.match(YAZAR_EKLI_AD, metin)
    if not uyan or _kesin_anilanlar(metin, kisiler):
        return
    bilinen = {kisi.sade(ad) for kayit in kisiler for ad in _adlar(kayit)}
    bilinen |= {kisi.sade(kayit.get("sehir") or "") for kayit in kisiler} | _BUYUK_SEHIRLER
    ekleme = uyan[2] in ("a", "e", "ya", "ye") and re.search(_EKLE_IZI, kisi.sade(metin))
    if kisi.sade(uyan[1]) not in bilinen and (niyet in ("foto_ekle", "yenile") or ekleme):
        kayitlilar = t(" Kayıtlılar: {liste}", liste=_liste(kisiler)) if kisiler else ""
        raise YazarHatasi(t("'{ad}' adında kayıtlı kişi yok.", ad=uyan[1]) + kayitlilar)


def _ingilizce(deger):
    return deger.isascii() and not any(re.search(iz, deger.lower()) for iz, *_ in _KESIN_OZELLIKLER)


def istenen_gorunum(metin, gorunum):
    duz = kisi.sade(metin)
    gorunum = gorunum if isinstance(gorunum, dict) else {}
    secili = {}
    for alan, iz in _OZELLIK_IZLERI.items():
        deger = str(gorunum.get(alan) or "").strip()
        if deger and _ingilizce(deger) and re.search(iz, duz) and not re.match(YAZAR_YOK_DEGERI, deger, re.I):
            secili[alan] = deger
    for iz, alan, deger, ezer in _KESIN_OZELLIKLER:
        if re.search(iz, duz) and (ezer or alan not in secili):
            secili[alan] = deger
    return secili


def _ozellikleri_isle(gorunum, istenenler):
    """İstenen beden ve yüz özelliği rastgele seçilenin yerine geçsin."""
    ek = {}
    for oge in istenenler:
        if oge["tur"] != "ozellik":
            continue
        for alan, iz in _OZELLIK_IZLERI.items():
            if alan not in gorunum and re.search(iz, kisi.sade(oge["soz"])):
                ek.setdefault(alan, []).append(oge["ingilizce"])
    return gorunum | {alan: ", ".join(degerler) for alan, degerler in ek.items()}


def _ham_kareler(ham):
    kareler = ham.get("kareler")
    return [kare for kare in kareler if isinstance(kare, dict)] if isinstance(kareler, list) else []


def _kare(yeni, eski):
    return {alan: str(yeni.get(alan) or eski.get(alan) or "").strip() for alan in kisi.KARE_ALANLARI}


def _yalin_yer(sahne):
    """Süzgecin attığı sahneden yalnız yerin adı kalır ("a busy park with ..." -> "a busy park"); o da süzgeçten geçer."""
    bas = re.split(YAZAR_SAHNE_KESICI, str(sahne or ""), maxsplit=1)[0]
    return arka_plan_temizle(bas.strip())


def _kareler(ham, adet):
    kareler = [
        _kare(k | {"sahne": arka_plan_temizle(k.get("sahne")) or _yalin_yer(k.get("sahne")), "hareket": arka_plan_temizle(k.get("hareket"))}, {})
        for k in _ham_kareler(ham)
    ]
    # sahnesi boş kalan kişi karesi düşmez; kullanıcının söylediği yeri sartlar.isle sonradan yazar
    kareler = [kare if kare["sahne"] else kare | {"sahne": YEDEK_SAHNE} for kare in kareler if kare["sahne"] or kare["hareket"] or kare["kiyafet"]]
    if len(kareler) < adet:
        raise YazarHatasi(t("{adet} kare gerekirken yerel model {n} kare yazdı, isteği tekrar yazın.", adet=adet, n=len(kareler)))
    return kareler[:adet]


def _ad_sec(metin, model_adi, cinsiyet, kisiler):
    """Kullanıcının yazdığı ad korunur; yoksa kayıtlılardan farklı rastgele bir ad verilir."""
    duz = kisi.sade(metin)
    parcalar = model_adi.split()
    if parcalar and re.search(rf"\b{re.escape(kisi.sade(parcalar[0]))}\b", duz):
        return model_adi
    dolu = {kisi.sade(ad) for kayit in kisiler for ad in _adlar(kayit)}
    havuz = _ADLAR.get(cinsiyet, _ADLAR["kadin"])
    bos = [ad for ad in havuz if kisi.sade(ad) not in dolu] or havuz
    return f"{random.choice(bos)} {random.choice(_SOYADLAR)}"


def _adsiz_baslik(baslik, model_adi, isim):
    if model_adi and model_adi != isim:
        for parca in model_adi.split():
            baslik = re.sub(rf"\b{re.escape(parca)}\b(?:'\w+)?", "", baslik)
    return " ".join(baslik.split()).removeprefix("ve ").strip() or "foto"


def _yeni_kisi(metin, ham, adet, kisiler):
    model_adi = str(ham.get("isim") or "").strip()
    isim = _ad_sec(metin, model_adi, str(ham.get("cinsiyet") or ""), kisiler)
    yaslar = kisi.yaslar(metin)
    model_yasi = ham.get("yas")
    return {
        "isim": isim,
        "yas": yaslar[0] if yaslar else model_yasi if type(model_yasi) is int and model_yasi > 0 else YAZAR_VARSAYILAN_YAS,
        "cinsiyet": str(ham.get("cinsiyet") or ""),
        "sehir": str(ham.get("sehir") or "").strip(),
        "meslek": str(ham.get("meslek") or "").strip(),
        "gorunum": istenen_gorunum(metin, ham.get("gorunum")),
        "kareler": [k | {"baslik": _adsiz_baslik(k["baslik"], model_adi, isim)} for k in _kareler(ham, adet)],
    }


def _yalniz_yenileme(metin, kayit):
    """'3 numarayı yeniden yap' gibi, değişiklik istemeyen bir istek mi?"""
    adlar = {kisi.sade(ad) for ad in (*_adlar(kayit), kayit["kod"])}
    sozler = re.sub(r"'\w+", "", kisi.sade(metin)).replace(",", " ").split()
    return all(_YALIN_SOZ.fullmatch(soz.strip(".!?")) or soz.strip(".!?") in adlar for soz in sozler)


def _yenilenen_kare(metin, kayit, eski, ham):
    model_karesi = next(iter(_ham_kareler(ham)), {})
    degisiklik = str(ham.get("degisiklik") or "").strip().rstrip(".")
    alan = ham.get("degisen_alan")
    if _yalniz_yenileme(metin, kayit):
        return _kare({}, eski)
    if not degisiklik or alan not in ("hareket", "kiyafet", "sahne"):
        return _kare(model_karesi, eski)
    kare = _kare({}, eski)
    if alan == "kiyafet":
        kare["kiyafet"] = re.sub(YAZAR_BASTAKI_GIYIYOR, "", degisiklik)
    elif alan == "sahne":
        kare["sahne"] = str(model_karesi.get("sahne") or "").strip() or degisiklik
        kare["baslik"] = str(model_karesi.get("baslik") or "").strip() or kare["baslik"]
    elif degisiklik.lower() not in kare["hareket"].lower():
        kare["hareket"] = ", ".join(p for p in (kare["hareket"].rstrip("."), degisiklik) if p)
    return kare


def _eski_kare(kayit, metin, numaralar, model_no):
    mevcut = {kare.get("no"): kare for kare in kayit.get("kareler", [])}
    if re.search(_SON_IZI, kisi.sade(metin)) and mevcut:
        no = max(mevcut)
    else:
        no = numaralar[0] if numaralar else model_no
    if not no:
        raise YazarHatasi("Hangi numarayı yeniden yapayım? Örnek: '3 numarayı yeniden yap'.")
    if no not in mevcut:
        raise YazarHatasi(t("{isim} için {no} numaralı fotoğraf yok.", isim=kayit.get("isim"), no=no))
    return no, mevcut[no]


def _giysiyi_isle(metin, plan, kisiler):
    """Kullanıcının yazdığı giysi modelin yazdığının önüne geçer; kare kare ayrı giysi istendiyse karışılmaz."""
    kareler = [k | {"kiyafet": atif.kiyafet_temizle(k.get("kiyafet"))} for k in plan["kareler"]]
    plan["kareler"] = kareler
    istenenler = plan.get("istenenler") or []
    if eslik.istek(metin) or any(o["tur"] == "kiyafet" and o["kare"] for o in istenenler):
        return
    soz = atif.giysi(metin)
    if atif.ayni_giysi_mi(metin):
        eski = next((k for k in kisiler if k["kod"] == plan["kisi"]), {}).get("kareler", [])
        soz = next((g for k in reversed(eski) if (g := atif.kiyafet_temizle(k.get("kiyafet")))), soz)
    if not soz:
        return
    plan["kareler"] = [k | {"kiyafet": soz} for k in kareler]
    if "istenenler" in plan:
        kalan = [o for o in istenenler if o["tur"] != "kiyafet"]
        plan["istenenler"] = [*kalan, {"soz": "giysi", "ingilizce": soz, "tur": "kiyafet", "kare": 0}]


def planla(metin, kisiler, son_kod, adet, hedef=None, yeni=False, insansiz=False):
    metin = metin.strip()
    if not metin:
        raise YazarHatasi("İstek boş.")
    kisi.istek_denetle(metin)
    atif.soyma_denetle(metin)
    metin = sartlar.son_hali(metin)

    yazili = metinden_adet(metin)
    if any(sayi is not None and not 1 <= sayi <= EN_FAZLA_ADET for sayi in (yazili, adet)):
        raise YazarHatasi(t("Tek seferde 1 ile {en} arasında fotoğraf istenebilir.", en=EN_FAZLA_ADET))
    yeni_kisi_adedi = yazili or adet or YENI_KISI_ADEDI
    duz = kisi.sade(metin)
    numaralar = metinden_numaralar(metin)
    yenileme = bool(re.search(_YENILE_IZI, duz) and (numaralar or re.search(_SON_IZI, duz)))
    if yenileme and len(numaralar) > 1:
        raise YazarHatasi("Tek seferde yalnız bir fotoğraf yeniden yapılabilir.")
    ekleme = bool(re.search(_EKLE_IZI, duz) and _kesin_anilanlar(metin, kisiler))
    karar = "yeni" if yeni and not hedef else None
    if karar:
        ekleme = yenileme = False
    elif not hedef:
        karar, kod = atif.kisi_karari(metin, kisiler, son_kod)
        if karar == "mevcut":
            _bilinmeyen_ad_denetle(metin, kisiler, "foto_ekle")
            son_kod = kod
            hedef = None if yenileme else kod
        elif karar == "yeni":
            ekleme = yenileme = False
    if hedef:
        kisiler = [kayit for kayit in kisiler if kayit["kod"] == hedef]
        son_kod, ekleme, yenileme = hedef, True, False

    mekanlar = [] if yazili else sartlar.mekan_listesi(metin)
    if mekanlar:
        yeni_kisi_adedi = min(EN_FAZLA_ADET, max(yeni_kisi_adedi, len(mekanlar) + 1))
    eklenecek = yazili or min(EN_FAZLA_ADET, max(1, len(mekanlar)))
    kare_sayisi = 1 if yenileme else eklenecek if ekleme else yazili or yeni_kisi_adedi
    ilgili = {kayit["kod"] for kayit in _anilanlar(metin, kisiler)} | {son_kod}
    ham = _plan_iste(_mesajlar(metin, kisiler, son_kod, ilgili, kare_sayisi, sartlar.mekan_listesi(metin)), _sema(kare_sayisi))

    niyet = ham["niyet"]
    if niyet == "reddet":
        return {"niyet": "reddet", "neden": str(ham.get("neden") or RET_NEDENI)}
    if yenileme and kisiler:
        niyet = "yenile"
    elif ekleme:
        niyet = "foto_ekle"
    if niyet in ("foto_ekle", "yenile") and not (yenileme or ekleme) and _yeni_tarif(metin, kisiler):
        niyet = "yeni_kisi"
    if niyet == "tek_gorsel" and (kisi.yaslar(metin) or sartlar.INSAN.search(kisi.sade(metin))):
        niyet = "yeni_kisi"
    if hedef:
        niyet = "foto_ekle"
    elif karar == "yeni":
        niyet = "yeni_kisi"
        ham["cinsiyet"] = atif.cinsiyet(metin) or ham.get("cinsiyet") or "kadin"
    else:
        _bilinmeyen_ad_denetle(metin, kisiler, niyet)

    if insansiz:
        niyet = "tek_gorsel"

    plan = {
        "niyet": niyet, "neden": "", "isim": "", "yas": 0, "cinsiyet": "", "sehir": "", "meslek": "",
        "gorunum": {}, "kareler": [], "kisi": "", "no": 0,
    }  # fmt: skip
    if niyet == "yeni_kisi":
        plan.update(_yeni_kisi(metin, ham, yeni_kisi_adedi, kisiler))
    elif niyet == "tek_gorsel":
        plan["kareler"] = _kareler(ham, yazili or 1)
    else:
        secili = [k for k in kisiler if karar == "mevcut" and k["kod"] == son_kod]
        kayit = secili[0] if secili else _hedef_kisi(metin, kisiler, son_kod)
        plan.update({alan: kayit.get(alan, plan[alan]) for alan in ("isim", "yas", "cinsiyet", "sehir", "meslek")})
        plan["kisi"] = kayit["kod"]
        if niyet == "yenile":
            plan["no"], eski = _eski_kare(kayit, metin, numaralar, ham.get("no"))
            plan["kareler"] = [_yenilenen_kare(metin, kayit, eski, ham) | eslik.yaz(metin)]
        else:
            plan["kareler"] = _kareler(ham, eklenecek if ekleme else yazili or 1)
    if niyet in ("yeni_kisi", "foto_ekle"):
        plan["kareler"] = [k | {"hareket": yonetmen.arindir(metin, k["hareket"])} for k in plan["kareler"]]
    if niyet in ("yeni_kisi", "foto_ekle", "tek_gorsel"):
        plan["istenenler"] = sartlar.ayikla(metin, ham.get("istenenler"), len(plan["kareler"]))
        plan["istenenler"] = sartlar.meslek_disi(plan["istenenler"], plan.get("meslek"))
        uzak = bool(sartlar.UZAK_SOZU.search(kisi.sade(metin)))
        kimlik = niyet == "yeni_kisi" and len(plan["kareler"]) > 1 and not uzak
        plan["kareler"] = sartlar.isle(metin, plan["kareler"], plan["istenenler"], kimlik)
        if kimlik:
            plan["kareler"][0]["hareket"] = plan["kareler"][0]["eylem"]
    if niyet in ("yeni_kisi", "foto_ekle"):
        plan["kareler"] = eslik.dagit(metin, plan["kareler"], niyet)
        if uzak and not eslik.istek(metin):
            # uzaktan istenen karede söylenmeyen arkadaş, kadrajı yeniden yakınlaştırıyor
            plan["kareler"] = [k | {"eslik": ""} for k in plan["kareler"]]
    if niyet == "yeni_kisi":
        plan["gorunum"] = _ozellikleri_isle(plan["gorunum"], plan["istenenler"])
    _giysiyi_isle(metin, plan, kisiler)
    if insansiz:
        plan["kareler"] = [k | {"sahne": k["sahne"] + YAZAR_INSANSIZ_EKI} for k in plan["kareler"]]
    plan["adet"] = len(plan["kareler"])
    return plan
