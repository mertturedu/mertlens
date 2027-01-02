import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

SINAV = Path(__file__).resolve().parents[1] / "deney" / "sinav"
if not (SINAV / "secici.py").is_file():
    raise unittest.SkipTest("deney/sinav bu kopyada yok")
sys.path.insert(0, str(SINAV))
import secici


class SeciciTesti(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        kok = Path(self.gecici.name)
        self.eski, secici.SONUC = secici.SONUC, kok / "sonuc"
        self.a, self.b = kok / "kolA", kok / "kolB"
        for klasor, renk in ((self.a, 40), (self.b, 200)):
            klasor.mkdir()
            for i in range(8):
                Image.new("RGB", (8, 8), (renk, i, 0)).save(klasor / f"k{i}-t1.png")
        self.oturum = secici.Oturum.ac("sinama", str(self.a), str(self.b), tekrar=3, tohum=7)

    def tearDown(self):
        secici.SONUC = self.eski
        self.gecici.cleanup()

    def hep_a(self):
        while (no := self.oturum.siradaki()) is not None:
            sol = self.oturum.resim_yolu(no, "sol").parent.name
            self.assertTrue(self.oturum.sec(no, "sol" if sol == "kolA" else "sag", [], False))

    def test_yanlar_dengeli_ve_tekrarlar_cevrili(self):
        d = self.oturum.veri["denemeler"]
        self.assertEqual(len(d), 11)
        self.assertEqual(sum(x["sol"] == "A" for x in d[:8]), 4)
        self.assertTrue(all(x["sol"] != d[x["tekrar"]]["sol"] for x in d[8:]))

    def test_durum_kol_adini_soylemez(self):
        self.assertNotIn("kol", str(self.oturum.durum()))

    def test_sirasi_olmayan_cevap_reddedilir(self):
        self.assertFalse(self.oturum.sec(3, "sol", [], False))
        self.assertFalse(self.oturum.sec(0, "orta", [], False))

    def test_ozet_karari(self):
        self.hep_a()
        ozet = secici.ozet_metni(self.oturum.veri)
        self.assertIn("A tercih edildi (8/8, p=0.008)", ozet)
        self.assertIn("uyum: 3/3", ozet)

    def test_gercek_sanilan_secimden_bagimsiz_sayilir(self):
        self.assertTrue(self.oturum.sec(0, "kotu", [], ["sol", "sag", "x"]))
        ozet = secici.ozet_metni(self.oturum.veri)
        self.assertEqual(ozet.count("'gerçek sanılır': 1"), 2)

    def test_degisen_kare_reddedilir(self):
        (self.b / "k1-t1.png").write_bytes(b"x")
        with self.assertRaises(SystemExit):
            secici.Oturum.ac("sinama")


if __name__ == "__main__":
    unittest.main()
