import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import ciz
import uret


class Kalite(unittest.TestCase):
    def test_gunduz_isteme_isik_eklenir(self):
        self.assertIn(ciz.ISIK, ciz.isik_ekle("Two friends on the seafront."))

    def test_gece_istemi_degismez(self):
        istem = "Two friends at a night market."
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


if __name__ == "__main__":
    unittest.main()
