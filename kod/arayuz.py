"""Ok tuşlarıyla gezilen menüler ve açılış ekranı. Uçbirim yoksa çağıran düz sorulara döner."""

import os
import select
import shutil
import sys
import termios
import tty
import unicodedata
from contextlib import contextmanager

import ilerleme
from ilerleme import boya

YAZ = "Kendim yazacağım…"
ETIKET = {
    "oto": "Oto (uygulama seçsin)", "yakin": "Yakın çekim", "bel": "Belden", "boydan": "Boydan", "uzak": "Uzaktan",
    "kafede": "Kafede", "parkta": "Parkta", "evde": "Evde", "sahilde": "Sahilde",
    "acik": "açık", "kapali": "kapalı", "hizli": "hızlı", "yuksek": "yüksek", "amator": "amatör",
    "dikey": "dikey", "yatay": "yatay", "kare": "kare",
}
KISI_ETIKETI = {"1": "Tek başına", "2": "2 kişi", "3": "3 kişi", "4": "4 kişi"}
AD = {
    "adet": "Fotoğraf sayısı", "kalite": "Kalite", "stil": "Tarz", "sahne": "Yöntem", "oran": "Oran",
    "onay": "Çizmeden önce sor", "soru": "Eksikleri sor", "ac": "Klasörü aç", "dogal": "Telefon görünümü",
    "onizleme": "Bitince göster", "bilgi": "Kişi kartı", "mekan": "Yer", "kisi": "Kişi sayısı", "mesafe": "Uzaklık",
}
GRUPLAR = (
    ("Kare", ("mekan", "kisi", "mesafe", "adet", "oran")),
    ("Görünüm", ("kalite", "stil", "sahne", "dogal")),
    ("Akış", ("soru", "onay", "bilgi", "onizleme", "ac")),
)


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


@contextmanager
def tus_kipi():
    fd = sys.stdin.fileno()
    eski = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd, termios.TCSANOW)
        sys.stdout.write("\033[?25l")
        yield fd
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, eski)
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


def tus(fd):
    ilk = os.read(fd, 1)
    if ilk == b"\x1b":
        devam = b""
        while len(devam) < 2 and select.select([fd], [], [], 0.05)[0]:
            devam += os.read(fd, 1)
        return {b"[A": "yukari", b"[B": "asagi", b"[C": "sag", b"[D": "sol"}.get(devam, "kacis")
    if ilk in (b"\r", b"\n"):
        return "gir"
    return {b"k": "yukari", b"j": "asagi", b"h": "sol", b"l": "sag", b"q": "kacis", b"": "kacis"}.get(ilk, ilk.decode("ascii", "ignore"))


class Blok:
    """Aynı yerde yeniden çizilen satırlar."""

    def __init__(self):
        self.boy = 0

    def ciz(self, satirlar):
        yukari = f"\033[{self.boy}A" if self.boy else ""
        sys.stdout.write(yukari + "\r\033[J" + "".join(f"{s}\n" for s in satirlar))
        sys.stdout.flush()
        self.boy = len(satirlar)


def _satir(secili, metin, ek=""):
    en = sutun() - 6 - genislik(ek)
    if secili:
        return f"  {boya('❯', 'pembe', 'kalin')} {boya(sigdir(metin, en), 'kalin')}{boya(ek, 'soluk')}"
    return f"    {boya(sigdir(metin, en), 'soluk')}{boya(ek, 'soluk')}"


def menu(baslik, secenekler, ipucu="↑↓ seç · Enter onayla · Esc geç", ozet=True):
    """secenekler: [(deger, etiket)]. Seçilen değeri, vazgeçilirse None döndürür."""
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
        cevap = secilen[1] if secilen else "oto"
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
    """secim.sorular listesini menüyle sorar; Esc kalan hepsini oto bırakır."""
    cevaplar = {}
    if not liste:
        return cevaplar
    print()
    print(boya(f"  Birkaç ayrıntı eksik ({len(liste)} soru). İlk seçenek oto; Esc hepsini oto yapar.", "soluk"))
    for alan, soru, secenekler in liste:
        etiketler = KISI_ETIKETI if alan == "kisi" else ETIKET
        satirlar = [("oto", ETIKET["oto"])] + [(s, etiketler.get(s, s.capitalize())) for s in secenekler]
        if alan not in ("kisi", "mesafe"):
            satirlar.append((YAZ, YAZ))
        cevap = menu(soru, satirlar)
        if cevap is None:
            break
        if cevap == YAZ:
            cevap = yazi_iste(soru)
        if cevap and cevap != "oto":
            cevaplar[alan] = cevap
    return cevaplar


