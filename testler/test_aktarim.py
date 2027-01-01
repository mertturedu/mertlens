import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import yuz_aktar


class ArkaFarki(unittest.TestCase):
    def setUp(self):
        self.asil = np.random.default_rng(1).integers(90, 170, (200, 200, 3)).astype(np.uint8)
        self.maske = np.zeros((200, 200), np.float32)
        self.maske[60:140, 60:140] = 1.0

    def test_yalniz_yuz_degisirse_fark_yok(self):
        yeni = self.asil.copy()
        yeni[60:140, 60:140] = 20
        self.assertLess(yuz_aktar.arka_farki(yeni, self.asil, self.maske), 5)

    def test_tum_parlaklik_kaymasi_sayilmaz(self):
        yeni = (self.asil.astype(np.int16) + 30).clip(0, 255).astype(np.uint8)
        self.assertLess(yuz_aktar.arka_farki(yeni, self.asil, self.maske), 5)

    def test_arka_plan_yeniden_cizilirse_sinir_asilir(self):
        yeni = self.asil.copy()
        yeni[:, :100] = 20
        self.assertGreater(yuz_aktar.arka_farki(yeni, self.asil, self.maske), yuz_aktar.ARKA_SINIRI)


class GozKoruma(unittest.TestCase):
    def yuz(self, kayma=0):
        return np.array([50, 40, 100, 120, 80 + kayma, 90, 120 + kayma, 90, 0, 0, 0, 0, 0, 0, 1], np.float32)

    def test_goz_cevresi_sahneden_alinir(self):
        asil, yeni = np.full((200, 200, 3), 10, np.uint8), np.full((200, 200, 3), 200, np.uint8)
        sonuc = yuz_aktar.gozleri_koru(yeni, asil, self.yuz(), self.yuz())
        self.assertLess(int(sonuc[90, 80, 0]), 40)
        self.assertEqual(int(sonuc[150, 100, 0]), 200)

    def test_bas_cok_dondurse_dokunulmaz(self):
        asil, yeni = np.full((200, 200, 3), 10, np.uint8), np.full((200, 200, 3), 200, np.uint8)
        self.assertIs(yuz_aktar.gozleri_koru(yeni, asil, self.yuz(), self.yuz(30)), yeni)

    def test_yalniz_asagi_bakisi_tetikler(self):
        for metin in ("eyes down on the path", "reading a printed page", "looking closely at the bag"):
            self.assertTrue(yuz_aktar.GOZ_ASAGIDA.search(metin), metin)
        for metin in ("reading glasses pushed up", "eyes on the lens"):
            self.assertFalse(yuz_aktar.GOZ_ASAGIDA.search(metin), metin)


if __name__ == "__main__":
    unittest.main()
