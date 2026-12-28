import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import kisi
import kurallar


class TemizlikTesti(unittest.TestCase):
    def test_arka_plandaki_cocuk_cumlesi_atilir(self):
        temiz = kurallar.arka_plan_temizle("A sunny park bench. Children are playing behind her. Autumn leaves.")
        self.assertEqual(temiz, "A sunny park bench. Autumn leaves.")

    def test_kullanicinin_istegi_yine_reddedilir(self):
        with self.assertRaises(kisi.Ret):
            kisi.istek_denetle("parkta oynayan bir çocuk")


if __name__ == "__main__":
    unittest.main()
