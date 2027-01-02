"""Duruş adı -> isteme eklenen ayrıntı: gövde, eller, ayaklar, bakış. Eşya adı genel tutulur, kullanıcınınki ezilmesin."""

import re

import poz
from kurallar import sade

TAM_BOY = "full length, the whole body and both feet in the picture"

# yalnız kısa etiketten gözle daha iyi çıkan duruşlar; ölçüm arastirma/tur10-set/02-durus.md
TARIF = {
    "ayakta": "standing at ease with both feet flat on the ground a hip's width apart, one shoulder a little lower, both arms hanging loosely with relaxed half-open fingers",
    "oturan": "sitting on the seat with hips well back, knees bent and apart by a hand's width, both feet flat on the ground, one forearm resting on a thigh and the other hand in the lap",
    "yuruyen": "caught mid-stride, one foot forward on its heel and the other pushing off behind, arms swinging opposite to the legs, eyes on the way ahead",
    "merdivende": "halfway up and still climbing, the back toward the camera and the steps rising ahead, one knee bent with that foot on the higher step, looking back over one shoulder into the lens",
}

_YAKIN_ISTEK = re.compile(r"\b(?:yakin (?:cekim|plan)|yakindan|belden|bel (?:plan|cekim|hizasindan)|yarim boy|portre|vesikalik|selfie|selfi\b|ozcekim)")
# kütüphane iniş sözünü de "merdivende" sayıyor; tarif yalnız çıkışı anlatıyor
_INIS = re.compile(r"\bmerdiven\w* (?:\w+ )?in(?!san)|\bdown\b|\bdescend")
# kullanıcı bunlardan birini söylediyse tarifin aynı konudaki parçaları düşer
_KONULAR = tuple(
    (re.compile(soz), re.compile(parca))
    for soz, parca in (
        (r"\b(?:look\w*|eyes?|gaz\w*|glanc\w*|star\w*)\b", r"\beyes\b|\blens\b|\b(?:head|face) turned\b"),
        (r"\b(?:hands?|arms?|hold\w*|carry\w*|wav\w*|point\w*)\b", r"\bhands?\b|\barms?\b|\bforearms?\b"),
    )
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
