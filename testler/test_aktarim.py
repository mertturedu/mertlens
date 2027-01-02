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

    def test_mercege_bakan_karede_bakis_soylenir(self):
        self.assertIn("straight into the camera lens", yuz_aktar.istem(False, sahne="a woman, eyes on the lens, smiling"))
        self.assertIn("look at the same spot", yuz_aktar.istem(False, sahne="a woman, eyes on the open page"))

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


class AsagiBakis(unittest.TestCase):
    def test_yalniz_asagi_bakisi_tetikler(self):
        for metin in ("eyes down on the path", "reading a printed page", "looking closely at the bag"):
            self.assertTrue(yuz_aktar.GOZ_ASAGIDA.search(metin), metin)
        for metin in ("reading glasses pushed up", "eyes on the lens"):
            self.assertFalse(yuz_aktar.GOZ_ASAGIDA.search(metin), metin)

    def test_arka_plandaki_okuyan_sayilmaz(self):
        self.assertTrue(yuz_aktar.goz_asagida({"hareket": "turning a bowl, looking closely at it"}))
        kare = {"hareket": "eyes on the lens", "sahne": "a lawn with an old man reading a newspaper far off"}
        self.assertFalse(yuz_aktar.goz_asagida(kare))


class GozGeri(unittest.TestCase):
    def test_donuk_bas_ayirt_edilir(self):
        duz = np.array([[40.0, 50.0], [80.0, 50.0], [62.0, 75.0]])
        donuk = np.array([[40.0, 50.0], [80.0, 50.0], [80.0, 75.0]])
        self.assertFalse(yuz_aktar.bas_donuk(duz))
        self.assertTrue(yuz_aktar.bas_donuk(donuk))


if __name__ == "__main__":
    unittest.main()
