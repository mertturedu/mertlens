"""Komut satırı: "/" yazınca altında açıklamalı öneriler açılır. Enter çalıştırır, Tab tamamlar."""

import sys
from typing import NamedTuple

from arayuz import genislik, sigdir, sutun
from ilerleme import boya
from platform_ import satir_kipi, satir_tusu

ISTEM = "› "
GORUNEN = 8


class Oneri(NamedTuple):
    tam: str
    ad: str
    aciklama: str = ""
    bekler: bool = False


class Satir:
    """Uçbirimden bağımsız düzenleme durumu."""

    def __init__(self, oneriler=lambda _: [], gecmis=()):
        self.kaynak = oneriler
        self.gecmis = list(gecmis)
        self.metin = self.taslak = ""
        self.imlec = self.secili = 0
        self.sira = len(self.gecmis)
        self.kapali = False

    def oneriler(self):
        if self.kapali or not self.metin.startswith("/"):
            return []
        return self.kaynak(self.metin)

    def _yaz(self, metin, imlec=None):
        self.metin = metin
        self.imlec = len(metin) if imlec is None else imlec
        self.secili, self.kapali = 0, False

    def bas(self, tus):
        """Satır gönderildiyse True."""
        liste = self.oneriler()
        secilen = liste[self.secili % len(liste)] if liste else None
        sol, sag = self.metin[: self.imlec], self.metin[self.imlec :]
        if tus == "gir":
            if secilen and self.metin.rstrip() != secilen.tam.rstrip():
                self._yaz(secilen.tam + (" " if secilen.bekler else ""))
                return not secilen.bekler
            return True
        if tus == "sekme":
            if secilen:
                self._yaz(secilen.tam + " ")
        elif tus in ("yukari", "asagi"):
            yon = -1 if tus == "yukari" else 1
            if liste:
                self.secili = (self.secili + yon) % len(liste)
            elif 0 <= self.sira + yon <= len(self.gecmis):
                if self.sira == len(self.gecmis):
                    self.taslak = self.metin
                self.sira += yon
                self._yaz(self.gecmis[self.sira] if self.sira < len(self.gecmis) else self.taslak)
                self.kapali = True
        elif tus == "kacis":
            self.kapali = True
        elif tus == "sil":
            if sol:
                self._yaz(sol[:-1] + sag, self.imlec - 1)
        elif tus == "ileri_sil":
            if sag:
                self._yaz(sol + sag[1:], self.imlec)
        elif tus in ("sol", "sag", "bas", "son"):
            hedef = {"sol": self.imlec - 1, "sag": self.imlec + 1, "bas": 0, "son": len(self.metin)}[tus]
            self.imlec = max(0, min(len(self.metin), hedef))
        elif tus == "satir_sil":
            self._yaz(sag, 0)
        elif tus == "kalani_sil":
            self._yaz(sol)
        elif tus == "sozcuk_sil":
            kalan = sol.rstrip()
            kalan = kalan[: kalan.rfind(" ") + 1]
            self._yaz(kalan + sag, len(kalan))
        elif len(tus) == 1 and tus.isprintable():
            self._yaz(sol + tus + sag, self.imlec + 1)
        return False


def _cizim(satir, liste, en):
    """(yazılacak metin, imlecin satırı, imlecin sütunu, son satır)."""
    govde = ISTEM + satir.metin
    parcalar = [govde]
    toplam = genislik(govde)
    govde_satiri = max(0, toplam - 1) // en
    konum = genislik(ISTEM + satir.metin[: satir.imlec])
    imlec_satiri, imlec_sutunu = divmod(konum, en)
    if imlec_sutunu == 0 and imlec_satiri > govde_satiri:
        parcalar.append("")
        govde_satiri += 1
    son = govde_satiri
    if liste:
        secili = satir.secili % len(liste)
        bas = max(0, min(secili - GORUNEN + 1, len(liste) - GORUNEN))
        ad_eni = min(28, max(genislik(o.ad) for o in liste) + 2)
        for sira, oneri in enumerate(liste[bas : bas + GORUNEN], bas):
            ad = sigdir(oneri.ad, ad_eni)
            ad += " " * (ad_eni - genislik(ad))
            aciklama = sigdir(oneri.aciklama, max(8, en - ad_eni - 6))
            if sira == secili:
                parcalar.append(f"  {boya('❯', 'pembe', 'kalin')} {boya(ad, 'kalin')} {aciklama}")
            else:
                parcalar.append(f"    {boya(ad, 'camgobegi')} {boya(aciklama, 'soluk')}")
            son += 1
    return "\r\n".join(parcalar), imlec_satiri, imlec_sutunu, son


def oku(oneriler, gecmis=()):
    """Bir satır okur. Ctrl-D EOFError, Ctrl-C KeyboardInterrupt."""
    satir = Satir(oneriler, gecmis)
    ustte = 0

    def ciz(liste):
        nonlocal ustte
        en = sutun()
        metin, imlec_satiri, imlec_sutunu, son = _cizim(satir, liste, en)
        yukari = f"\033[{ustte}A" if ustte else ""
        geri = f"\033[{son - imlec_satiri}A" if son > imlec_satiri else ""
        saga = f"\033[{imlec_sutunu}C" if imlec_sutunu else ""
        sys.stdout.write(f"{yukari}\r\033[J{metin}{geri}\r{saga}")
        sys.stdout.flush()
        ustte = imlec_satiri

    def bitir():
        satir.kapali, satir.imlec = True, len(satir.metin)
        ciz([])
        sys.stdout.write("\n")
        sys.stdout.flush()

    with satir_kipi() as fd:
        while True:
            ciz(satir.oneriler())
            tus = satir_tusu(fd)
            if tus == "bitti":
                if satir.metin:
                    continue
                bitir()
                raise EOFError
            if satir.bas(tus):
                bitir()
                return satir.metin
