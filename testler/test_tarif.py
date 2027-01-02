import sys
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "kod"))
import kurallar
import poz
import tarif


class TarifTest(unittest.TestCase):
    def test_adlar_kutuphanede(self):
        self.assertLessEqual(set(tarif.TARIF), set(poz.INGILIZCE))

    def test_her_tarif_denetimden_gecer(self):
        for ad, metin in tarif.TARIF.items():
            with self.subTest(ad):
                kurallar.prompt_denetle(f"A photo of a 30-year-old woman, {poz.INGILIZCE[ad]}, {metin}.")

    def test_tarif_kullanicinin_eyleminden_sonra_gelir(self):
        eylem, kadraj = tarif.ekle("walking her dog by the sea", "sahilde yürüsün")
        self.assertTrue(eylem.startswith("walking her dog by the sea, "))
        self.assertIn(tarif.TARIF["yuruyen"].split(", ")[0], eylem)
        self.assertEqual(kadraj, tarif.TAM_BOY)

    def test_bos_eylem_kisa_etiketi_alir(self):
        eylem, _ = tarif.ekle("", "yürürken")
        self.assertTrue(eylem.startswith(poz.INGILIZCE["yuruyen"]))

    def test_soylenen_bakis_ezilmez(self):
        eylem, _ = tarif.ekle("walking, looking at the sea", "yürürken denize baksın")
        self.assertNotIn("eyes on the way ahead", eylem)

    def test_soylenen_el_isi_ezilmez(self):
        eylem, _ = tarif.ekle("walking with a red umbrella held in one hand", "yürürken")
        self.assertNotIn("arms swinging", eylem)

    def test_yakin_istekte_boy_kadraji_eklenmez(self):
        self.assertEqual(tarif.ekle("", "yakın çekim yürürken")[1], "")

    def test_poz_yoksa_ve_grupta_degismez(self):
        self.assertEqual(tarif.ekle("smiling.", "parkta gülsün"), ("smiling", ""))
        self.assertEqual(tarif.ekle("walking", "yürüyorlar", 2), ("walking", ""))

    def test_iki_kez_eklenmez(self):
        eylem, _ = tarif.ekle("", "yürürken")
        self.assertEqual(tarif.ekle(eylem, "yürürken")[0], eylem)

    def test_verilen_ad_istekten_once_gelir(self):
        self.assertEqual(tarif.ekle("", "bir şey", ad="merdivende")[1], tarif.TAM_BOY)

    def test_iniste_cikis_tarifi_eklenmez(self):
        self.assertEqual(tarif.ekle("", "merdivenden inerken")[0], "")
        self.assertEqual(tarif.ekle("walking down the stairs", "", ad="merdivende")[0], "walking down the stairs")


if __name__ == "__main__":
    unittest.main()
