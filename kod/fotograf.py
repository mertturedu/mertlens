"""Terminale sürüklenen fotoğraftan stüdyodaki kurgusal kişiyi bulur.

Dosya yalnız tanınmak için okunur, pikselleri hiçbir modele verilmez: yeni kare her zaman o kişinin stüdyoda
çizilmiş portresinden üretilir. Stüdyonun çizmediği bir fotoğraf tanınmaz.
"""

import json
import re
from pathlib import Path

from dil import t
import kurallar
import ortak
import platform_

_UZANTI = r"\.(?:png|jpe?g|webp|heic)"


def _yol_deseni(windows):
    """Sürüklenen dosya yolu: tırnaklı ya da kaçışlı; Windows'ta sürücü harfli ve ağ yolları da."""
    bas = r"(?:~|/|[A-Za-z]:[\\/]|\\\\)" if windows else r"(?:~|/)"
    ciplak = rf"(?:~|/)(?:\\.|[^\s\\'\"])*{_UZANTI}"
    if windows:
        ciplak = rf"(?:[A-Za-z]:[\\/]|\\\\|~\\)[^\s'\"]*{_UZANTI}|{ciplak}"
    onunde = r"(?<![\w/\\])" if windows else r"(?<![\w/])"
    return re.compile(
        rf"'({bas}[^']*?{_UZANTI})'"
        rf'|"({bas}[^"]*?{_UZANTI})"'
        rf"|{onunde}({ciplak})(?!\w)",
        re.IGNORECASE,
    )


_YOL = _yol_deseni(platform_.WINDOWS)


class FotografHatasi(Exception):
    pass


def ayikla(metin):
    """(fotoğraf yolu, yolsuz metin); metinde fotoğraf yoksa (None, metin)."""
    uyan = _YOL.search(metin)
    if uyan is None:
        return None, metin
    yol = uyan[1] or uyan[2]
    if not yol:
        # ters bölü yalnız Unix biçimli yolda kaçıştır; Windows yolunda ayraçtır
        yol = re.sub(r"\\(.)", r"\1", uyan[3]) if uyan[3].startswith(("/", "~/")) else uyan[3]
    kalan = " ".join(_YOL.sub(" ", metin).split())
    return Path(yol).expanduser(), kalan


def var_mi(metin):
    return _YOL.search(metin) is not None


def _kayitli_ozet(bilgi):
    try:
        return json.loads(bilgi.read_text(encoding="utf-8")).get("sha256")
    except (OSError, ValueError, AttributeError):
        return None


def kare_bul(yol, kisiler):
    """Dosyanın eşleştiği stüdyo karesi: kisiler/<kod> altındaki ham PNG."""
    if not yol.is_file():
        raise FotografHatasi(t("Fotoğraf bulunamadı: {yol}", yol=yol))
    ozet = ortak.sha256(yol)
    for klasor in sorted(kisiler.glob("*")):
        if not (klasor / "kisi.json").is_file():
            continue
        for bilgi in klasor.rglob("*.json"):
            if _kayitli_ozet(bilgi) == ozet:
                return klasor.name, bilgi.with_suffix(".png")
        for kopya in sorted(klasor.rglob("dogal/[0-9]*-t*.jpg")):
            ham = kopya.parent.parent / f"{kopya.stem}.png"
            if ham.is_file() and ortak.sha256(kopya) == ozet:
                return klasor.name, ham
    raise FotografHatasi(kurallar.GERCEK_FOTO_NEDENI)


def sahibi(yol, kisiler):
    return kare_bul(yol, kisiler)[0]
