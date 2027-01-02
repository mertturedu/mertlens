import argparse
import json
import os
import random
import re
import secrets
import shlex
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import dogal
import cekim
import dil
from dil import t
import eslik
import isik
import fotograf
from PIL import Image
import goster
import ilerleme
import kisi
import netles
import sartlar
import senaryo
import arayuz
import secim
import kurallar
import ortak
import platform_
import poz
import sohbet
import tablo
import tarif
import yazar
import yonetmen
import referans
import yuz
import yuz_aktar
from kurallar import (
    CIZIM_BOYUT as BOYUT,
    CIZIM_HIZLI_BOYUT as HIZLI_BOYUT,
    CIZIM_TAM_BOYUT as TAM_BOYUT,
    CIZIM_ORANLAR as ORANLAR,
    CIZIM_ADIM as ADIM,
    CIZIM_EK_DENEME as EK_DENEME,
    CIZIM_HEDEF_BENZERLIK as HEDEF_BENZERLIK,
    CIZIM_VARSAYILAN_ADET as VARSAYILAN_ADET,
    CIZIM_DUZENLE as _DUZENLE,
    CIZIM_BOS_ISTEK,
    CIZIM_DUZENLEME_ISTEMI,
    KISI_AYNA_IZI,
    KISI_SELFIE_IZI,
)

KISILER = ortak.CIKTI / "kisiler"
TEK = ortak.CIKTI / "tek"
ISTEKLER = ortak.KOK / "istekler" / "son"
URET = Path(__file__).with_name("uret.py")
KARE_ALANLARI = ("baslik", "sahne", "kiyafet", "hareket")
TURKCE = str.maketrans("çğıöşüÇĞİÖŞÜâîû", "cgiosuCGIOSUaiu")
YARDIM = """Örnekler:
  30 yaşında gözlüklü bir mimar, İzmir, 4 fotoğraf
  Bursa'da yaşayan kıvırcık saçlı bir veteriner: kafede, parkta, evde
  Deniz'e sahilde bir fotoğraf daha ekle
  3 numarayı yeniden yap, bu sefer gülsün
  (stüdyo karesini terminale sürükle) bu kişinin parkta bir karesi
  (stüdyo karesini sürükle) düzenle: tişörtü kırmızı olsun
  kahve ve simit fotoğrafı, 2 tane
  /set 34 yaşında bir mimar, İzmir, hafta sonu (12 fotoğraflık set)
Komutlar: liste · aç <kod> · yardım · çık"""


class Hata(Exception):
    pass


def slug(metin):
    sade = metin.translate(TURKCE).lower()
    return "-".join("".join(c if c.isascii() and c.isalnum() else " " for c in sade).split()) or "gorsel"


def boyutlar():
    oran = ORANLAR.get(os.environ.get("STUDYO_ORAN"), (1, 1))
    return tuple(round(BOYUT * k / 16) * 16 for k in oran)


def yeni_tohum():
    return secrets.randbelow(1_000_000)


def klasoru(kayit):
    return KISILER / kayit["kod"]


def kisileri_oku():
    kayitlar = []
    for yol in sorted(KISILER.glob("*/kisi.json"), key=lambda y: y.stat().st_mtime):
        kayitlar.append(json.loads(yol.read_text(encoding="utf-8")))
    return kayitlar


