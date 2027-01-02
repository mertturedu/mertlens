"""Her kareye başka bir telefonun görünümü: yumuşaklık, pozlama, renk, sıkıştırma. Gürültü ve sahte üstveri eklemez.

Dayanak: arastirma/tur6-gorunum/03."""

import zlib

import cv2
import numpy as np
from PIL import Image
from kurallar import (
    KAMERA_PROFILLER as PROFILLER,
    KAMERA_AGIRLIK as AGIRLIK,
    KAMERA_MERKEZ_KAYMASI,
    KAMERA_EN_COK_EGIM,
    KAMERA_HALE_ESIGI,
    KAMERA_HALE_YARICAPLARI,
    KAMERA_HALE_PAYLARI,
    KAMERA_SIS,
    KAMERA_SICAK_SAHNE_ORANI,
    KAMERA_SICAK_SAHNEDE_SOGUTMA,
    KAMERA_YUZ_KORUMA,
    KAMERA_YUZ_MASKESI,
    KAMERA_GOLGE_GURULTU_GUCU,
    KAMERA_RENK_YAYILMASI,
    KAMERA_KESKIN_YARICAP,
    KAMERA_KESKIN_ESIK,
    KAMERA_KESKIN_SINIR,
    KAMERA_DIZ,
    KAMERA_YUZ_BEYAZI,
    KAMERA_GURULTU_ESIKLERI,
    KAMERA_DETAY_YARICAPLARI,
    KAMERA_GOLGE_SINIRI,
    KAMERA_GURULTU_YARICAPLARI,
    KAMERA_VINYET_KAYMA_BOLENI,
    KAMERA_VINYET_TAVANI,
    KAMERA_VINYET_YAYILMASI,
)


def secilen(profil, tohum):
    rng = np.random.default_rng([tohum, zlib.crc32(profil.encode())])
    p = {k: float(rng.uniform(*v)) for k, v in PROFILLER[profil].items()}
    kayma = KAMERA_MERKEZ_KAYMASI
    p.update(aci=float(rng.uniform(0, np.pi)), cx=float(rng.uniform(-kayma, kayma)), cy=float(rng.uniform(-kayma, kayma)),
             egim=float(rng.uniform(0, KAMERA_EN_COK_EGIM)), egim_aci=float(rng.uniform(0, 2 * np.pi)))
    return p


def _lineer(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def _srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055).astype(np.float32)


def _bulanik(a, s):
    return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT) if s > 0.05 else a


def _lens(a, p, olcu):
    h, w = a.shape[:2]
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    nx, ny = (xx - w / 2) / (w / 2) - p["cx"], (yy - h / 2) / (h / 2) - p["cy"]
    r2 = np.clip((nx ** 2 + ny ** 2) / 2, 0, 1)
    s = p["lens"] + (p["kose"] - p["lens"]) * r2
    s += p["egim"] * np.clip(nx * np.cos(p["egim_aci"]) + ny * np.sin(p["egim_aci"]), 0, 1)
    s *= olcu
    basamak = np.arange(0, float(s.max()) + 0.4, 0.4, dtype=np.float32)
    cikti = np.zeros_like(a)
    for i, b in enumerate(basamak):
        agirlik = np.clip(1 - np.abs(s - b) / 0.4, 0, 1)
        if agirlik.max() > 0:
            cikti += _bulanik(a, float(b)) * agirlik[..., None]
    return cikti


def _hareket(a, uzunluk, aci):
    if uzunluk < 0.4:
        return a
    n = int(np.ceil(uzunluk)) // 2 * 2 + 3
    k = np.zeros((n, n), np.float32)
    c = n // 2
    for t in np.linspace(-uzunluk / 2, uzunluk / 2, 64):
        x, y = c + t * np.cos(aci), c + t * np.sin(aci)
        x0, y0 = int(np.floor(x)), int(np.floor(y))
        fx, fy = x - x0, y - y0
        for dx, dy, g in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            k[y0 + dy, x0 + dx] += g
    return cv2.filter2D(a, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)


def _kilavuzlu(y, r, eps):
    kutu = lambda v: cv2.blur(v, (2 * r + 1, 2 * r + 1), borderType=cv2.BORDER_REFLECT)
    m, mm = kutu(y), kutu(y * y)
    a = (mm - m * m) / (mm - m * m + eps)
    b = m - a * m
    return kutu(a) * y + kutu(b)


def _yuz_maskesi(boyut, yuzler):
    h, w = boyut
    m = np.zeros((h, w), np.float32)
    for x, y, fw, fh in yuzler or []:
        eksen = (int(fw * KAMERA_YUZ_MASKESI[0]), int(fh * KAMERA_YUZ_MASKESI[1]))
        cv2.ellipse(m, (int(x + fw / 2), int(y + fh / 2)), eksen, 0, 0, 360, 1.0, -1)
    return _bulanik(m, 9)


