"""Duruş adı -> isteme eklenen ayrıntı: gövde, eller, ayaklar, bakış. Eşya adı genel tutulur, kullanıcınınki ezilmesin."""

import re

import poz
from kurallar import sade
from kurallar import (
    TARIF_TAM_BOY as TAM_BOY,
    TARIF_TARIF as TARIF,
    TARIF_YAKIN_ISTEK as _YAKIN_ISTEK,
    TARIF_INIS as _INIS,
    TARIF_KONULAR as _KONULAR,
)


def ekle(eylem_ingilizce, istek_turkce, kac_kisi=1, ad=None):
    """(eylem, kadraj); kullanıcının eylemi başta ve aynen kalır, kadraj gerekmiyorsa boştur."""
    eylem = (eylem_ingilizce or "").strip().rstrip(".,;")
    if kac_kisi > 1:
        return eylem, ""
    ad = ad or poz.istekten_poz(istek_turkce or "", 1)
    if ad is None:
        return eylem, ""
    kadraj = TAM_BOY if ad in poz.BOYDAN and not _YAKIN_ISTEK.search(sade(istek_turkce or "")) else ""
    ayrinti = TARIF.get(ad)
    if ad == "merdivende" and _INIS.search(f"{sade(istek_turkce or '')} {eylem.lower()}"):
        ayrinti = None
    if not ayrinti or ayrinti in eylem:
        return eylem, kadraj
    parcalar = ayrinti.split(", ")
    for soz, parca in _KONULAR:
        if soz.search(eylem.lower()):
            parcalar = [p for p in parcalar if not parca.search(p)]
    return ", ".join(p for p in (eylem or poz.INGILIZCE[ad], *parcalar) if p), kadraj
