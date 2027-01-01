import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import cekim
import kisi
import yuz_aktar

KISI = {"isim": "X", "kod": "a", "yas": 34, "cinsiyet": "kadin", "sehir": "Bursa", "gorunum": {}}


def kare(**alanlar):
    return {"no": 2, "baslik": "", "sahne": "a flower stall on the pavement", "kiyafet": "", "hareket": ""} | alanlar


class Cekim(unittest.TestCase):
    def test_bakis_disi_sozlerde_objektif_gecmez(self):
        for _, diger in cekim.BAKIS.values():
            for soz in diger:
                self.assertNotRegex(soz, "camera|lens|viewer")

    def test_is_yapan_cogunlukla_ise_bakar(self):
        lens = sum(cekim.sec("is", "k", no)[2] for no in range(1000))
        self.assertLess(lens, 250)

    def test_poz_cogunlukla_objektife_bakar(self):
        self.assertGreater(sum(cekim.sec("poz", "k", no)[2] for no in range(1000)), 600)

    def test_bag_baglamak_is_sayilir(self):
        self.assertEqual(cekim.tur("tying a bunch of flowers", "", False), "is")
        self.assertEqual(cekim.tur("walking with a bag", "", False), "yuruyus")
        self.assertEqual(cekim.tur("", "an arm's-length selfie", False), "selfie")

    def test_tek_karede_tek_ifade(self):
        istem = kisi.zemin_prompt(KISI, kare(hareket="tying a bunch of flowers with string"))
        ifade = kisi.yuz_ifadesi(KISI, kare(hareket="tying a bunch of flowers with string"))
        self.assertIn(f"Expression: {ifade}.", istem)
        self.assertEqual(istem.count("Expression:"), 1)

    def test_istenen_ifadeye_karisilmaz(self):
        istem = kisi.zemin_prompt(KISI, kare(ifade="a serious, unsmiling face"))
        self.assertIn("a serious, unsmiling face", istem)
        self.assertNotIn("Expression:", istem)

    def test_aktarim_ifadeyi_sahneden_alir(self):
        istem = yuz_aktar.istem(False)
        self.assertIn("The face and expression come from image 1", istem)
        self.assertNotIn("smil", istem)


if __name__ == "__main__":
    unittest.main()
