import contextlib
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import kurallar
import motor
import ortak
from motor import difuzyon, sdcpp
from motor.taban import Model


def modul(ad, **ozellikler):
    yeni = types.ModuleType(ad)
    yeni.__dict__.update(ozellikler)
    return yeni


def sahte_torch(cuda=True, bf16=True, gib=24):
    cihaz = types.SimpleNamespace(total_memory=int(gib * 2**30))

    class Uretec:
        def __init__(self, yer):
            self.yer = yer

        def manual_seed(self, tohum):
            self.tohum = tohum
            return self

    bos = mock.Mock()
    return modul(
        "torch",
        bfloat16="bf16",
        Generator=Uretec,
        inference_mode=contextlib.nullcontext,
        cuda=types.SimpleNamespace(
            is_available=lambda: cuda, is_bf16_supported=lambda: bf16,
            get_device_properties=lambda no: cihaz, empty_cache=bos,
        ),
    )  # fmt: skip


class SahteBoru:
    kurulanlar = []
    num_timesteps = 3

    def __init__(self, yol=None, **ek):
        self.yol, self.ek, self.cagrilar, self.yer = yol, ek, [], []
        self.vae = types.SimpleNamespace(enable_tiling=lambda: self.yer.append("doseme"))
        self.kurulanlar.append(self)

    @classmethod
    def from_pretrained(cls, yol, **ek):
        return cls(yol, **ek)

    @classmethod
    def from_pipe(cls, diger):
        return cls(diger.yol)

    def to(self, yer):
        self.yer.append(yer)

    def enable_model_cpu_offload(self):
        self.yer.append("offload")

    def set_progress_bar_config(self, **ek):
        pass

    def __call__(self, **secenekler):
        self.cagrilar.append(secenekler)
        for sira in range(self.num_timesteps):
            secenekler["callback_on_step_end"](self, sira, sira, {})
        return types.SimpleNamespace(images=[Image.new("RGB", (secenekler["width"], secenekler["height"]))])


class ZImagePipeline(SahteBoru):
    pass


class ZImageImg2ImgPipeline(SahteBoru):
    pass


class Flux2KleinPipeline(SahteBoru):
    pass


def sahte_diffusers(**torch_ayari):
    ayar = modul("diffusers.quantizers", PipelineQuantizationConfig=lambda **k: k)
    return mock.patch.dict(sys.modules, {
        "torch": sahte_torch(**torch_ayari),
        "diffusers": modul(
            "diffusers", ZImagePipeline=ZImagePipeline, ZImageImg2ImgPipeline=ZImageImg2ImgPipeline,
            Flux2KleinPipeline=Flux2KleinPipeline,
        ),
        "diffusers.quantizers": ayar,
    })  # fmt: skip


