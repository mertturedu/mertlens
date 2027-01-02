import contextlib
import io
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import ciz
import dogal


class DogalTesti(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.klasor = Path(gecici.name)
        self.ham = self.klasor / "01-t5.png"
        Image.new("RGB", (64, 48), (0, 0, 0)).save(self.ham)
        self.ozet = self.ham.read_bytes()
        # yüz modeli indirilmemiş makinede de koşsun
        yuzsuz = mock.patch.object(dogal.yuz, "ayri_yuzler", return_value=[])
        yuzsuz.start()
        self.addCleanup(yuzsuz.stop)

    def bitir(self, ham):
        secenek = types.SimpleNamespace(ac=False, ham=ham)
        with mock.patch.object(ciz.tablo, "tablo_yaz") as tablo, contextlib.redirect_stdout(io.StringIO()):
            ciz.tablo_ve_ac(self.klasor, [("1. kare", self.ham)], secenek)
        return tablo.call_args.args

    def test_cikti_isaretli_jpeg(self):
        hedef = self.klasor / "a.jpg"
        dogal.dogallastir(self.ham, hedef)
        with Image.open(hedef) as resim:
            self.assertEqual((resim.format, resim.size), ("JPEG", (64, 48)))
            self.assertTrue(resim.getexif()[0x010E].startswith("sentetik"))
            self.assertLess(resim.getpixel((10, 10))[0], 16)

    def test_cihaz_isik_durumuna_gore_secilir(self):
        secilen = lambda kayit: {dogal.cihaz_sec(kayit | {"tohum": n})[0] for n in range(80)}
        gece = secilen({"prompt": "x " + dogal.isik.HAVA["gece"][0]})
        self.assertIn("az_isik", gece)
        self.assertNotIn("yeni_gunduz", gece)
        self.assertEqual(secilen({"prompt": "x", "kisi": {"isik_adi": "flas"}}), {"flas"})
        gunduz = secilen({"prompt": "x " + dogal.isik.HAVA["kapali"][0]})
        self.assertNotIn("az_isik", gunduz)
        self.assertGreaterEqual(len(gunduz), 3)

    def test_ayni_kare_ayni_gorunumu_alir(self):
        kayit = {"prompt": "x", "tohum": 7}
        self.assertEqual(dogal.cihaz_sec(kayit), dogal.cihaz_sec(kayit))

    def test_bitmis_kopya_tabloya_girer_asil_degismez(self):
        (self.klasor / "dogal").mkdir()
        (self.klasor / "dogal" / "01-t4.jpg").write_bytes(b"eski")
        ogeler, hedef = self.bitir(ham=False)
        self.assertEqual(ogeler, [("1. kare", self.klasor / "dogal" / "01-t5.jpg")])
        self.assertEqual(hedef, self.klasor / "dogal" / "tablo.jpg")
        self.assertEqual([y.name for y in (self.klasor / "dogal").glob("*.jpg")], ["01-t5.jpg"])
        self.assertEqual(self.ham.read_bytes(), self.ozet)

    def test_ham_secenegi_atlar(self):
        ogeler, hedef = self.bitir(ham=True)
        self.assertEqual(ogeler, [("1. kare", self.ham)])
        self.assertEqual(hedef, self.klasor / "tablo.jpg")
        self.assertFalse((self.klasor / "dogal").exists())


if __name__ == "__main__":
    unittest.main()
