import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import sartlar
import yazar

KARE = {"baslik": "kare", "sahne": "a small kitchen", "kiyafet": "a blue shirt", "hareket": "holding a tea glass"}


def oge(soz, ingilizce, tur):
    return {"soz": soz, "ingilizce": ingilizce, "tur": tur}


class Sartlar(unittest.TestCase):
    def test_istekte_olmayan_soz_atilir(self):
        metin = "kırmızı kazaklı bir hemşire"
        ham = [oge("kırmızı kazaklı", "a red sweater", "kiyafet"), oge("şapkalı", "a hat", "esya")]
        self.assertEqual([o["ingilizce"] for o in sartlar.ayikla(metin, ham, 2)], ["a red sweater"])

    def test_sira_soylenen_kareye_gider(self):
        metin = "bir bahçıvan: ilk fotoğrafta serada, ikincide pazarda"
        ham = [oge("serada", "in a greenhouse", "mekan"), oge("pazarda", "at a market", "mekan")]
        self.assertEqual([o["kare"] for o in sartlar.ayikla(metin, ham, 2)], [1, 2])

    def test_sayilan_mekanlar_karelere_dagilir(self):
        metin = "bir hemşire: parkta, evde, kafede"
        self.assertEqual(sartlar.mekan_listesi(metin), ["parkta", "evde", "kafede"])
        ham = [oge("parkta", "in a park", "mekan"), oge("kafede", "in a cafe", "mekan")]
        self.assertEqual([o["kare"] for o in sartlar.ayikla(metin, ham, 4)], [2, 4])

    def test_sayilan_maddenin_eylemi_yalniz_kendi_karesine(self):
        metin = "bir çiçekçi: dükkânda çiçek sararken, sokakta bisikletiyle"
        ham = [oge("çiçek sararken", "wrapping flowers", "eylem"), oge("bisikletiyle", "with a bicycle", "esya")]
        self.assertEqual([o["kare"] for o in sartlar.ayikla(metin, ham, 3)], [2, 3])

    def test_istenen_giysi_ve_eylem_modelinkini_degistirir(self):
        istenen = sartlar.ayikla("kırmızı kazaklı, ağ onarırken", [
            oge("kırmızı kazaklı", "a red sweater", "kiyafet"), oge("ağ onarırken", "mending a net", "eylem")], 1)
        kare = sartlar.isle("kırmızı kazaklı, ağ onarırken", [KARE], istenen)[0]
        self.assertEqual((kare["kiyafet"], kare["hareket"]), ("a red sweater", "mending a net"))
        self.assertEqual(kare["eylem"], "mending a net")

    def test_zaman_yazilinca_rastgele_isik_eklenmez(self):
        self.assertTrue(sartlar.isle("gece sahilde", [KARE], [])[0]["isik"])
        self.assertFalse(sartlar.isle("sahilde", [KARE], [])[0]["isik"])


    def test_sayac_ve_yas_sahneye_sizmaz(self):
        ham = [oge("26 yaşında basketbolcu", "a 26-year-old basketball player", "eylem"), oge("2 fotoğraf", "2 photos", "kadraj")]
        sonuc = sartlar.ayikla("26 yaşında basketbolcu, 2 fotoğraf", ham, 2)
        self.assertEqual([o["ingilizce"] for o in sonuc], ["basketball player"])

    def test_yas_cumlesi_yer_ya_da_ozellik_sayilmaz(self):
        metin = "34 yaşında bir veteriner"
        self.assertEqual(sartlar.ayikla(metin, [oge(metin, "veterinarian", "mekan"), oge(metin, "a vet", "ozellik")], 1), [])

    def test_modelin_atladigi_cekim_sozu_eklenir(self):
        sonuc = sartlar.ayikla("bir terzi, ciddi bakıyor, yakın çekim", [], 1)
        self.assertEqual({o["tur"] for o in sonuc}, {"ifade", "kadraj"})


    def test_olumsuz_soz_tarife_girmez(self):
        ham = [oge("selfie istemiyorum", "no selfie, taken from a distance", "kadraj")]
        sonuc = sartlar.ayikla("selfie istemiyorum, uzaktan", ham, 1)
        self.assertEqual([o["ingilizce"] for o in sonuc], ["taken from a distance"])

    def test_sonuncu_ve_ilk_basta(self):
        metin = "ilk başta kırmızı dedim ama yeşil mont olsun. sonuncusunda kedisiyle"
        ham = [oge("yeşil mont", "green coat", "kiyafet"), oge("kedisiyle", "with a cat", "esya")]
        self.assertEqual([o["kare"] for o in sartlar.ayikla(metin, ham, 3)], [0, 3])


    def test_vazgecilen_soz_modele_gitmez(self):
        metin = sartlar.son_hali("ilk başta kırmızı mont dedim ama yok vazgeçtim yeşil mont olsun. selfie istemiyorum, uzaktan olsun")
        self.assertEqual(metin, "yeşil mont olsun. uzaktan olsun")


class YeniTarif(unittest.TestCase):
    KISILER = [{"kod": "ayse-1a2b", "isim": "Ayşe Kaya"}]

    def test_yasli_tarif_yeni_kisidir(self):
        self.assertTrue(yazar._yeni_tarif("41 yaşında bir balıkçı, 1 fotoğraf", self.KISILER))

    def test_kayitliya_atif_yeni_kisi_degildir(self):
        for metin in ("Ayşe'ye sahilde bir tane ekle", "aynı kişi 40 yaşında gibi dursun", "bir de parkta"):
            self.assertFalse(yazar._yeni_tarif(metin, self.KISILER), metin)


class IstegiAnlatanSoz(unittest.TestCase):
    def test_butun_mekan_listesi_tek_kareye_yazilmaz(self):
        metin = "bu kişinin 2 farklı karesi: parkta, evde"
        ham = [
            {"soz": metin, "ingilizce": "two more photos of this person: in the park, at home", "tur": "mekan"},
            {"soz": "parkta, evde", "ingilizce": "in the park, at home", "tur": "mekan"},
        ]
        self.assertEqual(sartlar.ayikla(metin, ham, 2), [])


class IsikSanilanMeslek(unittest.TestCase):
    def test_meslek_isik_olmaz(self):
        ham = [{"soz": "çiçekçi", "ingilizce": "florist", "tur": "isik"}]
        self.assertEqual(sartlar.ayikla("34 yaşında bir çiçekçi", ham, 3), [])

    def test_gercek_isik_kalir(self):
        ham = [{"soz": "akşam ışığında", "ingilizce": "evening light", "tur": "isik"}]
        self.assertEqual(len(sartlar.ayikla("akşam ışığında bir kare", ham, 1)), 1)


if __name__ == "__main__":
    unittest.main()
