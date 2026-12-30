import io
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import ciz
import ilerleme
import kisi
import kurallar
import uret


class Kalite(unittest.TestCase):
    def test_gunduz_isteme_isik_eklenir(self):
        self.assertIn(ciz.ISIK, ciz.isik_ekle("Two friends on the seafront."))

    def test_gece_istemi_degismez(self):
        istem = "Two friends at a night market."
        self.assertEqual(ciz.isik_ekle(istem), istem)

    def test_kapali_havada_alcak_gunes_eklenmez(self):
        istem = "Friends on a ferry. Flat overcast daylight with muted colours."
        self.assertEqual(ciz.isik_ekle(istem), istem)

    def test_kalite_ayari(self):
        with mock.patch.dict(os.environ, {"STUDYO_KALITE": "yuksek"}):
            self.assertTrue(ciz.kaliteli())
        with mock.patch.dict(os.environ, {"STUDYO_KALITE": "normal"}):
            self.assertFalse(ciz.kaliteli())

    def test_temel_kare_buyutulmeden_cizilir(self):
        self.assertEqual(uret.cizim_boyu("temel", 1024, 1024), (1024, 1024))
        self.assertGreater(uret.cizim_boyu("portre", 1024, 1024)[0], 1024)

    def test_ilk_portre_sicak_ifade_alir(self):
        self.assertEqual(ciz.ilk_portre({"ifade": "", "hareket": ""})["ifade"], ciz.SICAK)

    def test_istenen_ifade_korunur(self):
        self.assertEqual(ciz.ilk_portre({"ifade": "a serious look", "hareket": ""})["ifade"], "a serious look")

    def test_ikinci_gecis_temel_kareyi_hizli_modele_verir(self):
        from PIL import Image

        cagrilar = []

        class Sahte:
            def __init__(self, kip):
                self.kip = kip
                self.callbacks = types.SimpleNamespace(register=lambda izleyici: None)

            def generate_image(self, width, height, **secenekler):
                cagrilar.append((self.kip, width, height, secenekler.get("image_strength"), "image_path" in secenekler))
                return types.SimpleNamespace(image=Image.new("RGB", (width, height)))

        cekirdek = types.SimpleNamespace(clear_cache=lambda: None)
        with mock.patch.dict(sys.modules, {"mlx": types.SimpleNamespace(core=cekirdek), "mlx.core": cekirdek}):
            with mock.patch.object(uret, "z_image_yukle", Sahte):
                sonuc = uret.model_yukle("temel").generate_image(1024, 896, seed=1, prompt="A kitchen.", num_inference_steps=30, guidance=4.0)
        buyuk = uret.cizim_boyu("portre", 1024, 896)
        self.assertEqual(cagrilar, [("temel", 1024, 896, None, False), ("portre", *buyuk, uret.IKINCI_GECIS_GUCU, True)])
        self.assertEqual(sonuc.resim.size, (1024, 896))

    def test_kiyafetten_kisi_tarifi_ayiklanir(self):
        self.assertEqual(kisi._giysi("A 29-year-old female architect living in Izmir, wearing a blazer"), "a blazer")
        self.assertEqual(kisi._giysi("a wool sweater"), "a wool sweater")

    def test_kucuk_yasli_kiyafet_yazisi_denetime_kalir(self):
        metin = "A 16-year-old student wearing a uniform"
        self.assertEqual(kisi._giysi(metin), metin)

    def test_ikinci_gecis_ilerlemeyi_bastan_sayar(self):
        asama = ilerleme.Asama("deneme", akis=io.StringIO())
        izleyici = ilerleme.AdimIzleyici()
        izleyici.asama = asama
        for adim in range(30):
            izleyici.call_in_loop(adim, 0, "", None, None, range(30))
        izleyici.call_in_loop(4, 0, "", None, None, range(4))
        self.assertEqual((asama.adim, asama.toplam), (1, 4))

    def test_esya_resmine_yuz_isigi_eklenmez(self):
        istekler = []

        def yakala(komut, **secenekler):
            istekler.append(json.loads(Path(komut[-1]).read_text(encoding="utf-8")))
            return types.SimpleNamespace(returncode=0)

        with tempfile.TemporaryDirectory(dir=ciz.ortak.KOK) as gecici:
            with mock.patch.object(ciz, "ISTEKLER", Path(gecici)), mock.patch.object(ciz.subprocess, "run", yakala):
                for klasor in ("tek/kahve-1", "kisiler/a/zemin"):
                    ciz.motoru_calistir("a", klasor, "portre", 30, [{"id": "01", "tohum": 1, "prompt": "A cup of coffee."}], boyut=(1024, 1024))
        self.assertEqual([ciz.ISIK in i["kisiler"][0]["prompt"] for i in istekler], [False, True])

    def test_sentetik_isareti_bozulmadan_yazilir(self):
        self.assertEqual(kurallar.sentetik_exif()[0x010E], "sentetik gorsel (yapay uretim)")


if __name__ == "__main__":
    unittest.main()
