import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import sartlar


class Uzak(unittest.TestCase):
    def test_uzaklik_sozu_kadraja_girer(self):
        for metin in ("uzaktan bir adam", "belden bir kadın", "tam boy bir öğretmen", "geniş açı parkta"):
            kadraj = [o for o in sartlar.ayikla(metin, [], 1) if o["tur"] == "kadraj"]
            self.assertTrue(kadraj and sartlar.uzak_mi(kadraj[0]["ingilizce"]), metin)

    def test_yakin_istek_uzak_sayilmaz(self):
        self.assertFalse(sartlar.uzak_mi("a close-up shot"))
        self.assertTrue(sartlar.yakin_mi("an arm's-length selfie"))

    def test_insan_sozu_taninir(self):
        for metin in ("parkta yuruyen bir adam", "mutfakta bir kadin", "iki kisi"):
            self.assertTrue(sartlar.INSAN.search(metin), metin)
        self.assertFalse(sartlar.INSAN.search("masada kahve ve simit"))

    def test_sadece_resim_sozu_ayrilir(self):
        self.assertEqual(sartlar.sade_istek("sadece resim: parkta bir adam"), (True, "parkta bir adam"))
        self.assertEqual(sartlar.sade_istek("parkta bir adam"), (False, "parkta bir adam"))
        self.assertFalse(sartlar.sade_istek("duvarda sade bir resim çerçevesi olan oda")[0])


if __name__ == "__main__":
    unittest.main()
