"""Ok tuşlarıyla gezilen menüler ve açılış ekranı. Uçbirim yoksa çağıran düz sorulara döner."""

import os
import shutil
import sys
import unicodedata

import dil
import ilerleme
import platform_
from dil import t
from ilerleme import boya
from platform_ import tus, tus_kipi

YAZ = "Kendim yazacağım…"
ETIKET = {
    "oto": "Oto (uygulama seçsin)", "yakin": "Yakın çekim", "bel": "Belden", "boydan": "Boydan", "uzak": "Uzaktan",
    "kafede": "Kafede", "parkta": "Parkta", "evde": "Evde", "sahilde": "Sahilde",
    "acik": "açık", "kapali": "kapalı", "detayli": "ayrıntılı", "hizli": "hızlı", "yuksek": "yüksek", "amator": "amatör",
    "dikey": "dikey", "yatay": "yatay", "kare": "kare", "turkce": "Türkçe", "ingilizce": "English",
    "yeni": "yeni", "klasik": "klasik", "sade": "düz", "foto": "fotoğraf", "klasor": "klasör", "normal": "normal",
}
KISI_ETIKETI = {"1": "Tek başına", "2": "2 kişi", "3": "3 kişi", "4": "4 kişi"}
AD = {
    "adet": "Fotoğraf sayısı", "kalite": "Kalite", "stil": "Tarz", "sahne": "Yöntem", "oran": "Oran",
    "onay": "Çizmeden önce sor", "soru": "Eksikleri sor", "ac": "Klasörü aç", "dogal": "Telefon görünümü",
    "onizleme": "Uçbirimde göster", "bilgi": "Bilgileri yaz", "mekan": "Yer", "kisi": "Kişi sayısı", "mesafe": "Uzaklık",
    "dil": "Dil / Language", "yuz": "Yüzü sabitle", "tablo": "Toplu tablo",
}
GRUPLAR = (
    ("Genel", ("dil",)),
    ("Kare", ("mekan", "kisi", "mesafe", "adet", "oran")),
    ("Görünüm", ("kalite", "stil", "sahne", "dogal", "yuz")),
    ("Akış", ("soru", "onay")),
    ("Bitince", ("ac", "onizleme", "tablo", "bilgi")),
)


def etiket(deger):
    """Ayar değerinin arayüz dilinde görünen adı."""
    deger = str(deger)
    if dil.ingilizce_mi():
        return dil.DEGER_EN.get(deger, t(ETIKET.get(deger, deger)))
    return ETIKET.get(deger, deger)


def etkilesimli():
    return sys.stdin.isatty() and sys.stdout.isatty() and os.environ.get("TERM") != "dumb"


def genislik(metin):
    return sum(2 if unicodedata.east_asian_width(h) in "WF" else 1 for h in metin)


def sigdir(metin, en):
    if genislik(metin) <= en:
        return metin
    while metin and genislik(metin) > en - 1:
        metin = metin[:-1]
    return metin + "…"


def sutun():
    return max(40, shutil.get_terminal_size((80, 24)).columns)


class Blok:
    """Aynı yerde yeniden çizilen satırlar."""

    def __init__(self):
        self.boy = 0

    def ciz(self, satirlar):
        yukari = f"\033[{self.boy}A" if self.boy else ""
        sys.stdout.write(yukari + "\r\033[J\033[?7l" + "".join(f"{s}\n" for s in satirlar) + "\033[?7h")
        sys.stdout.flush()
        self.boy = len(satirlar)


def _satir(secili, metin, ek=""):
    en = sutun() - 6 - genislik(ek)
    if secili:
        return f"  {boya('❯', 'pembe', 'kalin')} {boya(sigdir(metin, en), 'kalin')}{boya(ek, 'soluk')}"
    return f"    {boya(sigdir(metin, en), 'soluk')}{boya(ek, 'soluk')}"