def bitir(resim, profil, tohum, yuzler=None, guc=1.0):
    """Sıkıştırma kalitesi sonucun info["kalite"] alanındadır."""
    p = secilen(profil, tohum)
    for ad in ("lens", "kose", "egim", "hareket", "ince", "orta"):
        p[ad] *= guc
    a = np.asarray(resim.convert("RGB"), np.float32) / 255
    h, w = a.shape[:2]
    olcu = max(h, w) / 1024

    d = _lineer(a)
    d = _lens(d, p, olcu)
    d = _hareket(d, p["hareket"] * olcu, p["aci"])
    if p["sis"] > 0.003:
        isikli = np.clip(d - KAMERA_HALE_ESIGI, 0, None)
        (dar, genis), (dar_pay, genis_pay), (karartma, guc_hale, sut) = KAMERA_HALE_YARICAPLARI, KAMERA_HALE_PAYLARI, KAMERA_SIS
        hale = _bulanik(isikli, dar * olcu) * dar_pay + _bulanik(isikli, genis * olcu) * genis_pay
        d = d * (1 - p["sis"] * karartma) + hale * p["sis"] * guc_hale + d.mean((0, 1)) * p["sis"] * sut
    d *= 2 ** p["ev"]
    sicak = p["sicak"] if a[..., 0].mean() < KAMERA_SICAK_SAHNE_ORANI * a[..., 2].mean() else min(p["sicak"], KAMERA_SICAK_SAHNEDE_SOGUTMA)
    d *= np.array([1 + sicak, 1.0, 1 - sicak], np.float32)
    if p["vinyet"] > 0.005:
        yy, xx = np.mgrid[:h, :w].astype(np.float32)
        r2 = ((xx / w - 0.5 - p["cx"] / KAMERA_VINYET_KAYMA_BOLENI) ** 2 + (yy / h - 0.5 - p["cy"] / KAMERA_VINYET_KAYMA_BOLENI) ** 2) * KAMERA_VINYET_YAYILMASI
        d *= (1 - p["vinyet"] * np.clip(r2, 0, KAMERA_VINYET_TAVANI))[..., None]
    a = _srgb(d)

    ycc = cv2.cvtColor(a, cv2.COLOR_RGB2YCrCb)
    y, cr, cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    yuz = _yuz_maskesi((h, w), yuzler)
    koru = 1 - KAMERA_YUZ_KORUMA * yuz
    if p["nr"] > 0.01:
        duz = _kilavuzlu(y, max(2, int(KAMERA_GURULTU_YARICAPLARI[0] * olcu)), (KAMERA_GURULTU_ESIKLERI[0] / 255) ** 2)
        y = y + (duz - y) * p["nr"] * koru
        duz_genis = _kilavuzlu(y, max(3, int(KAMERA_GURULTU_YARICAPLARI[1] * olcu)), (KAMERA_GURULTU_ESIKLERI[1] / 255) ** 2)
        y = y + (duz_genis - y) * p["nr"] * KAMERA_GOLGE_GURULTU_GUCU * np.clip(1 - KAMERA_GOLGE_SINIRI * y, 0, 1) * koru
    g1, g5 = (_bulanik(y, yaricap * olcu) for yaricap in KAMERA_DETAY_YARICAPLARI)
    y = y - p["ince"] * koru * (y - g1) - p["orta"] * (g1 - g5)
    cr, cb = _bulanik(cr, p["renk"] * olcu * KAMERA_RENK_YAYILMASI), _bulanik(cb, p["renk"] * olcu * KAMERA_RENK_YAYILMASI)
    if p["keskin"] > 0.01:
        fark = y - _bulanik(y, KAMERA_KESKIN_YARICAP * olcu)
        fark = np.sign(fark) * np.clip(np.abs(fark) - KAMERA_KESKIN_ESIK / 255, 0, KAMERA_KESKIN_SINIR / 255)
        y = y + p["keskin"] * fark
    ycc = np.dstack([y, 0.5 + (cr - 0.5) * p["doygun"], 0.5 + (cb - 0.5) * p["doygun"]]).astype(np.float32)
    a = np.clip(cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB), 0, 1)

    x = np.linspace(0, 1, 1024)

    def egri(beyaz):
        diz, ust = KAMERA_DIZ, beyaz / 255
        e = x ** p["gama"]
        e = np.where(e <= diz, e, diz + (e - diz) * (1 - diz) / max(ust - diz, 0.02))
        return p["siyah"] / 255 + np.clip(e, 0, 1) * (1 - p["siyah"] / 255)

    genel = np.interp(a, x, egri(p["beyaz"])).astype(np.float32)
    yuzde = np.interp(a, x, egri(255 - (255 - p["beyaz"]) * KAMERA_YUZ_BEYAZI)).astype(np.float32)
    a = genel + (yuzde - genel) * yuz[..., None]

    cikti = Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))
    if p["olcek"] < 0.995:
        cikti = cikti.resize((round(w * p["olcek"]), round(h * p["olcek"])), Image.Resampling.LANCZOS)
    cikti.info["kalite"] = int(round(p["kalite"]))
    return cikti


def profil_sec(mekan, anahtar, flas=False):
    """mekan: dis, ic, gece, selfie. Flaş görünümü yalnız istem flaşla kurulduysa."""
    if flas:
        return "flas"
    paylar = AGIRLIK[mekan]
    sayi = zlib.crc32(f"{anahtar}|cihaz".encode()) % sum(paylar.values())
    for ad, pay in paylar.items():
        sayi -= pay
        if sayi < 0:
            return ad
