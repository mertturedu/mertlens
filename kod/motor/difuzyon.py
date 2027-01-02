"""NVIDIA (CUDA) ve AMD (ROCm): diffusers + gerekirse bitsandbytes nicemlemesi."""

import importlib.metadata
import json
import os
import sys

from PIL import Image

import motor
from motor.taban import Model

# (en az GiB, kip) büyükten küçüğe. Z-Image büyük çizildiği için daha geniş pay ister.
BELLEK_KIPLERI = {
    "z-image-turbo": ((30, "tam"), (19, "bf16"), (11, "int8"), (0, "nf4")),
    "z-image": ((30, "tam"), (19, "bf16"), (11, "int8"), (0, "nf4")),
    "flux2-klein-4b": ((22, "tam"), (13.5, "bf16"), (9.5, "int8"), (0, "nf4")),
}
DEPOLAR = {
    "z-image-turbo": "Tongyi-MAI/Z-Image-Turbo",
    "z-image": "Tongyi-MAI/Z-Image",
    "flux2-klein-4b": "black-forest-labs/FLUX.2-klein-4B",
}
BELLEK_ADLARI = ("tam", "bf16", "int8", "nf4")


def bellek_kipi(aile):
    secilen = os.environ.get("STUDYO_BELLEK")
    if secilen:
        if secilen not in BELLEK_ADLARI:
            sys.exit(f"STUDYO_BELLEK geçersiz: {secilen} ({', '.join(BELLEK_ADLARI)})")
        return secilen
    toplam = motor.vram_gb()
    return next(kip for esik, kip in BELLEK_KIPLERI[aile] if toplam >= esik)


def hazir(klasor):
    try:
        for bolum in ("transformer", "text_encoder", "vae"):
            dizinler = list((klasor / bolum).glob("*.safetensors.index.json"))
            if dizinler:
                parcalar = set(json.loads(dizinler[0].read_text())["weight_map"].values())
                if not all((klasor / bolum / p).is_file() for p in parcalar):
                    return False
            elif not list((klasor / bolum).glob("*.safetensors")):
                return False
    except (OSError, ValueError, KeyError):
        return False
    return (klasor / "model_index.json").is_file() and (klasor / "tokenizer" / "tokenizer_config.json").is_file()


def kunye(kip):
    aile = motor.AILE[kip]
    return {"model": DEPOLAR[aile], "bellek_kipi": bellek_kipi(aile), "motor_surumu": importlib.metadata.version("diffusers")}


def yukle(kip, klasor):
    return DifuzyonModeli(motor.AILE[kip], klasor)


def _nicemleme(bellek):
    if bellek not in ("int8", "nf4"):
        return {}
    import torch
    from diffusers.quantizers import PipelineQuantizationConfig

    if bellek == "int8":
        arka, ayar = "bitsandbytes_8bit", {"load_in_8bit": True}
    else:
        arka = "bitsandbytes_4bit"
        ayar = {"load_in_4bit": True, "bnb_4bit_quant_type": "nf4", "bnb_4bit_compute_dtype": torch.bfloat16}
    return {
        "quantization_config": PipelineQuantizationConfig(
            quant_backend=arka, quant_kwargs=ayar, components_to_quantize=["transformer", "text_encoder"]
        )
    }


class DifuzyonModeli(Model):
    def __init__(self, aile, klasor):
        super().__init__()
        import diffusers
        import torch

        self.aile = aile
        self.bellek = bellek_kipi(aile)
        sinif = diffusers.Flux2KleinPipeline if aile == "flux2-klein-4b" else diffusers.ZImagePipeline
        self.boru = self._yerlestir(
            sinif.from_pretrained(str(klasor), dtype=torch.bfloat16, local_files_only=True, **_nicemleme(self.bellek))
        )
        self.img2img = None

    def _yerlestir(self, boru):
        if self.bellek == "tam":
            boru.to("cuda")
        else:
            boru.enable_model_cpu_offload()
        if self.bellek == "nf4" and hasattr(boru.vae, "enable_tiling"):
            boru.vae.enable_tiling()
        boru.set_progress_bar_config(disable=True)
        return boru

    def ciz(self, *, seed, prompt, adim, genislik, yukseklik, kilavuz, referanslar, zemin, guc):
        import torch

        def adim_bitti(boru, sira, t, kw):
            toplam = range(boru.num_timesteps)
            for izleyici in self.izleyiciler:
                izleyici.call_in_loop(t, seed, prompt, None, None, toplam)
            return kw

        secenekler = {
            "prompt": prompt,
            "num_inference_steps": adim,
            "width": genislik,
            "height": yukseklik,
            # tohum CPU'da: ekran kartı değişse de aynı başlangıç gürültüsü
            "generator": torch.Generator("cpu").manual_seed(seed),
            "callback_on_step_end": adim_bitti,
        }
        boru = self.boru
        if self.aile == "flux2-klein-4b":
            # damıtılmış klein kılavuz kullanmaz
            secenekler["guidance_scale"] = 1.0
            if referanslar:
                secenekler["image"] = [_ac(yol) for yol in referanslar]
        else:
            secenekler["guidance_scale"] = kilavuz if self.aile == "z-image" and kilavuz is not None else 0.0
            if zemin is not None:
                boru = self._img2img()
                secenekler["image"] = _ac(zemin).resize((genislik, yukseklik), Image.Resampling.LANCZOS)
                secenekler["strength"] = guc
        with torch.inference_mode():
            return boru(**secenekler).images[0]

    def _img2img(self):
        if self.img2img is None:
            import diffusers

            self.img2img = self._yerlestir(diffusers.ZImageImg2ImgPipeline.from_pipe(self.boru))
        return self.img2img


def _ac(yol):
    with Image.open(yol) as resim:
        return resim.convert("RGB")
