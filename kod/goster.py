import base64
import os
import sys
from pathlib import Path

from dil import t
import platform_

GOMULU_UCBIRIMLER = ("iTerm.app", "WezTerm")


def tablolar(cikti):
    """En yeniden eskiye: (klasör adı, en yeni tablo ya da fotoğraf)."""
    bulunan = {}
    kaliplar = [f"{ust}/*/{alt}" for ust in ("kisiler", "tek") for alt in ("tablo.jpg", "dogal/tablo.jpg", "[0-9]*-t*.png", "dogal/[0-9]*-t*.jpg")]
    for kalip in kaliplar:
        for yol in cikti.glob(kalip):
            ad = yol.parent.parent.name if yol.parent.name == "dogal" else yol.parent.name
            if ad not in bulunan or yol.stat().st_mtime > bulunan[ad].stat().st_mtime:
                bulunan[ad] = yol
    return sorted(bulunan.items(), key=lambda o: o[1].stat().st_mtime, reverse=True)


def resmi_goster(yol, akis=None):
    """Uçbirim destekliyorsa içinde, değilse sistemin görüntüleyicisinde (Mac'te Önizleme) açar."""
    akis = akis or sys.stdout
    yol = Path(yol)
    if akis.isatty() and os.environ.get("TERM_PROGRAM") in GOMULU_UCBIRIMLER:
        veri = base64.b64encode(yol.read_bytes()).decode()
        akis.write(f"\033]1337;File=inline=1;width=80%;preserveAspectRatio=1:{veri}\a\n")
        akis.flush()
    else:
        if not platform_.ac(yol, "Preview"):
            akis.write(t("  Görsel: {yol}", yol=yol) + "\n")
