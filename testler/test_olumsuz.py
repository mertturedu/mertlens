import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import eslik
import sartlar


def ifade(metin, ham=()):
    return ", ".join(o["ingilizce"] for o in sartlar.ayikla(metin, list(ham), 1) if o["tur"] == "ifade")


class Olumsuz(unittest.TestCase):
    def test_kameraya_bakmasin_tersine_donmez(self):
        for metin in ("kameraya bakmasın", "kameraya bakmadan çay içiyor", "kameraya bakmıyor"):
            self.assertNotIn("into the camera", ifade(metin), metin)
            self.assertIn("away from the viewer", ifade(metin), metin)

    def test_planlayicinin_ters_cevirisi_degistirilir(self):
        ham = [{"soz": "bakmasın", "ingilizce": "looking into the camera", "tur": "ifade"}]
        self.assertNotIn("into the camera", ifade("kameraya bakmasın", ham))

    def test_gulumsemeden_gulumseme_eklemez(self):
        for metin in ("gülümsemeden dursun", "hiç gülümsemesin", "gülmeden"):
            self.assertNotIn("smiling", ifade(metin), metin)
            self.assertIn("neutral", ifade(metin), metin)

    def test_olumlu_sozler_korunur(self):
        self.assertIn("into the camera", ifade("kameraya bakıyor"))
        for metin in ("gülümsüyor", "gülümseyerek", "gülsün"):
            self.assertIn("smiling", ifade(metin), metin)

    def test_ceken_kisi_karede_sayilmaz(self):
        for metin in ("arkadaşım çekmiş", "annesi çekmiş", "eşi habersiz çekmiş"):
            self.assertIsNone(eslik.istek(metin), metin)

    def test_yanindaki_arkadas_sayilir(self):
        self.assertEqual(eslik.istek("arkadaşıyla kahvede")[1], 1)


if __name__ == "__main__":
    unittest.main()
