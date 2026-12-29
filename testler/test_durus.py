import unittest

import yonetmen


class DurusTest(unittest.TestCase):
    def test_duragan_hareket_havuzdan_degisir(self):
        for hareket in ("The person is standing, hands clasped in front of them", "hands resting in pockets, standing on the sand", ""):
            self.assertIn(yonetmen.durus(hareket, "a plain wall", "k", 1, True), yonetmen.AYAKTA)

    def test_oturan_kisi_oturur(self):
        self.assertIn(yonetmen.durus("sitting at a desk", "an office", "k", 1, True), yonetmen.OTURAN)
        self.assertIn(yonetmen.durus("", "a cafe table", "k", 1, True), yonetmen.OTURAN)

    def test_is_yapilan_kare_isini_korur(self):
        sonuc = yonetmen.durus("writing in a notebook, sitting at a desk", "a clinic", "k", 1, False)
        self.assertTrue(sonuc.startswith("writing in a notebook"))
        self.assertIn(yonetmen.YARIM_AN, sonuc)

    def test_portrede_yuzu_kapatan_durus_yok(self):
        havuz = {yonetmen.durus("", sahne, "k", no, True) for no in range(40) for sahne in ("a wall", "a sofa")}
        self.assertFalse(havuz & set(yonetmen.AYAKTA_SAHNE + yonetmen.OTURAN_SAHNE))

    def test_kareler_sirayla_degisir(self):
        self.assertEqual(len({yonetmen.durus("", "a wall", "k", no, False) for no in range(1, 5)}), 4)


class BakisTest(unittest.TestCase):
    def test_bakis_isten_gelir(self):
        self.assertIn("page", yonetmen.bakis_sec("reading a book", "k", 1, False))
        self.assertIn("work held close", yonetmen.bakis_sec("threading a needle", "k", 1, False))
        self.assertIn("cup", yonetmen.bakis_sec("sipping coffee", "k", 1, False))

    def test_portrede_iki_goz_gorunur(self):
        for no in range(40):
            self.assertIn(yonetmen.bakis_sec("reading a book", "k", no, True), yonetmen.PORTRE_BAKISLARI)
