import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import gpu_durumu


class Neden(unittest.TestCase):
    def test_kilidi_tutan_ve_bellek_yazilir(self):
        with mock.patch.object(gpu_durumu, "kilidi_tutanlar", return_value=[42]), \
             mock.patch.object(gpu_durumu, "bellek_yiyenler", return_value=[(42, 12.5)]), \
             mock.patch.object(gpu_durumu, "surec_adi", return_value="python ses.py"):
            metin = gpu_durumu.neden(2, 30, 55, "kilit")
        self.assertIn("python ses.py (no 42)", metin)
        self.assertIn("boş %30", metin)
        self.assertIn("12.5 GB", metin)

    def test_top_ciktisi_okunur(self):
        cikti = "Processes: 3\n\nPID    MEM\n44277  4508M+\n612    1G\n"
        with mock.patch.object(gpu_durumu, "_calistir", return_value=cikti), mock.patch.object(sys, "platform", "darwin"):
            self.assertEqual([p for p, _ in gpu_durumu.bellek_yiyenler()], [44277, 612])


if __name__ == "__main__":
    unittest.main()