def menu(baslik, secenekler, ipucu=None, ozet=True):
    """secenekler: [(deger, etiket)]. Seçilen değeri, vazgeçilirse None döndürür."""
    ipucu = ipucu or t("↑↓ seç · Enter onayla · Esc geç")
    sira, blok = 0, Blok()
    gorunen = max(4, min(len(secenekler), shutil.get_terminal_size((80, 24)).lines - 5))
    with tus_kipi() as fd:
        while True:
            bas = max(0, min(sira - gorunen + 1, len(secenekler) - gorunen))
            blok.ciz(
                [f"  {boya('?', 'camgobegi', 'kalin')} {boya(sigdir(baslik, sutun() - 6), 'kalin')}"]
                + [_satir(bas + i == sira, etiket) for i, (_, etiket) in enumerate(secenekler[bas : bas + gorunen])]
                + [boya(f"    {sigdir(ipucu, sutun() - 6)}", "soluk")]
            )
            basilan = tus(fd)
            if basilan in ("yukari", "asagi"):
                sira = (sira + (1 if basilan == "asagi" else -1)) % len(secenekler)
            elif basilan.isdigit() and 1 <= int(basilan) <= len(secenekler):
                sira = int(basilan) - 1
            elif basilan in ("gir", "kacis"):
                break
    secilen = secenekler[sira] if basilan == "gir" else None
    if ozet:
        cevap = secilen[1] if secilen else t("oto")
        blok.ciz([f"  {boya('✓', 'yesil', 'kalin')} {baslik} {boya('· ' + cevap, 'camgobegi')}"] if secilen is None or secilen[0] != YAZ else [])
    else:
        blok.ciz([])
    return secilen[0] if secilen else None


def yazi_iste(soru):
    try:
        return " ".join(input(f"  {boya('✎', 'pembe', 'kalin')} {soru} ").split())[:60]
    except EOFError:
        return ""


def sorular_sor(liste):
    """(alan, soru, seçenekler) listesini menüyle sorar."""
    cevaplar = {}
    if not liste:
        return cevaplar
    print()
    for alan, soru, secenekler in liste:
        etiketler = KISI_ETIKETI if alan == "kisi" else ETIKET
        satirlar = [("oto", t(ETIKET["oto"]))] + [(s, t(etiketler.get(s, s.capitalize()))) for s in secenekler]
        if alan not in ("kisi", "mesafe"):
            satirlar.append((YAZ, t(YAZ)))
        cevap = menu(soru, satirlar)
        if cevap is None:
            break
        if cevap == YAZ:
            cevap = yazi_iste(soru)
        if cevap and cevap != "oto":
            cevaplar[alan] = cevap
    return cevaplar


