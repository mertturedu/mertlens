import os
import shutil
import sys
import threading
import time
import unicodedata

from dil import t

DONEN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
CUBUK = 24
BASLA_DEGISKENI = "STUDYO_BASLA"
RENK = {"kalin": "1", "soluk": "2", "kirmizi": "31", "yesil": "32", "sari": "33", "mavi": "34", "pembe": "35", "camgobegi": "36"}


def renkli(akis=None):
    return (akis or sys.stdout).isatty() and "NO_COLOR" not in os.environ


def boya(metin, *bicimler, akis=None):
    if not bicimler or not renkli(akis):
        return metin
    return f"\033[{';'.join(RENK[b] for b in bicimler)}m{metin}\033[0m"


def sure_yazisi(saniye):
    return f"{int(saniye) // 60:02d}:{int(saniye) % 60:02d}"


def baslat():
    """Toplam sayacı sıfırlar; alt süreçler de aynı sayacı görür."""
    os.environ[BASLA_DEGISKENI] = str(time.time())


def gecen():
    return time.time() - float(os.environ.get(BASLA_DEGISKENI) or time.time())


def _genislik(metin):
    return sum(2 if unicodedata.east_asian_width(h) in "WF" else 1 for h in metin)


def kutu(baslik, satirlar, renk="camgobegi"):
    en = max(40, shutil.get_terminal_size((80, 24)).columns - 2)
    ic = min(en, max([_genislik(baslik) + 4] + [_genislik(s) + 4 for s in satirlar]))
    print()
    print(boya("╭─ ", renk) + boya(baslik, "kalin") + boya(" " + "─" * max(0, ic - _genislik(baslik) - 3) + "╮", renk))
    for satir in satirlar:
        while _genislik(satir) > ic - 4:
            satir = satir[:-2] + "…"
        print(boya("│", renk) + "  " + satir + " " * (ic - 2 - _genislik(satir)) + boya("│", renk))
    print(boya("╰" + "─" * ic + "╯", renk), flush=True)


def benzerlik_cubugu(puan, esik):
    if puan is None:
        return t("yüz seçilemedi")
    dolu = max(0, min(10, round(puan / 0.8 * 10)))
    return f"{'▮' * dolu}{'▯' * (10 - dolu)} {puan:.2f}" + ("" if puan >= esik else "  " + t("zayıf"))


class Asama:
    """Süren işi tek satırda, geçen süre ve varsa adım çubuğuyla gösterir."""

    def __init__(self, ad, akis=None, gecici=False):
        self.ad = ad
        self.gecici = gecici
        self.akis = akis or sys.stdout
        self.canli = self.akis.isatty()
        self.adim = self.toplam = 0
        self._bitti = threading.Event()
        self._kilit = threading.Lock()
        self._is = None

    def satir(self, isaret, renk="camgobegi"):
        cubuk = ""
        if self.toplam:
            dolu = CUBUK * self.adim // self.toplam
            cubuk = (
                f"  {boya('━' * dolu, renk, akis=self.akis)}{boya('─' * (CUBUK - dolu), 'soluk', akis=self.akis)}"
                f" %{100 * self.adim // self.toplam:<3} {t('adım')} {self.adim}/{self.toplam}"
            )
        sureler = f"{sure_yazisi(time.monotonic() - self.basla)}  · {t('toplam')} {sure_yazisi(gecen())}"
        return f"  {boya(isaret, renk, 'kalin', akis=self.akis)} {self.ad}{cubuk}  {boya(sureler, 'soluk', akis=self.akis)}"

    def _ciz(self, isaret, renk="camgobegi", son=""):
        with self._kilit:
            self.akis.write(f"\r\033[K{self.satir(isaret, renk)}{son}")
            self.akis.flush()

    def _dondur(self):
        sira = 0
        while not self._bitti.wait(0.2):
            sira += 1
            self._ciz(DONEN[sira % len(DONEN)])

    def ilerlet(self, adim, toplam):
        self.adim, self.toplam = adim, toplam

    def __enter__(self):
        self.basla = time.monotonic()
        if self.canli:
            self._ciz(DONEN[0])
            self._is = threading.Thread(target=self._dondur, daemon=True)
            self._is.start()
        else:
            print(f"… {self.ad}", file=self.akis, flush=True)
        return self

    def __exit__(self, tur, deger, iz):
        self._bitti.set()
        if self._is:
            self._is.join()
        isaret, renk = ("✗", "kirmizi") if tur else ("✓", "yesil")
        if self.canli and self.gecici and not tur:
            self.akis.write("\r\033[K")
            self.akis.flush()
        elif self.canli:
            self._ciz(isaret, renk, "\n")
        else:
            print(self.satir(isaret, renk), file=self.akis, flush=True)
        return False


class AdimIzleyici:
    """mflux her adımda çağırır."""

    asama = None

    def call_in_loop(self, t, seed, prompt, latents, config, time_steps):
        if self.asama:
            toplam = len(time_steps)
            onceki = self.asama.adim if getattr(self.asama, "toplam", toplam) in (0, None, toplam) else 0
            self.asama.ilerlet(onceki + 1, toplam)
