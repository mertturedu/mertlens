import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import sartlar
import senaryo

METIN = "34 yaşında bir mimar kadın, İzmir, kırmızı kazaklı"


def giysiler(soz, ingilizce):
    return [o["ingilizce"] for o in sartlar.ayikla(METIN, [{"soz": soz, "ingilizce": ingilizce, "tur": "kiyafet"}], 1)]


class Giysi(unittest.TestCase):
    def test_meslek_sozu_giysi_sayilmaz(self):
        self.assertEqual(giysiler("34 yaşında bir mimar kadın, İzmir", "female architect, Izmir"), [])

    def test_gercek_giysi_kalir(self):
        self.assertEqual(giysiler("kırmızı kazaklı", "wearing a red sweater"), ["a red sweater"])

    def test_setin_her_karesinde_giysi_ve_kimlikte_bos_el(self):
        plan = {"cinsiyet": "kadin", "sehir": "İzmir", "meslek": "mimar", "istenenler": []}
        kareler = senaryo.kur(plan, 7, "hafta_sonu")
        self.assertTrue(all(sartlar._GIYSI.search(k["kiyafet"]) for k in kareler))
        self.assertEqual(kareler[0]["eylem"], senaryo.KIMLIK_EYLEMI)


if __name__ == "__main__":
    unittest.main()
