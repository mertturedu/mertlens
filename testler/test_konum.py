import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import kisi
import yuz

KISI = {"isim": "Elif Kaya", "kod": "elif", "yas": 30, "cinsiyet": "kadin", "sehir": "İzmir", "gorunum": {}}
KARE = {"sahne": "a tea garden", "kiyafet": "a navy coat", "eslik": "arkadas:1"}


def kutu(x, boy=100):
    return (x, 0, boy, boy)


class KonumTesti(unittest.TestCase):
    def sec(self, puanlar, konum, adet):
        buyukler = [kutu(x) for x in puanlar]
        with mock.patch.multiple(yuz, ayri_yuzler=lambda r: buyukler, ozellik=lambda y: 1,
                                 _puan=lambda ilk, r, y: puanlar[y[0]]):  # fmt: skip
            return yuz.asil_yuz(None, "kimlik", konum, adet)[0]

    def test_yandaki_biraz_daha_benzese_de_yerdeki_secilir(self):
        self.assertEqual(self.sec({733: 0.49, 470: 0.40}, "sol", 2), 470)

    def test_uclude_ortadaki(self):
        self.assertEqual(self.sec({860: 0.45, 650: 0.40, 380: 0.30}, "orta", 3), 650)

    def test_acik_fark_yeri_gecersiz_kilar(self):
        self.assertEqual(self.sec({733: 0.70, 470: 0.30}, "sol", 2), 733)

    def test_yer_bilinmiyorsa_en_benzer(self):
        self.assertEqual(self.sec({733: 0.49, 470: 0.40}, "", 2), 733)

    def test_yuz_yanindakine_gitmisse_kusur(self):
        puanlar = {731: 0.67, 469: 0.40}
        with mock.patch.multiple(yuz, oku=lambda y: None, ayri_yuzler=lambda r: [kutu(x) for x in puanlar],
                                 ozellik=lambda y: 1, _puan=lambda ilk, r, y: puanlar[y[0]]):  # fmt: skip
            self.assertEqual(yuz.grup_kusuru("k", "y", 2, "sol"), "yüz yanındakine gitmiş")
            self.assertIsNone(yuz.grup_kusuru("k", "y", 2))

    def test_puan_son_hanede_oynasa_da_dogru_yuz_kusur_sayilmaz(self):
        puanlar, sayac = {300: 0.88, 900: 0.10}, iter(range(100))
        with mock.patch.multiple(yuz, oku=lambda y: None, ayri_yuzler=lambda r: [kutu(x) for x in puanlar],
                                 ozellik=lambda y: 1, _puan=lambda ilk, r, y: puanlar[y[0]] - next(sayac) * 1e-7):  # fmt: skip
            self.assertIsNone(yuz.grup_kusuru("k", "y", 2, "sol"))

    def test_istem_yeri_soyler(self):
        self.assertEqual(kisi.asil_konumu(KISI, KARE), ("sol", 2))
        self.assertIn("on the left side of the picture", kisi.zemin_prompt(KISI, KARE))
        uclu = {**KARE, "eslik": "arkadas:2"}
        self.assertEqual(kisi.asil_konumu(KISI, uclu), ("orta", 3))
        self.assertIn("in the middle of the group", kisi.zemin_prompt(KISI, uclu))

    def test_tek_kisi_ve_selfie_yer_almaz(self):
        self.assertEqual(kisi.asil_konumu(KISI, {**KARE, "eslik": ""}), ("", 0))
        selfie = {**KARE, "kadraj": "an arm's-length selfie"}
        self.assertEqual(kisi.asil_konumu(KISI, selfie), ("", 2))
        self.assertNotIn("side of the picture", kisi.zemin_prompt(KISI, selfie))


if __name__ == "__main__":
    unittest.main()
