import contextlib
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
import warnings
from pathlib import Path
from unittest import mock

from PIL import Image

GERCEK_KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GERCEK_KOK / "kod"))

import kurallar
import ortak
import platform_
import uret


class SahteSonuc:
    def __init__(self, tohum, boyut):
        self.tohum = tohum
        self.image = Image.new("RGB", boyut)

    def save(self, path):
        Path(path).write_bytes(f"gorsel {self.tohum}".encode())


class SahteModel:
    yuklenenler = []
    cizilenler = []

    def __init__(self, model_config, model_path, **ek):
        self.yuklenenler.append((type(self).__name__, model_config, model_path))

    def generate_image(self, **secenekler):
        self.cizilenler.append(secenekler)
        return SahteSonuc(secenekler["seed"], (secenekler.get("width", 16), secenekler.get("height", 16)))


class ZImage(SahteModel):
    pass


class Flux2KleinEdit(SahteModel):
    pass


def modul(ad, **ozellikler):
    yeni = types.ModuleType(ad)
    yeni.__dict__.update(ozellikler)
    return yeni


def sahte_moduller():
    ayar = types.SimpleNamespace(z_image_turbo=lambda: "z-image", flux2_klein_4b=lambda: "klein")
    cekirdek = modul("mlx.core", set_cache_limit=lambda sinir: None, get_peak_memory=lambda: 0)
    moduller = {
        "mlx": modul("mlx", core=cekirdek),
        "mlx.core": cekirdek,
        "mflux.models.common.config.model_config": modul("model_config", ModelConfig=ayar),
        "mflux.models.z_image.variants.z_image": modul("z_image", ZImage=ZImage),
        "mflux.models.flux2.variants": modul("variants", Flux2KleinEdit=Flux2KleinEdit),
    }
    return mock.patch.dict(sys.modules, moduller)