def kaydet(kayit):
    klasoru(kayit).mkdir(parents=True, exist_ok=True)
    gecici = klasoru(kayit) / "kisi.json.gecici"
    gecici.write_text(json.dumps(kayit, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(gecici, klasoru(kayit) / "kisi.json")


def kisi_bul(anahtar, son_kod):
    kayitlar = kisileri_oku()
    aranan = slug(anahtar or son_kod or "")
    for kayit in reversed(kayitlar):
        if aranan in (slug(kayit["kod"]), slug(kayit["isim"]), slug(kayit["isim"].split()[0])):
            return kayit
    raise Hata(t("Kişi bulunamadı: {ad}. 'liste' yazıp kodu görebilirsin.", ad=anahtar or "?"))


def eskiye_tasi(yol):
    eski = yol.parent / "eski"
    eski.mkdir(exist_ok=True)
    for dosya in (yol, yol.with_suffix(".json")):
        if dosya.exists():
            dosya.replace(eski / dosya.name)


def kaliteli():
    return os.environ.get("STUDYO_KALITE") == "yuksek"


def isik_ekle(istem, kayit, kare):
    istek = "" if kare.get("isik") == "-" else kare.get("isik") or ""
    anahtar = f"{kayit['kod']}|{kare.get('no') or 0}"
    return isik.ekle(istem, kare.get("sahne") or "", f"{istek} {kare.get('sart') or ''}", anahtar)


def motoru_calistir(ad, klasor, model, yas, isler, referanslar=(), boyut=None):
    if model == "portre":
        model = "temel" if kaliteli() else model
    istek = {
        "ad": ad,
        "klasor": klasor,
        "model": model,
        "genislik": (boyut or boyutlar())[0],
        "yukseklik": (boyut or boyutlar())[1],
        "adim": ADIM[model],
        "kisiler": [{"yas": yas} | i for i in isler],
    }
    if referanslar:
        istek["referanslar"] = [r.relative_to(ortak.KOK).as_posix() for r in referanslar]
    ISTEKLER.mkdir(parents=True, exist_ok=True)
    yol = ISTEKLER / f"{datetime.now():%Y%m%d-%H%M%S}-{ad}-{model}-{secrets.token_hex(2)}.json"
    yol.write_text(json.dumps(istek, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        if subprocess.run([sys.executable, str(URET), str(yol)], env=os.environ | {"SIRA": "gpu", "TQDM_DISABLE": "1"}).returncode:
            raise Hata(t("Üretim başarısız oldu."))
    finally:
        yol.unlink(missing_ok=True)
    return [ortak.CIKTI / klasor / f"{i['id']}-t{i['tohum']}.png" for i in isler]


def ilk_portre(kare, anahtar=""):
    """Kimlik portresi: ifade istenmediyse baş ve ağız kişiden kişiye değişir."""
    if kare.get("ifade") or yonetmen.ifade_var(kare.get("hareket")):
        return kare
    return kare | {"ifade": cekim.kimlik_ifadesi(anahtar)}


def portre_uret(kayit, kare):
    for deneme in range(EK_DENEME + 1):
        tohum = yeni_tohum()
        isler = [{"id": f"{kare['no']:02d}", "tohum": tohum, "prompt": isik_ekle(kisi.portre_prompt(kayit, ilk_portre(kare, kayit["kod"])), kayit, kare)}]
        yol = motoru_calistir(kayit["kod"], f"kisiler/{kayit['kod']}", "portre", kayit["yas"], isler)[0]
        if yuz.yuz_bul(yol) or deneme == EK_DENEME:
            break
        print(t("  Portrede yüz net seçilemedi, yeniden deniyorum."))
        eskiye_tasi(yol)
    if not yuz.yuz_bul(yol):
        raise Hata(t("Portrede yüz bulunamadı; isteği biraz değiştirip yeniden dene."))
    kare.update(dosya=yol.name, tohum=tohum, benzerlik=None)


def tek_cekim(kayit, kare):
    """Yalnız istenen fotoğraf tek çizimle yapılır; yüzü seçiliyorsa kişinin kimliği de odur."""
    tohum = yeni_tohum()
    prompt = isik_ekle(kisi.zemin_prompt(kayit, ilk_portre(kare, kayit["kod"])), kayit, kare)
    yol = motoru_calistir(kayit["kod"], f"kisiler/{kayit['kod']}", "portre", kayit["yas"], [{"id": f"{kare['no']:02d}", "tohum": tohum, "prompt": prompt}])[0]
    kare.update(dosya=yol.name, tohum=tohum, benzerlik=None)
    return yuz.yuz_bul(yol) is not None


def yeni_yontem():
    return os.environ.get("STUDYO_SAHNE") != "klasik"


def sahne_istemi(kayit, kare):
    if not yeni_yontem():
        return kisi.sahne_prompt(kayit, kare)
    return isik_ekle(kisi.zemin_prompt(kayit, kare), kayit, kare)


def sahne_ciz(kayit, isler, kareler, kimlik):
    """Yeni yöntem: sahneyi portre modeli çizer, sahne modeli yalnız yüzü değiştirir."""
    kod, yas = kayit["kod"], kayit["yas"]
    if not yeni_yontem():
        motoru_calistir(kod, f"kisiler/{kod}", "sahne", yas, isler, [kimlik])
        return
    boyut = grup_boyutu() if eslik.coz(kareler[0].get("eslik"))[1] else None
    zeminler = motoru_calistir(kod, f"kisiler/{kod}/zemin", "portre", yas, isler, boyut=boyut)
    gozluklu, grupta = bool(kayit["gorunum"].get("gozluk")), bool(eslik.coz(kareler[0].get("eslik"))[1])
    yuzler = [
        is_ | {"prompt": yuz_aktar.istem(gozluklu, grupta, is_["prompt"]), "zemin": z.relative_to(ortak.KOK).as_posix(),
               "isik_adi": isik.adi(is_["prompt"]), "selfie": KISI_SELFIE_IZI in is_["prompt"],
               "goz_koru": kisi.arkasi_donuk(k),
               "goz_inik": KISI_AYNA_IZI not in is_["prompt"] and yuz_aktar.goz_asagida(k)}
        | dict(zip(("konum", "adet"), kisi.asil_konumu(kayit, k)))
        for is_, k, z in zip(isler, kareler, zeminler)
    ]
    motoru_calistir(kod, f"kisiler/{kod}", "yuz", yas, yuzler, [kimlik], boyut)


def grup_boyutu():
    """Yanında başkaları olan kare yataydır; kullanıcı oran seçtiyse o geçerli."""
    if os.environ.get("STUDYO_ORAN") in ("dikey", "yatay"):
        return None
    return tuple(round(BOYUT * k / 16) * 16 for k in ORANLAR["yatay"])


def puanla(kayit, kaynak, yol, kare):
    """(sıralama puanı, yüz benzerliği); kusurlu grup karesi temiz olanın arkasına düşer."""
    if kisi.arkasi_donuk(kare):
        return 0, None
    puan = yuz.benzerlik(kaynak, yol)
    kac = eslik.coz(kare.get("eslik"))[1]
    kusur = yuz.grup_kusuru(kaynak, yol, kac + 1, kisi.asil_konumu(kayit, kare)[0]) if kac else None
    return (puan if puan is not None else -1) - (1 if kusur else 0), puan


def sahne_uret(kayit, kareler):
    """Her kare için portreye en çok benzeyen denemeyi tutar."""
    kaynak = klasoru(kayit) / kayit["kaynak"]
    en_iyi = {}
    bekleyen = list(kareler)
    hedef = HEDEF_BENZERLIK if yeni_yontem() and not kaliteli() else yuz.ESIK
    try:
        for deneme in range(EK_DENEME + 1):
            isler = [
                {"id": f"{k['no']:02d}", "tohum": yeni_tohum(), "prompt": sahne_istemi(kayit, k)}
                for k in bekleyen
            ]
            yollar = [klasoru(kayit) / f"{i['id']}-t{i['tohum']}.png" for i in isler]
            try:
                for grup in (False, True):
                    secili = [(k, i) for k, i in zip(bekleyen, isler) if bool(eslik.coz(k.get("eslik"))[1]) is grup]
                    if secili:
                        sahne_ciz(kayit, [i for _, i in secili], [k for k, _ in secili], referans.kirpim(kaynak))
            finally:
                for kare, is_, yol in zip(bekleyen, isler, yollar):
                    if not yol.exists():
                        continue
                    sira, puan = puanla(kayit, kaynak, yol, kare)
                    onceki = en_iyi.get(kare["no"])
                    if onceki is None or sira > onceki[0]:
                        if onceki:
                            eskiye_tasi(onceki[2])
                        en_iyi[kare["no"]] = (sira, puan, yol, is_["tohum"])
                    else:
                        eskiye_tasi(yol)
            bekleyen = [k for k in bekleyen if k["no"] not in en_iyi or (en_iyi[k["no"]][0] < hedef and not kisi.arkasi_donuk(k))]
            if not bekleyen or deneme == EK_DENEME:
                break
            print(t("  Yüzü yeterince benzemeyen ya da eksik çıkan {n} kare yeniden deneniyor.", n=len(bekleyen)))
    finally:
        for kare in kareler:
            if kare["no"] in en_iyi:
                _, puan, yol, tohum = en_iyi[kare["no"]]
                kare.update(dosya=yol.name, tohum=tohum, benzerlik=None if puan is None else round(puan, 3))


def dogal_yaz(klasor, ogeler):
    hedef = klasor / "dogal"
    hedef.mkdir(parents=True, exist_ok=True)
    for eski in hedef.glob("[0-9]*-t*.jpg"):
        eski.unlink()
    biten = []
    for etiket, yol in ogeler:
        cikis = hedef / f"{yol.stem}.jpg"
        try:
            dogal.dogallastir(yol, cikis)
        except OSError as hata:
            print(t("  {ad} doğallaştırılamadı: {hata}", ad=yol.name, hata=hata))
            cikis = yol
        biten.append((etiket, cikis))
    return hedef, biten


def tablo_ve_ac(klasor, ogeler, secenek, yeniler=None):
    """yeniler: bu istekte çizilen dosya adları (uzantısız); yoksa hepsi yeni."""
    if not getattr(secenek, "ham", False):
        klasor, ogeler = dogal_yaz(klasor, ogeler)
    tablolu = getattr(secenek, "tablo", True)
    if tablolu:
        tablo.tablo_yaz(ogeler, klasor / "tablo.jpg")
    fotolar = [yol for _, yol in ogeler if yeniler is None or yol.stem in yeniler]
    print()
    for yol in fotolar:
        print(t("Fotoğraf: {yol}", yol=yol))
    if getattr(secenek, "onizleme", False):
        for yol in [klasor / "tablo.jpg"] if tablolu else fotolar:
            goster.resmi_goster(yol)
    if secenek.ac:
        if getattr(secenek, "klasor_ac", True):
            platform_.ac(klasor)
        else:
            for yol in [klasor / "tablo.jpg"] if tablolu else fotolar:
                platform_.ac(yol)


def _cizim_suresi(yol):
    try:
        return f"{json.loads(yol.with_suffix('.json').read_text(encoding='utf-8'))['sure_saniye']:>5.0f} sn"
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def _durum(kayit, kare):
    if kare["dosya"] == kayit["kaynak"]:
        durum = t("kimlik portresi")
    else:
        durum = ilerleme.benzerlik_cubugu(kare["benzerlik"], yuz.ESIK)
    return f"{durum:<24} {_cizim_suresi(klasoru(kayit) / kare['dosya'])}"


def bitir(kayit, secenek, yeniler=None):
    kayit["kareler"].sort(key=lambda k: k["no"])
    kaydet(kayit)
    sessiz = sessiz_mi(secenek)
    if not sessiz:
        ilerleme.kutu(
            t("{isim} · sonuç", isim=kayit["isim"]),
            [f"{k['no']:>2}. {k['baslik'][:28]:<28} {_durum(kayit, k)}" for k in kayit["kareler"]],
            "yesil",
        )
    gosterilen = [k for k in kayit["kareler"] if not (sessiz and k["no"] == 0)]
    ogeler = [("" if sessiz else f"{k['no']}. {k['baslik']}", klasoru(kayit) / k["dosya"]) for k in gosterilen]
    ogeler = [(etiket, yol) for etiket, yol in ogeler if yol.exists()]
    adlar = None if yeniler is None else {Path(k["dosya"]).stem for k in yeniler if "dosya" in k}
    tablo_ve_ac(klasoru(kayit), ogeler, secenek, adlar)


def sessiz_mi(secenek):
    return getattr(secenek, "sade", False) or not getattr(secenek, "bilgi", True)


def plani_goster(baslik, kareler, secenek=None):
    if sessiz_mi(secenek):
        return
    ilerleme.kutu(baslik, [f"{kare['no']}. {kare['baslik']}" for kare in kareler])


def numarala(kareler, ilk):
    return [{"no": no} | {a: k.get(a, "") for a in KARE_ALANLARI + kisi.SART_ALANLARI} for no, k in enumerate(kareler, ilk)]


def ayri_kimlik(kare, secenek):
    kadraj = kare.get("kadraj") or ""
    return sartlar.uzak_mi(kadraj) or bool(eslik.coz(kare.get("eslik"))[1]) or (getattr(secenek, "sade", False) and not sartlar.yakin_mi(kadraj))


def yeni_kisi(plan, secenek):
    kayit = {a: plan[a] for a in ("isim", "yas", "cinsiyet", "sehir", "meslek")}
    kayit["kod"] = f"{slug(plan['isim'].split()[0])}-{secrets.token_hex(2)}"
    kayit["gorunum"] = kisi.gorunum_tamamla(plan["gorunum"], plan["yas"], plan["cinsiyet"], random.SystemRandom())
    kareler = numarala(plan["kareler"], 1)
    plani_goster(
        f"{kayit['isim']}, {kayit['yas']}, {kayit['meslek']}, {kayit['sehir']}  (kod: {kayit['kod']})", kareler, secenek
    )
    if secenek.deneme:
        ayri = hizli_cekim(kareler, secenek) or ayri_kimlik(kareler[0], secenek)
        if not ayri:
            print("\n[portre]", kisi.portre_prompt(kayit, kareler[0]))
        for kare in kareler if ayri else kareler[1:]:
            print(f"\n[{kare['no']}]", sahne_istemi(kayit, kare))
        return None
    if hizli_cekim(kareler, secenek):
        hizli_kisi(kayit, kareler[0], secenek)
        return kayit["kod"]
    if ayri_kimlik(kareler[0], secenek):
        # istenen kare uzaktan ya da bir sahneyse yakın kimlik portresi ayrıca çizilir
        kimlik = kareler[0] | {"no": 0, "baslik": "kimlik"} | dict.fromkeys(("kadraj", "eylem", "hareket", "ifade", "eslik"), "")
        kalan = kareler
    else:
        kimlik, kalan = kareler[0], kareler[1:]
    print("\n" + t("Portre çiziliyor..."))
    portre_uret(kayit, kimlik)
    kayit["kaynak"] = kimlik["dosya"]
    kayit["kareler"] = [kimlik]
    kaydet(kayit)
    secenek.son_kod = kayit["kod"]
    if kalan:
        print("\n" + t("Aynı yüzle diğer kareler çiziliyor..."))
        try:
            sahne_uret(kayit, kalan)
        finally:
            kayit["kareler"] += [k for k in kalan if "dosya" in k]
            kaydet(kayit)
    bitir(kayit, secenek)
    return kayit["kod"]


def hizli_cekim(kareler, secenek):
    return not getattr(secenek, "yuz_sabit", True) and len(kareler) == 1 and not eslik.coz(kareler[0].get("eslik"))[1]


def hizli_kisi(kayit, kare, secenek):
    yuz_var = tek_cekim(kayit, kare)
    kimlik = kare
    if not yuz_var:
        # yüz seçilemeyen fotoğraftan kişi sonra çizilemez; küçük bir portre eklenir
        kimlik = kare | {"no": 0, "baslik": "kimlik"} | dict.fromkeys(("kadraj", "eylem", "hareket", "ifade", "eslik"), "")
        portre_uret(kayit, kimlik)
    kayit["kaynak"] = kimlik["dosya"]
    kayit["kareler"] = [kare] if yuz_var else [kimlik, kare]
    kaydet(kayit)
    secenek.son_kod = kayit["kod"]
    bitir(kayit, secenek, [kare])


def foto_ekle(plan, secenek, son_kod):
    kayit = kisi_bul(plan.get("kisi"), son_kod)
    kareler = numarala(plan["kareler"], max(k["no"] for k in kayit["kareler"]) + 1)
    plani_goster(t("{isim} için yeni fotoğraf", isim=kayit["isim"]), kareler, secenek)
    if secenek.deneme:
        for kare in kareler:
            print(f"\n[{kare['no']}]", sahne_istemi(kayit, kare))
        return kayit["kod"]
    secenek.son_kod = kayit["kod"]
    try:
        sahne_uret(kayit, kareler)
    finally:
        kayit["kareler"] += [k for k in kareler if "dosya" in k]
        kaydet(kayit)
    bitir(kayit, secenek, kareler)
    return kayit["kod"]


def yenile(plan, secenek, son_kod):
    kayit = kisi_bul(plan.get("kisi"), son_kod)
    eski = next((k for k in kayit["kareler"] if k["no"] == plan.get("no")), None)
    if eski is None:
        raise Hata(t("{isim} için {no} numaralı kare yok.", isim=kayit["isim"], no=plan.get("no")))
    degisiklik = plan["kareler"][0] if plan.get("kareler") else {}
    kare = dict(eski) | {a: degisiklik[a] for a in KARE_ALANLARI if degisiklik.get(a)}
    if "eslik" in degisiklik:
        kare["eslik"] = degisiklik["eslik"]
    if degisiklik.get("hareket") and degisiklik["hareket"] != eski.get("hareket"):
        kare["eylem"] = degisiklik["hareket"]
    plani_goster(t("{isim}: kare yeniden çiziliyor", isim=kayit["isim"]), [kare], secenek)
    if secenek.deneme:
        print(f"\n[{kare['no']}]", sahne_istemi(kayit, kare))
        return kayit["kod"]
    secenek.son_kod = kayit["kod"]
    try:
        sahne_uret(kayit, [kare])
    except BaseException:
        if kare["dosya"] != eski["dosya"]:
            eskiye_tasi(klasoru(kayit) / kare["dosya"])
        raise
    if kare["dosya"] == eski["dosya"]:
        raise Hata(t("Yeni karede yüz seçilemedi; eskisi duruyor, yeniden dene."))
    if eski["dosya"] != kayit["kaynak"]:
        eskiye_tasi(klasoru(kayit) / eski["dosya"])
    kayit["kareler"] = [kare if k["no"] == kare["no"] else k for k in kayit["kareler"]]
    bitir(kayit, secenek, [kare])
    return kayit["kod"]


def tek_gorsel(plan, secenek):
    kareler = numarala(plan["kareler"], 1)
    plani_goster(t("Tekil görsel"), kareler, secenek)
    isler = [{"id": f"{k['no']:02d}", "tohum": yeni_tohum(), "prompt": kisi.tek_prompt(k["sahne"], k.get("sart", ""))} for k in kareler]
    if secenek.deneme:
        for is_ in isler:
            print(f"\n[{is_['id']}]", is_["prompt"])
        return
    ad = f"{slug(kareler[0]['baslik'])[:30]}-{secrets.token_hex(2)}"
    yollar = motoru_calistir(ad, f"tek/{ad}", "portre", kisi.ASGARI_YAS, isler)
    tablo_ve_ac(TEK / ad, [(k["baslik"], y) for k, y in zip(kareler, yollar)], secenek)


def uygula(plan, secenek, son_kod):
    plan, notlar = kisi.plan_denetle(plan)
    for satir in notlar:
        print(t("Not: {not_}", not_=satir))
    niyet = plan["niyet"]
    if (istenenler := plan.get("istenenler")) and not sessiz_mi(secenek):
        ilerleme.kutu(t("Anladığım"), [f"{o['soz'][:24]:<24} {o['ingilizce'][:30]}" + (f"  ({t('{no}. kare', no=o['kare'])})" if o["kare"] else "") for o in istenenler])
    if niyet == "reddet":
        raise kisi.Ret(plan.get("neden") or kurallar.RET_NEDENI)
    if niyet == "yeni_kisi":
        return yeni_kisi(plan, secenek) or son_kod
    if niyet == "foto_ekle":
        return foto_ekle(plan, secenek, son_kod)
    if niyet == "yenile":
        return yenile(plan, secenek, son_kod)
    tek_gorsel(plan, secenek)
    return son_kod


def duzenle(kod, kaynak, istek, secenek):
    """Stüdyo karesini yazıyla değiştirir; aslı durur, sonuç duzen/ klasörüne yazılır."""
    if not istek:
        raise Hata(t("Ne değişsin? Örnek: düzenle: tişörtü kırmızı olsun"))
    kayit = kisi_bul(kod, None)
    kurallar.referans_denetle(str(kaynak))
    with Image.open(kaynak) as resim:
        genislik, yukseklik = resim.size
    with ortak.gpu_sirasi():
        with ilerleme.Asama(t("İstek okunuyor (yerel model)")):
            ingilizce = yazar.cevir(istek)
    prompt = CIZIM_DUZENLEME_ISTEMI.format(ingilizce=ingilizce)
    kurallar.prompt_denetle(prompt)
    if secenek.deneme:
        print(prompt)
        return
    no = max((int(y.name.split("-")[0]) for y in (klasoru(kayit) / "duzen").glob("*-t*.png")), default=0) + 1
    istekler = [{"id": f"{no:02d}", "tohum": yeni_tohum(), "prompt": prompt}]
    with ortak.gpu_sirasi():
        yol = motoru_calistir(
            kod, f"kisiler/{kod}/duzen", "sahne", kayit["yas"], istekler, [kaynak], boyut=(genislik, yukseklik)
        )[0]
    ogeler = [(t("önce"), kaynak), (t("sonra"), yol)]
    tablo_ve_ac(klasoru(kayit) / "duzen", ogeler, secenek, {yol.stem})


def onayla(plan):
    """GPU kilidi tutulmadan sorulur; reddedilecek plan hiç sorulmaz."""
    plan, _ = kisi.plan_denetle(plan)
    ozet = {"yeni_kisi": t("Yeni kişi"), "foto_ekle": t("Yeni fotoğraf"), "yenile": t("Yeniden çizim"), "tek_gorsel": t("Görsel")}
    satirlar = [f"• {k.get('baslik') or 'kare'}" for k in plan["kareler"]]
    if plan["niyet"] == "yeni_kisi":
        satirlar.insert(0, t("{yas} yaşında {meslek}, {sehir}", yas=plan["yas"], meslek=plan.get("meslek") or "", sehir=plan.get("sehir") or ""))
    if plan["niyet"] in ("foto_ekle", "yenile") and plan.get("isim"):
        satirlar.insert(0, f"{plan['isim']} ({plan.get('kisi')})")
    ilerleme.kutu(f"Plan · {ozet.get(plan['niyet'], plan['niyet'])}", satirlar)
    try:
        cevap = input(t("  Çizeyim mi? [E/h] ")).strip().lower()
    except EOFError:
        return False
    return cevap in ("", "e", "evet", "y")


def isle(metin, secenek, son_kod):
    ilerleme.baslat()
    yol, metin = fotograf.ayikla(metin)
    hedef = None
    if not yol:
        tur, kalan = secim.son_resim_istegi(metin)
        if tur:
            bulunan = secim.son_resim(KISILER)
            if not bulunan:
                raise Hata(t("Henüz çizilmiş bir resim yok."))
            kod, kaynak = bulunan
            print(t("  Son resim: {yol}", yol=kaynak.relative_to(ortak.KOK)))
            if tur == "duzenle":
                kisi.istek_denetle(kalan)
                duzenle(kod, kaynak, _DUZENLE.sub("", kalan), secenek)
                return kod
            hedef, metin = kod, kalan or CIZIM_BOS_ISTEK
    if yol:
        hedef, kaynak = fotograf.kare_bul(yol, KISILER)
        if uyan := _DUZENLE.match(metin):
            kisi.istek_denetle(metin)
            duzenle(hedef, kaynak, metin[uyan.end() :], secenek)
            return hedef
        kayit = kisi_bul(hedef, None)
        print(t("  Fotoğraftaki kişi: {isim} ({kod})", isim=kayit["isim"], kod=hedef))
        metin = metin or CIZIM_BOS_ISTEK
    kisi.istek_denetle(metin)
    if not hedef and senaryo.set_istegi(metin):
        return set_ciz(metin, secenek, son_kod)
    bu_istek, metin = sartlar.sade_istek(metin)
    onceki = getattr(secenek, "sade", False), secenek.adet
    secenek.sade = bu_istek or onceki[0]
    if secenek.sade and yazar.metinden_adet(metin) is None:
        secenek.adet = 1
    try:
        return _ciz_istegi(metin, secenek, son_kod, hedef)
    finally:
        secenek.sade, secenek.adet = onceki


def _netlestir(metin, secenek, son_kod, hedef=None):
    """Eksikleri model çalışmadan sorar: (tamamlanmış istek, cevaplar, hedef, yeni kişi mi)."""
    if not getattr(secenek, "sor", False) or getattr(secenek, "plan", None):
        return metin, {}, hedef, False
    a = netles.coz(metin, kisileri_oku(), son_kod, hedef)
    soran = netles.menu_soran() if arayuz.etkilesimli() else netles.duz_soran()
    ayarlar = getattr(secenek, "secimler", {})
    tam, cevaplar = netles.sor(metin, a, ayarlar, soran, getattr(secenek, "detayli", False))
    hedef = netles.secilen_kod(cevaplar) or hedef
    if tam != metin:
        kisi.istek_denetle(tam)
        print(ilerleme.boya(f"  → {tam}", "soluk"))
    return tam, cevaplar, hedef, not hedef and netles.yeni_kisi_mi(a, cevaplar)


def _secimleri_isle(plan, metin, secenek, cevaplar):
    """Cevaplar ve kayıtlı seçimler plana kesin olarak yazılır."""
    secimler = dict(getattr(secenek, "secimler", {})) | netles.secimler(cevaplar)
    mekan = secimler.get("mekan", "oto")
    yer = dict(secim.MEKANLAR).get(mekan, "")
    giysi = {"renk": secim.RENKLER.get(cevaplar.get("renk"), ""), "boy": secim.BOYLAR.get(cevaplar.get("boy"), "")}
    for deger in (mekan, cevaplar.get("renk", ""), cevaplar.get("boy", "")):
        kisi.istek_denetle(deger) if deger not in ("", "oto") else None
    cevrilecek = [a for a in giysi if cevaplar.get(a) and not giysi[a]]
    if cevrilecek or (mekan != "oto" and not yer):
        with ortak.gpu_sirasi():
            with ilerleme.Asama(t("Seçimlerin hazırlanıyor")):
                if mekan != "oto" and not yer:
                    yer = yazar.cevir_yer(mekan)
                for alan in cevrilecek:
                    giysi[alan] = yazar.cevir_soz(cevaplar[alan])
    return secim.giysiyi_isle(secim.uygula(plan, metin, secimler, yer), **giysi)


def set_ciz(metin, secenek, son_kod):
    """Kişiyi yerel model okur, 12 kareyi senaryo kurar."""
    metin = _netlestir(metin, secenek, son_kod)[0]
    kalan, tema = senaryo.istek_ayikla(metin)
    with ortak.gpu_sirasi():
        if secenek.plan:
            plan = json.loads(secenek.plan.read_text(encoding="utf-8"))
        else:
            with ilerleme.Asama(t("İstek okunuyor"), gecici=True):
                plan = yazar.planla(kalan, kisileri_oku(), None, 1)
    if plan["niyet"] == "reddet":
        raise kisi.Ret(plan.get("neden") or kurallar.RET_NEDENI)
    if plan["niyet"] != "yeni_kisi":
        raise Hata(t("Set yeni bir kişi için kurulur. Örnek: /set 34 yaşında bir mimar, İzmir"))
    plan["kareler"] = senaryo.kur(plan, yeni_tohum(), tema, metin=metin)
    if getattr(secenek, "onay", False) and not secenek.sade and not onayla(plan):
        print(t("  Vazgeçildi. İsteği biraz değiştirip yeniden yazabilirsin."))
        return son_kod
    with ortak.gpu_sirasi():
        kod = uygula(plan, secenek, son_kod)
    print(ilerleme.boya("\n  " + t("✔ Bitti · toplam süre {sure}", sure=ilerleme.sure_yazisi(ilerleme.gecen())), "yesil", "kalin"))
    return kod


def _durus_tarifi(kareler, metin):
    kisiler = [eslik.coz(k.get("eslik"))[1] + 1 for k in kareler]
    for kare, kac, ad in zip(kareler, kisiler, poz.kare_pozlari(metin, kisiler)):
        if not ad:
            continue
        eylem, kadraj = tarif.ekle(kare.get("eylem"), metin, kac, ad=ad)
        if eylem:
            kare["eylem"] = kare["hareket"] = eylem
        kare["kadraj"] = kare.get("kadraj") or kadraj


def _ciz_istegi(metin, secenek, son_kod, hedef):
    # cevaplar plana metinden ayrı yazılır; yoksa "zaten söylendi" sayılırlar
    tam, cevaplar, hedef, yeni = _netlestir(metin, secenek, son_kod, hedef)
    with ortak.gpu_sirasi():
        if secenek.plan:
            plan = json.loads(secenek.plan.read_text(encoding="utf-8"))
        else:
            with ilerleme.Asama(t("İstek okunuyor"), gecici=True):
                plan = yazar.planla(
                    tam, kisileri_oku(), son_kod, secenek.adet, hedef=hedef, yeni=yeni,
                    insansiz=netles.KIMSESIZ in cevaplar.values(),
                )  # fmt: skip
    plan = _secimleri_isle(plan, metin, secenek, cevaplar)
    metin = tam
    if plan["niyet"] in ("yeni_kisi", "foto_ekle"):
        _durus_tarifi(plan["kareler"], metin)
    if getattr(secenek, "onay", False) and not secenek.sade and not onayla(plan):
        print(t("  Vazgeçildi. İsteği biraz değiştirip yeniden yazabilirsin."))
        return son_kod
    with ortak.gpu_sirasi():
        kod = uygula(plan, secenek, son_kod)
    print(ilerleme.boya("\n  " + t("✔ Bitti · toplam süre {sure}", sure=ilerleme.sure_yazisi(ilerleme.gecen())), "yesil", "kalin"))
    return kod


def listele():
    kayitlar = kisileri_oku()
    if not kayitlar:
        print(t("Henüz kişi yok."))
    for kayit in kayitlar:
        print(f"  {kayit['kod']:<16} {kayit['isim']}, {kayit['yas']}, {kayit['sehir']}: {len(kayit['kareler'])} {t('fotoğraf')}")


def komut(metin, secenek, son_kod):
    """Beyne gitmeden işlenen komutlar. İşlendiyse True döner."""
    sade = slug(metin)
    if sade in ("liste", "listele"):
        listele()
    elif sade in ("yardim", "help"):
        print(YARDIM)
    elif sade == "ac" or sade.startswith("ac-"):
        hedef = klasoru(kisi_bul(metin.split(maxsplit=1)[1] if " " in metin else "", son_kod))
        if not getattr(secenek, "ham", False) and (hedef / "dogal").is_dir():
            hedef = hedef / "dogal"
        print(hedef)
        platform_.ac(hedef)
    else:
        return False
    return True


def guvenli_isle(metin, secenek, son_kod):
    secenek.son_kod = son_kod
    try:
        if not komut(metin, secenek, son_kod):
            return isle(metin, secenek, son_kod)
    except kisi.Ret as ret:
        print(t("Üretmedim: {neden}", neden=t(str(ret))))
    except (Hata, yazar.YazarHatasi, fotograf.FotografHatasi) as hata:
        print(t("Hata: {hata}", hata=t(str(hata))))
    except KeyboardInterrupt:
        print("\n" + t("Durduruldu."))
    except SystemExit as cikis:
        print(t("Hata: {hata}", hata=t(str(cikis))))
    except Exception as hata:
        print(t("Beklenmeyen hata ({tur}): {hata}", tur=type(hata).__name__, hata=hata))
    return secenek.son_kod


def dongu(secenek):
    oturum = sohbet.Sohbet(sys.modules[__name__], secenek)
    oturum.karsila()
    son_kod = None
    while True:
        try:
            metin = oturum.istem()
            if slug(metin) in ("cik", "cikis", "exit", "quit", "q"):
                return
            metin = oturum.cevir(metin)
            if metin and not oturum.komut(metin):
                komut_mu = metin.startswith("/") and not fotograf.var_mi(metin)
                son_kod = guvenli_isle(metin[1:] if komut_mu else metin, secenek, son_kod)
                if son_kod and not komut_mu:
                    print(ilerleme.boya(t("  Sırada: '2 numarayı yeniden yap' · 'sahilde bir tane daha ekle' · /ac"), "soluk"))
        except EOFError:
            return
        except KeyboardInterrupt:
            print("\n" + t("Çıkmak için /cik yaz."))
        except UnicodeDecodeError:
            print(t("Yazı okunamadı, yeniden yazar mısın?"))


def main():
    ayristirici = argparse.ArgumentParser(prog="ciz", description="Yazdığını çizer.", epilog=YARDIM,
                                          formatter_class=argparse.RawDescriptionHelpFormatter)
    ayristirici.add_argument("istek", nargs="*")
    ayristirici.add_argument("--adet", type=int, help="kişi başı fotoğraf (varsayılan 4)")
    ayristirici.add_argument("--hizli", action="store_true", help="küçük boyut, tek fotoğraf")
    ayristirici.add_argument("--kaliteli", action="store_true", help="temel model: daha gerçek, kare başı birkaç dakika")
    ayristirici.add_argument("--plan", type=Path, help="beyni atla, hazır plan dosyasını kullan")
    ayristirici.add_argument("--deneme", action="store_true", help="planı ve prompt'ları göster, çizme")
    ayristirici.add_argument("--acma", dest="ac", action="store_false", help=f"klasörü {platform_.DOSYA_YONETICISI} ile açma")
    ayristirici.add_argument("--ham", action="store_true", help="doğallaştırma yapma, ham PNG'leri göster")
    ayristirici.add_argument("--tablo", action="store_true", help="kareleri tek görselde de topla")
    ayristirici.add_argument("--bilgi", action="store_true", help="kişi kartı, plan ve sonuç listesini yaz")
    ayristirici.add_argument("--yuz", dest="yuz_sabit", action="store_true", help="ayrı yüz portresi çiz (yavaş, yüz daha tutarlı)")
    secenek = ayristirici.parse_args()
    secenek.klasor_ac = False
    secenek.bilgi = secenek.bilgi or secenek.deneme
    if secenek.istek in (["start"], ["basla"], ["başla"]):
        secenek.istek = []
    secenek.secili = {"adet": secenek.adet} if secenek.adet else {}
    if secenek.hizli:
        secenek.secili = {"kalite": "hizli", "adet": secenek.adet or 1}
    if secenek.kaliteli:
        secenek.secili["kalite"] = "yuksek"
        os.environ["STUDYO_KALITE"] = "yuksek"
    if secenek.hizli:
        global BOYUT
        BOYUT = HIZLI_BOYUT
    secenek.adet = secenek.adet or (1 if secenek.hizli else VARSAYILAN_ADET)

    if secenek.istek or secenek.plan:
        kayitlar = kisileri_oku()
        secenek.sor = sys.stdin.isatty() and sys.stdout.isatty()
        sozler = [shlex.quote(str(Path(s).resolve())) if Path(s).is_file() else s for s in secenek.istek]
        guvenli_isle(" ".join(sozler), secenek, kayitlar[-1]["kod"] if kayitlar else None)
    else:
        dongu(secenek)


if __name__ == "__main__":
    main()
