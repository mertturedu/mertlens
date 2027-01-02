"""stable-diffusion.cpp (sd-cli): CPU, Vulkan, az bellekli ya da torch'suz ekran kartı."""

import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

import motor
import ortak
from motor.taban import Model

# adlar model klasörüne göredir; (yayın deposu, sd-cli seçeneği -> dosya)
AILELER = {
    "z-image-turbo": ("leejet/Z-Image-Turbo-GGUF", {
        "--diffusion-model": "z_image_turbo-Q8_0.gguf",
        "--vae": "split_files/vae/ae.safetensors",
        "--llm": "Qwen3-4B-Instruct-2507-Q8_0.gguf",
    }),
    "z-image": ("unsloth/Z-Image-GGUF", {
        "--diffusion-model": "z-image-Q8_0.gguf",
        "--vae": "../z-image-turbo/split_files/vae/ae.safetensors",
        "--llm": "../z-image-turbo/Qwen3-4B-Instruct-2507-Q8_0.gguf",
    }),
    "flux2-klein-4b": ("leejet/FLUX.2-klein-4B-GGUF", {
        "--diffusion-model": "flux-2-klein-4b-Q8_0.gguf",
        "--vae": "split_files/vae/flux2-vae.safetensors",
        "--llm": "Qwen3-4B-Q8_0.gguf",
    }),
}  # fmt: skip
VARSAYILAN_EK = "--offload-to-cpu"


def arac():
    """sd-cli yolu; bulunamazsa None."""
    ad = "sd-cli.exe" if os.name == "nt" else "sd-cli"
    yerel = ortak.MODELLER / "sdcpp" / "bin" / ad
    return os.environ.get("STUDYO_SD_CLI") or (str(yerel) if yerel.is_file() else shutil.which("sd-cli"))


def dosyalar(klasor):
    return {secenek: klasor / yol for secenek, yol in AILELER[klasor.name][1].items()}


def hazir(klasor):
    # normpath: "../" geçen yol, o aile klasörü henüz yokken Linux'ta çözülemez
    return arac() is not None and all(os.path.isfile(os.path.normpath(y)) for y in dosyalar(klasor).values())


def kunye(kip):
    return {"model": AILELER[motor.AILE[kip]][0]}


def yukle(kip, klasor):
    return SdCppModeli(motor.AILE[kip], klasor)


class SdCppModeli(Model):
    """sd-cli her karede ağırlıkları yeniden yükler."""

    def __init__(self, aile, klasor):
        super().__init__()
        self.aile = aile
        self.klasor = klasor

    def komut(self, cikti, *, seed, prompt, adim, genislik, yukseklik, kilavuz, referanslar, zemin, guc):
        komut = [arac()]
        for secenek, yol in dosyalar(self.klasor).items():
            komut += [secenek, os.path.normpath(yol)]
        cfg = kilavuz if self.aile == "z-image" and kilavuz is not None else 1.0
        komut += [
            "-p", prompt, "--cfg-scale", str(cfg), "--steps", str(adim),
            "-W", str(genislik), "-H", str(yukseklik), "-s", str(seed), "-o", str(cikti),
        ]  # fmt: skip
        if self.aile == "flux2-klein-4b":
            komut += ["--sampling-method", "euler"]
            for yol in referanslar:
                komut += ["-r", str(yol)]
        if zemin is not None:
            komut += ["-i", str(zemin), "--strength", str(guc)]
        return komut + shlex.split(os.environ.get("STUDYO_SD_EK", VARSAYILAN_EK), posix=os.name != "nt")

    def ciz(self, **secenekler):
        with tempfile.TemporaryDirectory() as gecici:
            cikti = Path(gecici) / "kare.png"
            sonuc = subprocess.run(
                self.komut(cikti, **secenekler), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", check=False,
            )  # fmt: skip
            if sonuc.returncode or not cikti.is_file():
                kuyruk = "\n".join(sonuc.stdout.strip().splitlines()[-15:])
                raise RuntimeError(f"sd-cli başarısız (çıkış {sonuc.returncode}):\n{kuyruk}")
            # yeniden kaydedilince sd-cli'nin PNG metinleri düşer, işaret Sonuc.save ile eklenir
            with Image.open(cikti) as resim:
                return resim.convert("RGB")
