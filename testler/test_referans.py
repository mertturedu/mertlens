import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
from PIL import Image

import kurallar
import ortak
import referans


class Kirpim(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name).resolve()
        (self.kok / "cikti").mkdir()
        for yama in (mock.patch.object(ortak, "KOK", self.kok), mock.patch.object(ortak, "CIKTI", self.kok / "cikti")):
            yama.start()
            self.addCleanup(yama.stop)
        self.portre = self.kok / "cikti" / "01.png"
        Image.new("RGB", (1024, 1024), "gray").save(self.portre)

    def isaretle(self):
        bilgi = {"sentetik": True, "sha256": ortak.sha256(self.portre)}
        self.portre.with_suffix(".json").write_text(json.dumps(bilgi), encoding="utf-8")

    def test_kirpim_referans_denetiminden_gecer(self):
        self.isaretle()
        with mock.patch.object(referans.yuz, "yuz_bul", return_value=(400, 300, 200, 250)):
            yol = referans.kirpim(self.portre)
        self.assertEqual(yol.name, referans.AD)
        self.assertEqual(kurallar.referans_denetle(str(yol)), yol)

    def test_studyo_ciktisi_olmayan_gorsel_onaylanmaz(self):
        with mock.patch.object(referans.yuz, "yuz_bul", return_value=(400, 300, 200, 250)):
            self.assertEqual(referans.kirpim(self.portre), self.portre)
        self.assertFalse((self.kok / "cikti" / referans.AD).exists())


if __name__ == "__main__":
    unittest.main()