class StudyoTesti(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.dis = Path(gecici.name).resolve()
        self.kok = self.dis / "studyo"
        (self.kok / "cikti").mkdir(parents=True)
        shutil.copy(GERCEK_KOK / "kur.sh", self.kok / "kur.sh")
        self.yamala(ortak, KOK=self.kok, CIKTI=self.kok / "cikti", MODELLER=self.kok / "modeller")

    def yamala(self, nesne, **degerler):
        yama = mock.patch.multiple(nesne, **degerler)
        yama.start()
        self.addCleanup(yama.stop)

    def istek_yaz(self, **alanlar):
        istek = {
            "ad": "deneme",
            "genislik": 1024,
            "yukseklik": 1024,
            "kisiler": [{"id": "01", "yas": 30, "tohum": 11, "prompt": "a portrait"}],
        }
        istek.update(alanlar)
        yol = self.kok / "istek.json"
        yol.write_text(json.dumps(istek), encoding="utf-8")
        return yol

    def gorsel_yaz(self, goreli="cikti/kisiler/a/01-t1.png", **bilgi):
        yol = self.kok / goreli
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(b"gorsel")
        kayit = {"sentetik": True, "sha256": hashlib.sha256(b"gorsel").hexdigest()} | bilgi
        yol.with_suffix(".json").write_text(json.dumps(kayit), encoding="utf-8")
        return yol

    def reddedilir(self, parca, **alanlar):
        with self.assertRaises(SystemExit) as yakalanan:
            uret.istek_oku(self.istek_yaz(**alanlar))
        self.assertIn(parca, str(yakalanan.exception))


class IstekTesti(StudyoTesti):
    def test_portre_hedef_boyda_cizilir(self):
        self.assertEqual(uret.cizim_boyu("portre", 1024, 1024), (1024, 1024))
        self.assertEqual(uret.cizim_boyu("portre", 896, 1200), (896, 1200))
        self.assertEqual(uret.cizim_boyu("sahne", 1024, 1024), (1024, 1024))

    def test_varsayilanlar(self):
        istek = uret.istek_oku(self.istek_yaz())
        self.assertEqual((istek["model"], istek["adim"], istek["referanslar"]), ("portre", 8, []))

    def test_sahne_varsayilan_adimi(self):
        self.gorsel_yaz()
        istek = uret.istek_oku(self.istek_yaz(model="sahne", referanslar=["cikti/kisiler/a/01-t1.png"]))
        self.assertEqual(istek["adim"], 4)

    def test_yasak_prompt_reddedilir(self):
        for prompt, neden in (
            ("a child in a park", kurallar.KUCUK_NEDENI),
            ("a nude adult", kurallar.CINSEL_NEDENI),
            ("a celebrity at a cafe", kurallar.GERCEK_NEDENI),
        ):
            with self.subTest(prompt):
                self.reddedilir(neden, kisiler=[{"id": "01", "yas": 30, "tohum": 1, "prompt": prompt}])

    def test_var_olan_istek_dosyalari(self):
        dosyalar = list((GERCEK_KOK / "istekler").glob("*.json"))
        self.assertTrue(dosyalar)
        for yol in dosyalar:
            with self.subTest(yol.name):
                self.assertEqual(uret.istek_oku(yol)["model"], "portre")

    def test_gecersiz_alanlar(self):
        kisi = {"id": "01", "yas": 30, "tohum": 1, "prompt": "p"}
        durumlar = [
            ("'ad'", {"ad": "a/b"}),
            ("'klasor'", {"klasor": "../disari"}),
            ("'klasor'", {"klasor": "/tmp/x"}),
            ("'klasor'", {"klasor": "a//b"}),
            ("'klasor'", {"klasor": ""}),
            ("'model'", {"model": "baska"}),
            ("'model'", {"model": ["sahne"]}),
            ("'genislik'", {"genislik": 1000}),
            ("'adim'", {"adim": 0}),
            ("'kisiler'", {"kisiler": []}),
            ("'yas'", {"kisiler": [kisi | {"yas": 22}]}),
            ("tekrar", {"kisiler": [kisi, kisi]}),
            ("'tohum'", {"kisiler": [kisi | {"tohum": -1}]}),
            ("'prompt'", {"kisiler": [kisi | {"prompt": " "}]}),
        ]
        for parca, alanlar in durumlar:
            with self.subTest(alanlar=alanlar):
                self.reddedilir(parca, **alanlar)


class ReferansTesti(StudyoTesti):
    def reddet(self, yol):
        with self.assertRaises(ValueError):
            kurallar.referans_denetle(yol)

    def test_studyo_gorseli_kabul(self):
        yol = self.gorsel_yaz()
        self.assertEqual(kurallar.referans_denetle("cikti/kisiler/a/01-t1.png"), yol)

    def test_kaydi_olmayan_dosya(self):
        yol = self.gorsel_yaz()
        yol.with_suffix(".json").unlink()
        self.reddet(yol)

    def test_yanlis_ozet(self):
        self.reddet(self.gorsel_yaz(sha256="0" * 64))

    def test_sonradan_degisen_dosya(self):
        yol = self.gorsel_yaz()
        yol.write_bytes(b"baska")
        self.reddet(yol)

    def test_sentetik_olmayan_kayit(self):
        self.reddet(self.gorsel_yaz(sentetik="true"))

    def test_bozuk_kayit(self):
        yol = self.gorsel_yaz()
        for icerik in ("{", "[]"):
            yol.with_suffix(".json").write_text(icerik, encoding="utf-8")
            self.reddet(yol)

    def test_cikti_disindaki_dosya(self):
        self.gorsel_yaz("foto.png")
        self.reddet("foto.png")
        self.reddet("cikti/../foto.png")

    def test_disari_isaret_eden_bag(self):
        dis = self.gorsel_yaz("../dis.png")
        bag = self.kok / "cikti" / "bag.png"
        try:
            os.symlink(dis, bag)
        except OSError:
            self.skipTest("bu sistemde sembolik bağ oluşturulamıyor")
        shutil.copy(dis.with_suffix(".json"), bag.with_suffix(".json"))
        self.reddet(bag)

    def test_istekte_referans_kurallari(self):
        self.gorsel_yaz(sha256="0" * 64)
        self.reddedilir("zorunlu", model="sahne")
        self.reddedilir("değiştirilmiş", model="sahne", referanslar=["cikti/kisiler/a/01-t1.png"])
        self.reddedilir("değiştirilmiş", model="sahne", referanslar=["cikti/yok.png"])
        self.reddedilir("liste", model="sahne", referanslar="cikti/kisiler/a/01-t1.png")
        self.reddedilir("yalnız 'sahne'", referanslar=["cikti/kisiler/a/01-t1.png"])


class YolTesti(StudyoTesti):
    def test_klasor_yoksa_ad(self):
        hedef = uret.hedef_yolu({"ad": "set"}, {"id": "02", "tohum": 7})
        self.assertEqual(hedef, self.kok / "cikti" / "set" / "02-t7.png")

    def test_klasor(self):
        hedef = uret.hedef_yolu({"ad": "a", "klasor": "kisiler/deniz-4f2a"}, {"id": "02", "tohum": 7})
        self.assertEqual(hedef, self.kok / "cikti" / "kisiler" / "deniz-4f2a" / "02-t7.png")

    def test_model_surumu_kur_dosyasindan(self):
        for kip in uret.KIPLER:
            self.assertRegex(uret.model_surumu(uret.model_klasoru(kip)), "^[0-9a-f]{40}$")

    def test_model_surumu_indirme_kaydindan(self):
        kayit = uret.model_klasoru("sahne") / ".cache/huggingface/download/README.md.metadata"
        kayit.parent.mkdir(parents=True)
        kayit.write_text("abc123\netag\n", encoding="utf-8")
        self.assertEqual(uret.model_surumu(uret.model_klasoru("sahne")), "abc123")


class UretimTesti(StudyoTesti):
    def setUp(self):
        super().setUp()
        self.yamala(ortak, gpu_sirasi=contextlib.nullcontext)
        self.yamala(SahteModel, yuklenenler=[], cizilenler=[])
        moduller = sahte_moduller()
        moduller.start()
        self.addCleanup(moduller.stop)

    def calistir(self, istek):
        with contextlib.redirect_stdout(io.StringIO()):
            uret.uret(istek, istek["kisiler"], None)

    def test_portre_sonra_sahne(self):
        portre = uret.istek_oku(self.istek_yaz(klasor="kisiler/a"))
        self.calistir(portre)
        hedef = self.kok / "cikti/kisiler/a/01-t11.png"
        bilgi = json.loads(hedef.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertIs(bilgi["sentetik"], True)
        self.assertEqual(bilgi["sha256"], hashlib.sha256(hedef.read_bytes()).hexdigest())
        self.assertEqual(bilgi["referanslar"], [])
        self.assertNotIn("image_paths", SahteModel.cizilenler[0])

        referanslar = ["cikti/kisiler/a/01-t11.png"]
        kisiler = [{"id": "02", "yas": 30, "tohum": 12, "prompt": "at the beach"}]
        sahne = uret.istek_oku(
            self.istek_yaz(klasor="kisiler/a", model="sahne", referanslar=referanslar, kisiler=kisiler)
        )
        self.calistir(sahne)
        bilgi = json.loads((self.kok / "cikti/kisiler/a/02-t12.json").read_text(encoding="utf-8"))
        self.assertEqual(bilgi["referanslar"], referanslar)
        self.assertEqual(bilgi["temel_model"], "flux2-klein-4b")
        self.assertEqual(SahteModel.cizilenler[1]["image_paths"], [hedef])
        self.assertEqual(SahteModel.cizilenler[1]["num_inference_steps"], 4)
        self.assertEqual(
            SahteModel.yuklenenler,
            [
                ("ZImage", "z-image", str(self.kok / "modeller/z-image-turbo-q8")),
                ("Flux2KleinEdit", "klein", str(self.kok / "modeller/flux2-klein-4b-q8")),
            ],
        )

    def test_kaldigi_yerden_devam(self):
        kisiler = [{"id": k, "yas": 30, "tohum": 5, "prompt": "p"} for k in ("01", "02")]
        istek = uret.istek_oku(self.istek_yaz(kisiler=kisiler))
        var = self.gorsel_yaz("cikti/deneme/01-t5.png")
        self.calistir(istek)
        self.assertEqual(len(SahteModel.cizilenler), 1)
        self.assertEqual(var.read_bytes(), b"gorsel")
        self.calistir(istek)
        self.assertEqual(len(SahteModel.yuklenenler), 1)

    def test_hepsi_varsa_sira_alinmaz(self):
        yol = self.istek_yaz()
        self.gorsel_yaz("cikti/deneme/01-t11.png")
        self.yamala(ortak, gpu_sirasi=mock.Mock(side_effect=AssertionError))
        cikti = io.StringIO()
        with mock.patch.object(sys, "argv", ["uret.py", str(yol)]), contextlib.redirect_stdout(cikti):
            uret.main()
        self.assertIn("atlanan (var): 1", cikti.getvalue())

    def test_yarim_kalan_gorsel_var_sayilmaz(self):
        istek = uret.istek_oku(self.istek_yaz())
        with mock.patch.object(uret.Hazir, "save", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.calistir(istek)
        self.assertEqual(list((self.kok / "cikti/deneme").iterdir()), [])

    def test_sirada_beklerken_degisen_referans(self):
        referans = self.gorsel_yaz()
        istek = uret.istek_oku(self.istek_yaz(model="sahne", referanslar=["cikti/kisiler/a/01-t1.png"]))
        referans.write_bytes(b"baska")
        with self.assertRaises(SystemExit):
            self.calistir(istek)
        self.assertEqual(SahteModel.yuklenenler, [])


class SiraTesti(StudyoTesti):
    def setUp(self):
        super().setUp()
        self.yamala(ortak, KILIT=self.kok / "gpu.kilit", bellek_uygun=lambda: True)
        ortam = mock.patch.dict(os.environ)
        ortam.start()
        self.addCleanup(ortam.stop)
        os.environ.pop("SIRA", None)

    def test_kilit_is_boyunca_tutulur(self):
        with ortak.gpu_sirasi():
            self.assertFalse(ortak.kilit_bos())
        self.assertTrue(ortak.kilit_bos())

    def test_sira_gpu_ise_kilit_alinmaz(self):
        os.environ["SIRA"] = "gpu"
        with open(ortak.KILIT, "a") as baskasi:
            self.assertTrue(platform_.kilitle(baskasi))
            with ortak.gpu_sirasi():
                pass
            platform_.birak(baskasi)

    def test_bellek_uygun_degilse_vazgecer(self):
        self.yamala(ortak, bellek_uygun=lambda: False, EN_FAZLA_BEKLEME=0)
        with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
            warnings.simplefilter("ignore", ResourceWarning)
            with self.assertRaises(SystemExit), ortak.gpu_sirasi():
                pass


if __name__ == "__main__":
    unittest.main()