def ayar_paneli(ayarlar, secenekler, aciklama):
    """↑↓ satır, ←→ değer; (ad, yeni değer) listesini döndürür."""
    sirali = [ad for _, adlar in GRUPLAR for ad in adlar if ad in ayarlar]
    degerler = dict(ayarlar)
    sira, blok = 0, Blok()
    while True:
        with tus_kipi() as fd:
            while True:
                satirlar = [f"  {boya('Ayarlar', 'kalin')}"]
                for grup, adlar in GRUPLAR:
                    satirlar.append(boya(f"  {grup}", "camgobegi"))
                    for ad in adlar:
                        if ad not in degerler:
                            continue
                        secili = ad == sirali[sira]
                        deger = degerler[ad]
                        yazi = ETIKET.get(deger, deger) if deger != "oto" else "oto"
                        ok = boya("❯", "pembe", "kalin") if secili else " "
                        renk = ("kalin",) if secili else () if deger not in ("oto",) else ("soluk",)
                        kutu = f"‹ {yazi} ›" if secili and ad in secenekler else str(yazi)
                        satirlar.append(f"  {ok} {AD.get(ad, ad):<20}{boya(sigdir(kutu, sutun() - 28), *renk)}")
                ad = sirali[sira]
                satirlar.append(boya(f"    {sigdir(aciklama[ad], sutun() - 6)}", "soluk"))
                ipucu = "Enter yaz · " if ad not in secenekler else "←→ değiştir · "
                satirlar.append(boya(f"    ↑↓ gez · {ipucu}Esc kaydet ve çık", "soluk"))
                blok.ciz(satirlar)
                basilan = tus(fd)
                if basilan in ("yukari", "asagi"):
                    sira = (sira + (1 if basilan == "asagi" else -1)) % len(sirali)
                elif basilan in ("sol", "sag", "gir", " ") and ad in secenekler:
                    liste = secenekler[ad]
                    degerler[ad] = liste[(liste.index(degerler[ad]) + (-1 if basilan == "sol" else 1)) % len(liste)]
                elif basilan == "gir":
                    break
                elif basilan == "kacis":
                    blok.ciz([])
                    return [(a, d) for a, d in degerler.items() if d != ayarlar[a]]
        ad = sirali[sira]
        degerler[ad] = yazi_iste(f"{AD.get(ad, ad)} (boş = oto):") or "oto"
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
    baslik = ("RESİM STÜDYOSU", boya("RESİM STÜDYOSU", "kalin", "pembe"))
    alt = "Yazdığını çizer · bu Mac'te · ücretsiz"
    print()
    _cerceve(
        [baslik, (alt, boya(alt, "soluk")), bos]
        + [(f"› {o}", boya("› ", "pembe") + o) for o in ornekler]
        + [bos]
        + [(k, boya(k, "soluk")) for k in ("/ komut menüsü · /ayarlar · /yardim · /cik",)],
        "pembe",
    )


def durum_satiri(ayarlar):
    """Yalnız oto olmayan seçimler öne çıkar."""
    cipler = []
    if ayarlar.get("mekan", "oto") != "oto":
        cipler.append(f"yer: {ayarlar['mekan']}")
    if ayarlar.get("kisi", "oto") != "oto":
        cipler.append(KISI_ETIKETI[ayarlar["kisi"]].lower())
    if ayarlar.get("mesafe", "oto") != "oto":
        cipler.append(ETIKET[ayarlar["mesafe"]].lower())
    secili = "".join(f" {boya(f'[{c}]', 'camgobegi')}" for c in cipler) or boya(" her şey oto", "soluk")
    ek = [f"{ayarlar['adet']} foto"]
    if ayarlar.get("soru") == "kapali":
        ek.append("sorusuz")
    if ayarlar.get("bilgi") == "kapali":
        ek.append("yalnız resim")
    cizgi = boya("─" * min(sutun() - 4, 64), "soluk")
    return f"  {cizgi}\n " + secili + boya("  · " + " · ".join(ek), "soluk")
