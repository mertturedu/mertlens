import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import yonetmen


class YonetmenTesti(unittest.TestCase):
    def test_modelin_pozu_atilir_eylem_kalir(self):
        ham = "standing in the kitchen, looking directly at the camera with a kind smile. holding a mug"
        self.assertEqual(yonetmen.arindir("evde bir fotoğraf", ham), "standing in the kitchen, holding a mug")

    def test_kullanicinin_istedigi_ifade_korunur(self):
        for istek in ("bu sefer gülsün", "kameraya baksın", "boydan bir poz"):
            with self.subTest(istek):
                self.assertEqual(yonetmen.arindir(istek, "smiling warmly"), "smiling warmly")

    def test_ayni_kisinin_kareleri_tekrar_etmez(self):
        for alan in ("bakis", "kadraj", "isik", "cevre"):
            secilen = [yonetmen.yonlendir("ayse-1a2b", sira)[alan] for sira in range(4)]
            with self.subTest(alan):
                self.assertEqual(len(set(secilen)), 4)


if __name__ == "__main__":
    unittest.main()
