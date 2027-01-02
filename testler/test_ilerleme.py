import io
import re
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import ilerleme

RENKSIZ = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


class Terminal(io.StringIO):
    def isatty(self):
        return True


class Satir(unittest.TestCase):
    def test_hicbir_genislikte_tasmaz(self):
        asama = ilerleme.Asama("Yüz çiziliyor 12/12 · kare 12 " * 2, akis=Terminal())
        asama.basla = time.monotonic() - 754
        for ad in (asama.ad, "Yüz çiziliyor · kare 1"):
            asama.ad = asama.bitti = ad
            for adim in (0, 1, 4):
                asama.toplam, asama.adim = (4, adim) if adim else (0, 0)
                for en in range(24, 201, 7):
                    for isaret in ("⠋", "✓", "✗"):
                        with self.subTest(en=en, adim=adim, isaret=isaret):
                            self.assertLess(ilerleme._genislik(RENKSIZ.sub("", asama.satir(isaret, en=en))), en)

    def test_genis_pencerede_cubuk_ve_yuzde(self):
        asama = ilerleme.Asama("Yüz çiziliyor · kare 1", akis=io.StringIO())
        asama.basla = time.monotonic()
        asama.ilerlet(2, 4)
        satir = asama.satir("⠋", en=100)
        self.assertIn("50%", satir)
        self.assertIn("━" * 20, satir)

    def test_bitince_imlec_geri_gelir(self):
        akis = Terminal()
        with mock.patch.object(ilerleme.shutil, "get_terminal_size", return_value=(60, 24)):
            with self.assertRaises(RuntimeError), ilerleme.Asama("iş", akis=akis):
                raise RuntimeError
        self.assertTrue(akis.getvalue().endswith("\x1b[?25h"))


if __name__ == "__main__":
    unittest.main()
