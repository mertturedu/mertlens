import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import sartlar
import yazar

KARE = {"baslik": "el sallıyor", "sahne": "", "kiyafet": "a grey sweater", "hareket": "waving"}


class BosSahne(unittest.TestCase):
    def test_sahnesi_silinen_kare_dusmez_silinen_cumle_geri_gelmez(self):
        ham = {"kareler": [KARE | {"sahne": "A park with children playing."}]}
        [kare] = yazar._kareler(ham, 1)
        self.assertEqual(kare["sahne"], "A park")

    def test_yer_adi_da_suzulurse_yedek_sahne(self):
        [kare] = yazar._kareler({"kareler": [KARE | {"sahne": "A playground full of children."}]}, 1)
        [diger] = yazar._kareler({"kareler": [KARE | {"sahne": "A children's room with toys."}]}, 1)
        self.assertNotIn("child", (kare["sahne"] + diger["sahne"]).lower())
        self.assertEqual(diger["sahne"], yazar.YEDEK_SAHNE)

    def test_bos_sahne_yerine_kullanicinin_yeri_yazilir(self):
        kareler = yazar._kareler({"kareler": [KARE]}, 1)
        istenen = [{"kare": 0, "tur": "mekan", "soz": "parkta", "ingilizce": "a park"}]
        [kare] = sartlar.isle("parkta el sallıyor", kareler, istenen)
        self.assertEqual(kare["sahne"], "a park")

    def test_tamamen_bos_kare_yine_hata(self):
        with self.assertRaises(yazar.YazarHatasi):
            yazar._kareler({"kareler": [{"baslik": "x"}]}, 1)


if __name__ == "__main__":
    unittest.main()
