"""Her kareye başka bir telefonun görünümü: yumuşaklık, pozlama, renk, sıkıştırma. Gürültü ve sahte üstveri eklemez.

Dayanak: arastirma/tur6-gorunum/03."""

import zlib

import cv2
import numpy as np
from PIL import Image

PROFILLER = {
    "yeni_gunduz": dict(lens=(0.0, 0.3), kose=(0.0, 0.4), sis=(0.0, 0.01), ince=(0.0, 0.10), orta=(0.0, 0.08),
                        nr=(0.0, 0.0), renk=(0.6, 1.0), hareket=(0.0, 0.0), ev=(-0.05, 0.12), beyaz=(238, 250),
                        siyah=(0, 2), gama=(0.98, 1.03), doygun=(1.0, 1.07), sicak=(-0.015, 0.02), vinyet=(0.0, 0.08),
                        keskin=(0.0, 0.25), kalite=(86, 93), olcek=(1.0, 1.0)),
    "eski_orta": dict(lens=(0.35, 0.75), kose=(0.45, 0.95), sis=(0.01, 0.03), ince=(0.10, 0.22), orta=(0.05, 0.15),
                      nr=(0.3, 0.55), renk=(1.5, 2.5), hareket=(0.0, 0.8), ev=(0.0, 0.25), beyaz=(230, 242),
                      siyah=(1, 6), gama=(0.95, 1.05), doygun=(0.9, 1.12), sicak=(-0.04, 0.04), vinyet=(0.08, 0.2),
                      keskin=(0.2, 0.45), kalite=(74, 84), olcek=(0.86, 0.94)),
    "on_kamera": dict(lens=(0.3, 0.7), kose=(0.4, 0.85), sis=(0.01, 0.045), ince=(0.10, 0.25), orta=(0.05, 0.14),
                      nr=(0.2, 0.4), renk=(1.0, 2.0), hareket=(0.0, 0.7), ev=(0.0, 0.2), beyaz=(232, 244),
                      siyah=(0, 4), gama=(0.95, 1.0), doygun=(0.92, 1.02), sicak=(-0.02, 0.035), vinyet=(0.05, 0.14),
                      keskin=(0.2, 0.45), kalite=(80, 90), olcek=(1.0, 1.0)),
    "az_isik": dict(lens=(0.3, 0.65), kose=(0.4, 0.8), sis=(0.01, 0.035), ince=(0.20, 0.35), orta=(0.03, 0.10),
                    nr=(0.4, 0.6), renk=(2.0, 3.0), hareket=(0.0, 1.2), ev=(-0.1, 0.1), beyaz=(236, 248),
                    siyah=(0, 4), gama=(0.94, 1.0), doygun=(0.86, 0.98), sicak=(0.02, 0.07), vinyet=(0.06, 0.16),
                    keskin=(0.15, 0.4), kalite=(78, 88), olcek=(1.0, 1.0)),
    "flas": dict(lens=(0.2, 0.45), kose=(0.4, 0.8), sis=(0.01, 0.03), ince=(0.05, 0.15), orta=(0.0, 0.05),
                 nr=(0.15, 0.3), renk=(1.0, 2.0), hareket=(0.0, 0.0), ev=(0.05, 0.2), beyaz=(228, 240),
                 siyah=(0, 2), gama=(1.04, 1.12), doygun=(0.95, 1.05), sicak=(-0.03, 0.01), vinyet=(0.22, 0.38),
                 keskin=(0.2, 0.45), kalite=(80, 88), olcek=(1.0, 1.0)),
    "mesaj": dict(lens=(0.25, 0.6), kose=(0.35, 0.75), sis=(0.0, 0.03), ince=(0.10, 0.20), orta=(0.0, 0.08),
                  nr=(0.15, 0.3), renk=(1.5, 2.5), hareket=(0.0, 0.5), ev=(-0.05, 0.12), beyaz=(236, 248),
                  siyah=(0, 5), gama=(0.97, 1.03), doygun=(0.94, 1.08), sicak=(-0.025, 0.03), vinyet=(0.0, 0.1),
                  keskin=(0.2, 0.45), kalite=(62, 74), olcek=(0.78, 0.9)),
    "kacik": dict(lens=(0.5, 0.85), kose=(0.6, 0.95), sis=(0.0, 0.02), ince=(0.05, 0.15), orta=(0.0, 0.05),
                  nr=(0.1, 0.3), renk=(1.0, 2.0), hareket=(1.6, 3.0), ev=(-0.05, 0.12), beyaz=(236, 248),
                  siyah=(0, 5), gama=(0.97, 1.03), doygun=(0.95, 1.05), sicak=(-0.02, 0.03), vinyet=(0.04, 0.12),
                  keskin=(0.0, 0.2), kalite=(80, 88), olcek=(1.0, 1.0)),
}