def ayar_paneli(ayarlar, secenekler, aciklama):
    """↑↓ satır, ←→ değer; (ad, yeni değer) listesini döndürür. aciklama(ad, deger=None) metni verir."""
    degerler = {ad: str(d) for ad, d in ayarlar.items()}
    sirali = [ad for _, adlar in GRUPLAR for ad in adlar if ad in degerler]
    sira, blok = 0, Blok()
    while True:
        with tus_kipi() as fd:
            while True:
                ad = sirali[sira]
                liste = secenekler.get(ad, ())
                alt = [boya(f"  {sigdir(aciklama(ad), sutun() - 4)}", "kalin")]
                for d in () if ad == "adet" else liste:
                    isaret = "●" if d == degerler[ad] else "○"
                    yazi = sigdir(f"    {isaret} {etiket(d):<12} {aciklama(ad, d)}", sutun() - 2)
                    alt.append(boya(yazi, "camgobegi" if d == degerler[ad] else "soluk"))
                ipucu = t("←→ değiştir") if liste else t("Enter yaz")
                alt.append(boya(sigdir(f"    {t('↑↓ gez')} · {ipucu} · {t('Esc kaydet ve çık')}", sutun() - 2), "soluk"))
                satirlar, secili_satir = [], 0
                for grup, adlar in GRUPLAR:
                    satirlar.append(boya(f"  {t(grup)}", "camgobegi"))
                    for a in adlar:
                        if a not in degerler:
                            continue
                        secili = a == ad
                        yazi = etiket(degerler[a])
                        ok = boya("❯", "pembe", "kalin") if secili else " "
                        renk = ("kalin",) if secili else ("soluk",) if degerler[a] in ("oto", "kapali") else ()
                        kutu = f"‹ {yazi} ›" if secili and secenekler.get(a) else yazi
                        if secili:
                            secili_satir = len(satirlar)
                        satirlar.append(f"  {ok} {t(AD.get(a, a)):<24} {boya(sigdir(kutu, sutun() - 31), *renk)}")
                # kısa uçbirimde liste seçili satırın çevresinde kayar
                yer = max(4, shutil.get_terminal_size((80, 24)).lines - len(alt) - 2)
                ilk = max(0, min(secili_satir - yer // 2, len(satirlar) - yer))
                blok.ciz([f"  {boya(t('Ayarlar'), 'kalin')}", *satirlar[ilk : ilk + yer], *alt])
                basilan = tus(fd)
                if basilan in ("yukari", "asagi"):
                    sira = (sira + (1 if basilan == "asagi" else -1)) % len(sirali)
                elif basilan in ("sol", "sag", "gir", " ") and liste:
                    degerler[ad] = liste[(liste.index(degerler[ad]) + (-1 if basilan == "sol" else 1)) % len(liste)]
                elif basilan == "gir":
                    break
                elif basilan == "kacis":
                    blok.ciz([])
                    return [(a, d) for a, d in degerler.items() if d != str(ayarlar[a])]
        ad = sirali[sira]
        degerler[ad] = yazi_iste(f"{t(AD.get(ad, ad))} ({t('boş = oto')}):") or "oto"
        sys.stdout.write("\033[1A\r\033[J")


def _cerceve(satirlar, renk):
    """satirlar: [(düz metin, boyalı metin)]"""
    ic = min(sutun() - 4, 64)
    print(boya("  ╭" + "─" * ic + "╮", renk))
    for duz, boyali in satirlar:
        if genislik(duz) > ic - 4:
            duz = boyali = sigdir(duz, ic - 4)
        print(boya("  │", renk) + "  " + boyali + " " * (ic - 2 - genislik(duz)) + boya("│", renk))
    print(boya("  ╰" + "─" * ic + "╯", renk), flush=True)


def acilis(ornekler):
    bos = ("", "")
    ad = t("RESİM STÜDYOSU")
    baslik = (ad, boya(ad, "kalin", "pembe"))
    alt = t("Yazdığını çizer · {yer} · ücretsiz", yer=t(platform_.BU_BILGISAYAR))
    print()
    _cerceve(
        [baslik, (alt, boya(alt, "soluk")), bos]
        + [(f"› {o}", boya("› ", "pembe") + o) for o in ornekler]
        + [bos]
        + [(k, boya(k, "soluk")) for k in (t("/ yaz: komutlar açılır · /ayarlar · /dil · /yardim"),)],
        "pembe",
    )


def durum_satiri(ayarlar):
    """Yalnız oto olmayan seçimler öne çıkar."""
    cipler = []
    if ayarlar.get("mekan", "oto") != "oto":
        cipler.append(f"{t('yer')}: {ayarlar['mekan']}")
    if ayarlar.get("kisi", "oto") != "oto":
        cipler.append(t(KISI_ETIKETI[ayarlar["kisi"]]).lower())
    if ayarlar.get("mesafe", "oto") != "oto":
        cipler.append(t(ETIKET[ayarlar["mesafe"]]).lower())
    secili = "".join(f" {boya(f'[{c}]', 'camgobegi')}" for c in cipler) or boya(" " + t("her şey oto"), "soluk")
    ek = [f"{ayarlar['adet']} {t('foto')}"]
    if ayarlar.get("soru") == "kapali":
        ek.append(t("sorusuz"))
    cizgi = boya("─" * min(sutun() - 4, 64), "soluk")
    return f"  {cizgi}\n " + secili + boya("  · " + " · ".join(ek), "soluk")
