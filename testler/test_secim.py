import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import secim
import sohbet

PLAN = {"niyet": "foto_ekle", "istenenler": [], "kareler": [{"sahne": "a park", "kadraj": "", "eslik": "arkadas:2"}]}


class Secim(unittest.TestCase):
    def test_oto_karisimaz(self):
        self.assertEqual(secim.uygula(PLAN, "bir foto", {"kisi": "oto", "mesafe": "oto"})["kareler"], PLAN["kareler"])

    def test_secim_kareye_yazilir(self):
        kare = secim.uygula(PLAN, "bir foto", {"kisi": "1", "mesafe": "uzak"}, "a tea garden")["kareler"][0]
        self.assertEqual((kare["sahne"], kare["eslik"], kare["kadraj"]), ("a tea garden", "", secim.MESAFELER["uzak"]))

    def test_istekteki_soz_secimden_once_gelir(self):
        kare = secim.uygula(PLAN, "yakından, iki arkadaşıyla", {"kisi": "1", "mesafe": "uzak"})["kareler"][0]
        self.assertEqual((kare["eslik"], kare["kadraj"]), ("arkadas:2", ""))

    def test_son_resim_sozu(self):
        self.assertEqual(secim.son_resim_istegi("son resimde gömleği mavi olsun"), ("duzenle", "gömleği mavi olsun"))
        self.assertEqual(secim.son_resim_istegi("önceki resimdeki kişiyi sahilde çiz"), ("yeni", "kişiyi sahilde çiz"))
        self.assertEqual(secim.son_resim_istegi("son resmi yeniden yap")[0], None)
        self.assertEqual(secim.son_resim_istegi("parkta bir adam")[0], None)

    def test_yalniz_eksikler_sorulur(self):
        alanlar = [a for a, *_ in secim.sorular(PLAN, "bir elbise giymiş kadın", {})]
        self.assertEqual(alanlar, ["mekan", "mesafe", "kisi", "renk", "boy"])
        tam = [a for a, *_ in secim.sorular(PLAN, "uzaktan, iki arkadaşıyla, kırmızı uzun elbiseli", {"mekan": "park"})]
        self.assertEqual(tam, [])

    def test_cevaplar_ve_oto(self):
        liste = secim.sorular(PLAN, "elbiseli bir kadın", {})
        cevaplar = iter(["bir balkon", "4", "", "mavi", "o"])
        self.assertEqual(secim.sor(liste, lambda _: next(cevaplar), lambda _: None),
                         {"mekan": "bir balkon", "mesafe": "uzak", "renk": "mavi"})
        self.assertEqual(secim.sor(liste, lambda _: "o", lambda _: None), {})

    def test_giysiye_eklenir(self):
        kare = secim.giysiyi_isle({"kareler": [{"kiyafet": "a dress"}]}, "red", "knee length")["kareler"][0]
        self.assertEqual(kare["kiyafet"], "a dress, red in colour, knee length")

    def test_mekan_serbest_yazi(self):
        self.assertEqual(sohbet.gecerli("mekan", "deniz  kenarı"), "deniz kenarı")
        self.assertEqual(sohbet.gecerli("mekan", "Oto"), "oto")
        self.assertIsNone(sohbet.gecerli("kisi", "9"))


if __name__ == "__main__":
    unittest.main()
