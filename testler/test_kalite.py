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
import isik
import kisi
import kurallar
import uret


class Kalite(unittest.TestCase):
    def isikli(self, sahne, **kare):
        return ciz.isik_ekle("A photo.", {"kod": "a"}, {"no": 1, "sahne": sahne} | kare)

    def durumlar(self, sahne, adet=60, **kare):
        return {isik.adi(self.isikli(sahne, **kare | {"no": n})) for n in range(adet)}

    def test_dis_mekanda_hava_kareden_kareye_degisir(self):
        durumlar = self.durumlar("a flower stall on the pavement")
        self.assertGreaterEqual(len(durumlar), 5)
        self.assertTrue(durumlar <= set(isik.HAVA))

    def test_ic_mekana_gok_ve_gunes_yazilmaz(self):
        durumlar = self.durumlar("a plain office corner with papers on a desk")
        self.assertGreaterEqual(len(durumlar), 3)
        self.assertTrue(durumlar <= set(isik.ODA_ISIGI))

    def test_kapali_yerlere_hava_yazilmaz(self):
        for sahne in ("a small bathroom with a mirror", "a tidy bedroom", "a narrow hallway", "sitting in a car"):
            self.assertTrue(self.durumlar(sahne, 12) <= set(isik.ODA_ISIGI), sahne)

    def test_aksam_sahnesine_gunduz_isigi_yazilmaz(self):
        gece = set(isik.ODA_AGIRLIK["salon"][1])
        self.assertTrue(self.durumlar("a dining table in a small home in the evening") <= gece)
        self.assertTrue(self.durumlar("a seaside street at night") <= {"gece", "mavi_saat"})

    def test_istenen_hava_gecerlidir(self):
        for istek, ad in (("flat overcast daylight", "kapali"), ("light rain", "yagmur"), ("after the rain", "islak"), ("at noon", "gunes_tepe")):
            self.assertEqual(self.durumlar("a busy street", 8, isik=istek), {ad}, istek)

    def test_islak_sac_yagmur_sayilmaz(self):
        self.assertNotIn("islak", self.durumlar("a tidy office", sart="wet hair"))

    def test_kalin_giysiye_tepe_gunesi_yazilmaz(self):
        istem = "A photo. Wearing a grey padded jacket."
        self.assertNotIn("gunes_tepe", {isik.adi(isik.ekle(istem, "a busy street", "", str(n))) for n in range(200)})

    def test_gece_karesinde_gunduz_sozu_kalmaz(self):
        istem = "A photo. An ordinary unedited snapshot in daylight."
        self.assertNotIn("in daylight", isik.ekle(istem, "a seaside street at night", "", "a"))

    def test_istenen_lamba_isigi_uzerine_yazilmaz(self):
        istem = "A man reading. Light: one green desk lamp."
        kare = {"no": 1, "sahne": "a study", "isik": "one green desk lamp"}
        self.assertEqual(ciz.isik_ekle(istem, {"kod": "a"}, kare), istem)

    def test_ayni_karenin_isik_yonu_degismez(self):
        self.assertEqual(self.isikli("a park"), self.isikli("a park"))

    def test_kalite_ayari(self):
        with mock.patch.dict(os.environ, {"STUDYO_KALITE": "yuksek"}):
            self.assertTrue(ciz.kaliteli())
        with mock.patch.dict(os.environ, {"STUDYO_KALITE": "normal"}):
            self.assertFalse(ciz.kaliteli())

    def test_temel_kare_buyutulmeden_cizilir(self):
        self.assertEqual(uret.cizim_boyu("temel", 1024, 1024), (1024, 1024))
        self.assertEqual(uret.cizim_boyu("portre", 1024, 1024), (1024, 1024))

    def test_ilk_portre_sicak_ifade_alir(self):
        self.assertIn("eyes", ciz.ilk_portre({"ifade": "", "hareket": ""}, "a")["ifade"])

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
        self.assertEqual([i["kisiler"][0]["prompt"] for i in istekler], ["A cup of coffee."] * 2)

    def test_sentetik_isareti_bozulmadan_yazilir(self):
        self.assertEqual(kurallar.sentetik_exif()[0x010E], "sentetik gorsel (yapay uretim)")


if __name__ == "__main__":
    unittest.main()
