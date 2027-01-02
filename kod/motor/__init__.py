"""Çizim motorunu platforma göre seçer: Apple'da mflux (uret.py içinde), ekran kartında diffusers, kalanında sd.cpp.

torch ve diffusers yalnız gerektiğinde içe aktarılır.
"""

import importlib.util
import os
import platform
import sys
from functools import lru_cache

import ortak

MOTORLAR = ("mflux", "diffusers", "sdcpp")
AILE = {"portre": "z-image-turbo", "temel": "z-image", "sahne": "flux2-klein-4b", "yuz": "flux2-klein-4b"}
ASGARI_VRAM_GB = 7.5


@lru_cache
def ad():
    secilen = os.environ.get("STUDYO_MOTOR")
    if secilen:
        if secilen not in MOTORLAR:
            sys.exit(f"STUDYO_MOTOR geçersiz: {secilen} ({', '.join(MOTORLAR)})")
        return secilen
    if sys.platform == "darwin" and platform.machine() == "arm64":
        return "mflux"
    return "diffusers" if _diffusers_uygun() else "sdcpp"


def _diffusers_uygun():
    """ROCm derlemesi de torch.cuda arayüzünü kullanır."""
    try:
        import torch
    except (ImportError, OSError):
        return False
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():
        return False
    return vram_gb() >= ASGARI_VRAM_GB and importlib.util.find_spec("diffusers") is not None


def vram_gb():
    import torch

    return torch.cuda.get_device_properties(0).total_memory / 2**30


def _arka():
    secilen = ad()
    if secilen == "diffusers":
        from motor import difuzyon

        return difuzyon
    if secilen == "sdcpp":
        from motor import sdcpp

        return sdcpp
    raise RuntimeError("mflux yolu uret.py içindedir")


def klasor(kip):
    return ortak.MODELLER / ad() / AILE[kip]


def hazir(yol):
    return _arka().hazir(yol)


def surum(yol):
    """İndirilen çizim modelinin depo sürümü; kayıt yoksa None."""
    # sd.cpp klasöründe üç ayrı deponun kaydı durur
    desen = f"{_arka().dosyalar(yol)['--diffusion-model'].name}.metadata" if ad() == "sdcpp" else "**/*.metadata"
    for bilgi in sorted(yol.glob(f".cache/huggingface/download/{desen}")):
        return bilgi.read_text().split("\n", 1)[0].strip()
    return None


def yukle(kip):
    return _arka().yukle(kip, klasor(kip))


def kunye(kip):
    """Görselin json kaydında mflux adlarının yerine geçen alanlar."""
    if ad() == "mflux":
        return {}
    return {"motor": ad(), **_arka().kunye(kip)}


def hazirla():
    if ad() == "mflux":
        import mlx.core as mx

        mx.set_cache_limit(1000**3)


def bellek_bosalt():
    if ad() == "mflux":
        import mlx.core as mx

        mx.clear_cache()
    elif ad() == "diffusers":
        import gc

        import torch

        gc.collect()
        torch.cuda.empty_cache()