class MotorTesti(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.dizin = Path(gecici.name).resolve()
        temiz = {k: v for k, v in os.environ.items() if not k.startswith("STUDYO_")}
        for yama in (mock.patch.dict(os.environ, temiz, clear=True), mock.patch.object(ortak, "MODELLER", self.dizin)):
            yama.start()
            self.addCleanup(yama.stop)
        motor.ad.cache_clear()
        self.addCleanup(motor.ad.cache_clear)
        SahteBoru.kurulanlar.clear()

    def platform(self, sistem, makine="x86_64"):
        for yama in (mock.patch.object(sys, "platform", sistem), mock.patch("platform.machine", return_value=makine)):
            yama.start()
            self.addCleanup(yama.stop)
        motor.ad.cache_clear()

    def secilen(self, diffusers_var=True, **torch_ayari):
        motor.ad.cache_clear()
        with mock.patch.dict(sys.modules, {"torch": sahte_torch(**torch_ayari)}), mock.patch(
            "importlib.util.find_spec", return_value=object() if diffusers_var else None
        ):
            return motor.ad()


class SecimTesti(MotorTesti):
    def test_apple_torch_ice_aktarmadan_mflux(self):
        self.platform("darwin", "arm64")
        with mock.patch.dict(sys.modules, {"torch": None}):
            self.assertEqual(motor.ad(), "mflux")
            self.assertEqual(motor.kunye("portre"), {})

    def test_ekran_karti(self):
        for sistem in ("linux", "win32"):
            self.platform(sistem)
            self.assertEqual(self.secilen(), "diffusers")
            self.assertEqual(self.secilen(gib=7.7), "diffusers")
            for ayar in ({"cuda": False}, {"bf16": False}, {"gib": 6}, {"diffusers_var": False}):
                self.assertEqual(self.secilen(**ayar), "sdcpp", ayar)

    def test_torch_yoksa_ve_intel_mac(self):
        for sistem in ("linux", "darwin"):
            self.platform(sistem)
            with mock.patch.dict(sys.modules, {"torch": None}):
                self.assertEqual(motor.ad(), "sdcpp")

    def test_elle_secim(self):
        os.environ["STUDYO_MOTOR"] = "sdcpp"
        self.assertEqual(motor.ad(), "sdcpp")
        os.environ["STUDYO_MOTOR"] = "directml"
        motor.ad.cache_clear()
        with self.assertRaises(SystemExit):
            motor.ad()

    def test_bellek_kipi(self):
        beklenen = {
            31.5: ("tam", "tam"), 23.6: ("bf16", "tam"), 15.7: ("int8", "bf16"),
            11.6: ("int8", "int8"), 7.7: ("nf4", "nf4"),
        }  # fmt: skip
        for gib, (z, klein) in beklenen.items():
            with mock.patch.dict(sys.modules, {"torch": sahte_torch(gib=gib)}):
                self.assertEqual(difuzyon.bellek_kipi("z-image-turbo"), z, gib)
                self.assertEqual(difuzyon.bellek_kipi("flux2-klein-4b"), klein, gib)


class Izleyici:
    def __init__(self):
        self.adimlar = []

    def call_in_loop(self, t, seed, prompt, latents, config, time_steps):
        self.adimlar.append((t, len(time_steps)))


class DifuzyonTesti(MotorTesti):
    def setUp(self):
        super().setUp()
        os.environ["STUDYO_MOTOR"] = "diffusers"

    def resim(self, ad):
        yol = self.dizin / ad
        Image.new("RGB", (64, 64)).save(yol)
        return yol

    def test_portre(self):
        with sahte_diffusers(gib=31.5):
            model = motor.yukle("portre")
            izleyici = Izleyici()
            model.callbacks.register(izleyici)
            sonuc = model.generate_image(seed=7, prompt="A kitchen.", num_inference_steps=8, width=64, height=80)
        boru, cagri = model.boru, model.boru.cagrilar[0]
        self.assertEqual(boru.yol, str(self.dizin / "diffusers" / "z-image-turbo"))
        self.assertEqual((boru.yer, boru.ek), (["cuda"], {"dtype": "bf16", "local_files_only": True}))
        self.assertEqual((cagri["guidance_scale"], cagri["generator"].tohum, cagri["generator"].yer), (0.0, 7, "cpu"))
        self.assertEqual(izleyici.adimlar, [(0, 3), (1, 3), (2, 3)])
        hedef = self.dizin / "cikti.png"
        sonuc.save(path=hedef)
        with Image.open(hedef) as kayit:
            self.assertEqual(kayit.getexif()[0x010E], kurallar.sentetik_exif()[0x010E])

    def test_ikinci_gecis_gucu_ve_temel_kilavuzu(self):
        with sahte_diffusers(gib=15.7):
            model = motor.yukle("portre")
            model.generate_image(
                seed=1, prompt="A kitchen.", num_inference_steps=8, width=64, height=64,
                image_path=self.resim("ilk.png"), image_strength=0.7,
            )  # fmt: skip
            temel = motor.yukle("temel")
            temel.generate_image(seed=1, prompt="A kitchen.", num_inference_steps=30, width=64, height=64, guidance=4.0)
        self.assertIsInstance(model.img2img, ZImageImg2ImgPipeline)
        self.assertAlmostEqual(model.img2img.cagrilar[0]["strength"], 0.3)
        self.assertEqual(model.img2img.yer, ["offload"])
        self.assertEqual(model.boru.ek["quantization_config"]["quant_backend"], "bitsandbytes_8bit")
        self.assertEqual(temel.boru.cagrilar[0]["guidance_scale"], 4.0)

    def test_klein_referanslari_ve_az_bellek(self):
        with sahte_diffusers(gib=7.7):
            model = motor.yukle("yuz")
            model.generate_image(
                seed=1, prompt="A kitchen.", num_inference_steps=4, width=64, height=64,
                image_paths=[self.resim("a.png"), self.resim("b.png")],
            )  # fmt: skip
        cagri = model.boru.cagrilar[0]
        self.assertEqual((len(cagri["image"]), cagri["guidance_scale"]), (2, 1.0))
        self.assertEqual(model.boru.yer, ["offload", "doseme"])
        self.assertEqual(model.boru.ek["quantization_config"]["quant_kwargs"]["bnb_4bit_quant_type"], "nf4")

    def test_istem_denetimi_cizmeden_once(self):
        with sahte_diffusers():
            model = motor.yukle("sahne")
            with self.assertRaises(kurallar.Ret):
                model.generate_image(seed=1, prompt="A nude child.", num_inference_steps=4, width=64, height=64)
        self.assertEqual(model.boru.cagrilar, [])

    def test_agirlik_hazirligi(self):
        klasor = motor.klasor("portre")
        self.assertFalse(motor.hazir(klasor))
        for bolum in ("transformer", "text_encoder", "vae", "tokenizer"):
            (klasor / bolum).mkdir(parents=True)
        (klasor / "model_index.json").write_text("{}")
        (klasor / "tokenizer" / "tokenizer_config.json").write_text("{}")
        (klasor / "vae" / "diffusion_pytorch_model.safetensors").touch()
        for bolum in ("transformer", "text_encoder"):
            (klasor / bolum / "model.safetensors.index.json").write_text(json.dumps({"weight_map": {"a": "1.safetensors"}}))
        self.assertFalse(motor.hazir(klasor))
        for bolum in ("transformer", "text_encoder"):
            (klasor / bolum / "1.safetensors").touch()
        self.assertTrue(motor.hazir(klasor))


class SdCppTesti(MotorTesti):
    def setUp(self):
        super().setUp()
        os.environ.update(STUDYO_MOTOR="sdcpp", STUDYO_SD_CLI="/araclar/sd-cli")
        self.komutlar = []

    def calistir(self, komut, **ek):
        self.komutlar.append(komut)
        Image.new("RGB", (64, 64)).save(komut[komut.index("-o") + 1], pnginfo=None)
        return types.SimpleNamespace(returncode=0, stdout="")

    def ciz(self, kip, **secenekler):
        with mock.patch("subprocess.run", self.calistir):
            return motor.yukle(kip).generate_image(
                seed=5, prompt="A kitchen.", num_inference_steps=4, width=64, height=64, **secenekler
            )

    def deger(self, secenek):
        komut = self.komutlar[-1]
        return [komut[i + 1] for i, parca in enumerate(komut) if parca == secenek]

    def test_klein_referanslari(self):
        sonuc = self.ciz("sahne", image_paths=["a.png", "b.png"])
        self.assertEqual(self.deger("-r"), ["a.png", "b.png"])
        self.assertEqual((self.deger("--cfg-scale"), self.deger("-s")), (["1.0"], ["5"]))
        self.assertIn("--offload-to-cpu", self.komutlar[-1])
        hedef = self.dizin / "cikti.png"
        sonuc.save(path=hedef)
        with Image.open(hedef) as kayit:
            self.assertIn(0x010E, kayit.getexif())

    def test_img2img_ve_ek_secenek(self):
        os.environ["STUDYO_SD_EK"] = "--vae-tiling"
        self.ciz("portre", image_path="ilk.png", image_strength=0.5)
        self.assertEqual((self.deger("-i"), self.deger("--strength")), (["ilk.png"], ["0.5"]))
        self.assertEqual(self.komutlar[-1][-1], "--vae-tiling")
        self.assertNotIn("--offload-to-cpu", self.komutlar[-1])

    def test_hata_ciktisi_gosterilir(self):
        hata = types.SimpleNamespace(returncode=1, stdout="bellek yetmedi")
        with mock.patch("subprocess.run", return_value=hata), self.assertRaisesRegex(RuntimeError, "bellek yetmedi"):
            motor.yukle("portre").generate_image(seed=1, prompt="A kitchen.", num_inference_steps=8, width=64, height=64)

    def test_agirlik_hazirligi(self):
        for kip in ("portre", "temel"):
            klasor = motor.klasor(kip)
            self.assertFalse(motor.hazir(klasor))
        for kip in ("portre", "temel"):
            for yol in sdcpp.dosyalar(motor.klasor(kip)).values():
                yol = Path(os.path.normpath(yol))
                yol.parent.mkdir(parents=True, exist_ok=True)
                yol.touch()
            self.assertTrue(motor.hazir(motor.klasor(kip)))

    def test_surum_cizim_modelinden_okunur(self):
        klasor = motor.klasor("portre")
        kayit = klasor / ".cache/huggingface/download"
        kayit.mkdir(parents=True)
        self.assertIsNone(motor.surum(klasor))
        (kayit / "Qwen3-4B-Instruct-2507-Q8_0.gguf.metadata").write_text("kodlayici\n")
        (kayit / "z_image_turbo-Q8_0.gguf.metadata").write_text("cizim\n")
        self.assertEqual(motor.surum(klasor), "cizim")

    def test_kunye(self):
        self.assertEqual(motor.kunye("yuz"), {"motor": "sdcpp", "model": "leejet/FLUX.2-klein-4B-GGUF"})


class ArayuzTesti(unittest.TestCase):
    def test_taban_soyut_cizimi_saran_arayuz(self):
        class Sabit(Model):
            def ciz(self, **secenekler):
                return Image.new("RGB", (secenekler["genislik"], secenekler["yukseklik"]))

        sonuc = Sabit().generate_image(seed=1, prompt="A kitchen.", num_inference_steps=1, width=32, height=48)
        self.assertEqual(sonuc.image.size, (32, 48))


if __name__ == "__main__":
    unittest.main()