def secilen(profil, tohum):
    rng = np.random.default_rng([tohum, zlib.crc32(profil.encode())])
    p = {k: float(rng.uniform(*v)) for k, v in PROFILLER[profil].items()}
    p.update(aci=float(rng.uniform(0, np.pi)), cx=float(rng.uniform(-0.2, 0.2)), cy=float(rng.uniform(-0.2, 0.2)),
             egim=float(rng.uniform(0, 0.35)), egim_aci=float(rng.uniform(0, 2 * np.pi)))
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
        cv2.ellipse(m, (int(x + fw / 2), int(y + fh / 2)), (int(fw * 0.65), int(fh * 0.7)), 0, 0, 360, 1.0, -1)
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
        isikli = np.clip(d - 0.35, 0, None)
        hale = _bulanik(isikli, 18 * olcu) * 0.7 + _bulanik(isikli, 70 * olcu) * 0.3
        d = d * (1 - p["sis"] * 0.25) + hale * p["sis"] * 2.0 + d.mean((0, 1)) * p["sis"] * 0.12
    d *= 2 ** p["ev"]
    sicak = p["sicak"] if a[..., 0].mean() < 1.3 * a[..., 2].mean() else min(p["sicak"], -0.01)
    d *= np.array([1 + sicak, 1.0, 1 - sicak], np.float32)
    if p["vinyet"] > 0.005:
        yy, xx = np.mgrid[:h, :w].astype(np.float32)
        r2 = ((xx / w - 0.5 - p["cx"] / 8) ** 2 + (yy / h - 0.5 - p["cy"] / 8) ** 2) * 2
        d *= (1 - p["vinyet"] * np.clip(r2, 0, 1.2))[..., None]
    a = _srgb(d)

    ycc = cv2.cvtColor(a, cv2.COLOR_RGB2YCrCb)
    y, cr, cb = ycc[..., 0], ycc[..., 1], ycc[..., 2]
    yuz = _yuz_maskesi((h, w), yuzler)
    koru = 1 - 0.55 * yuz
    if p["nr"] > 0.01:
        duz = _kilavuzlu(y, max(2, int(3 * olcu)), (7 / 255) ** 2)
        y = y + (duz - y) * p["nr"] * koru
        duz_genis = _kilavuzlu(y, max(3, int(6 * olcu)), (5 / 255) ** 2)
        y = y + (duz_genis - y) * p["nr"] * 0.5 * np.clip(1 - 2.2 * y, 0, 1) * koru
    g1, g5 = _bulanik(y, 1.0 * olcu), _bulanik(y, 5.0 * olcu)
    y = y - p["ince"] * koru * (y - g1) - p["orta"] * (g1 - g5)
    cr, cb = _bulanik(cr, p["renk"] * olcu * 0.8), _bulanik(cb, p["renk"] * olcu * 0.8)
    if p["keskin"] > 0.01:
        fark = y - _bulanik(y, 1.3 * olcu)
        fark = np.sign(fark) * np.clip(np.abs(fark) - 1.5 / 255, 0, 14 / 255)
        y = y + p["keskin"] * fark
    ycc = np.dstack([y, 0.5 + (cr - 0.5) * p["doygun"], 0.5 + (cb - 0.5) * p["doygun"]]).astype(np.float32)
    a = np.clip(cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB), 0, 1)

    x = np.linspace(0, 1, 1024)

    def egri(beyaz):
        diz, ust = 0.76, beyaz / 255
        e = x ** p["gama"]
        e = np.where(e <= diz, e, diz + (e - diz) * (1 - diz) / max(ust - diz, 0.02))
        return p["siyah"] / 255 + np.clip(e, 0, 1) * (1 - p["siyah"] / 255)

    genel = np.interp(a, x, egri(p["beyaz"])).astype(np.float32)
    yuzde = np.interp(a, x, egri(255 - (255 - p["beyaz"]) * 0.3)).astype(np.float32)
    a = genel + (yuzde - genel) * yuz[..., None]

    cikti = Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))
    if p["olcek"] < 0.995:
        cikti = cikti.resize((round(w * p["olcek"]), round(h * p["olcek"])), Image.Resampling.LANCZOS)
    cikti.info["kalite"] = int(round(p["kalite"]))
    return cikti


AGIRLIK = {
    "dis": {"yeni_gunduz": 50, "eski_orta": 22, "mesaj": 20, "kacik": 8},
    "ic": {"yeni_gunduz": 35, "eski_orta": 25, "az_isik": 15, "mesaj": 18, "kacik": 7},
    "gece": {"az_isik": 55, "eski_orta": 10, "mesaj": 25, "kacik": 10},
    "selfie": {"on_kamera": 75, "mesaj": 17, "kacik": 8},
}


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
