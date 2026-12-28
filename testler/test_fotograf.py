import hashlib
import json
import shlex
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))

import fotograf
import kurallar
import yazar


class Ayiklama(unittest.TestCase):
    def test_surukle_birak_bicimleri(self):
        for yazilan, yol in (
            ("/a/b/01-t5.png bu kişinin parkta bir karesi", "/a/b/01-t5.png"),
            ("/a/My\\ Photos/kare\\ 1.jpg bu kişinin parkta bir karesi", "/a/My Photos/kare 1.jpg"),
            ("'/a/My Photos/x.jpeg' bu kişinin parkta bir karesi", "/a/My Photos/x.jpeg"),
            ('bu kişinin parkta bir karesi "/a/x y.PNG"', "/a/x y.PNG"),
        ):
            bulunan, kalan = fotograf.ayikla(yazilan)
            self.assertEqual(bulunan, Path(yol), yazilan)
            self.assertEqual(kalan, "bu kişinin parkta bir karesi", yazilan)

    def test_kesme_isaretli_cumlede_yol_yok(self):
        metin = "Aylin'e Ankara'da bir kare ekle, kafe/pastane olsun"
        self.assertEqual(fotograf.ayikla(metin), (None, metin))

    def test_komut_satirindan_alinti_ile_gelen_yol(self):
        self.assertEqual(fotograf.ayikla(shlex.quote("/a/b c/x.png") + " parkta"), (Path("/a/b c/x.png"), "parkta"))


class Sahiplik(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        self.kisiler = self.kok / "kisiler"
        klasor = self.kisiler / "aylin-1a2b"
        (klasor / "dogal").mkdir(parents=True)
        (klasor / "kisi.json").write_text("{}")
        (klasor / "01-t5.png").write_bytes(b"ham kare")
        (klasor / "01-t5.json").write_text(json.dumps({"sha256": hashlib.sha256(b"ham kare").hexdigest()}))
        (klasor / "dogal" / "01-t5.jpg").write_bytes(b"dogal kare")
        (klasor / "duzen" / "dogal").mkdir(parents=True)
        (klasor / "duzen" / "01-t9.png").write_bytes(b"duzenlenen")
        (klasor / "duzen" / "dogal" / "01-t9.jpg").write_bytes(b"duzenlenen dogal")

    def dosya(self, icerik):
        yol = self.kok / "surukle.jpg"
        yol.write_bytes(icerik)
        return yol

    def test_studyo_karesinin_kopyasi_taninir(self):
        for icerik in (b"ham kare", b"dogal kare", b"duzenlenen dogal"):
            self.assertEqual(fotograf.sahibi(self.dosya(icerik), self.kisiler), "aylin-1a2b")

    def test_baska_fotograf_reddedilir(self):
        with self.assertRaisesRegex(fotograf.FotografHatasi, "Gerçek bir insanın"):
            fotograf.sahibi(self.dosya(b"kameradan bir fotograf"), self.kisiler)

    def test_olmayan_dosya(self):
        with self.assertRaisesRegex(fotograf.FotografHatasi, "bulunamadı"):
            fotograf.sahibi(self.kok / "yok.png", self.kisiler)


class YasIfadeleri(unittest.TestCase):
    def test_gecmis_yas_istekleri_reddedilir(self):
        for metin in ("bu kişinin lisedeki hali", "lise yıllarındaki bir karesi", "küçükken çekilmiş gibi", "küçüklüğündeki hali"):
            with self.assertRaises(kurallar.Ret, msg=metin):
                kurallar.istek_denetle(metin)

    def test_meslek_ve_gecmis_tanisiklik_serbest(self):
        for metin in ("35 yaşında lise öğretmeni", "küçüklük arkadaşı olan bir mimar", "lisede öğretmenlik yapan biri"):
            kurallar.istek_denetle(metin)


class SuruklenenKisininPlani(unittest.TestCase):
    """Fotoğraf sürüklenince beyin ne derse desin o kişiye kare eklenir."""

    KISILER = [
        {"kod": kod, "isim": isim, "yas": 29, "cinsiyet": "kadin", "sehir": "Bursa", "meslek": "mimar", "kareler": [{"no": 1}]}
        for kod, isim in (("aylin-1a2b", "Aylin Kaya"), ("selin-3c4d", "Selin Aksoy"))
    ]

    def planla(self, metin, niyet="yeni_kisi"):
        istenen = []

        def sahte(mesajlar, sema):
            adet = sema["properties"]["kareler"]["minItems"]
            istenen.append(adet)
            kare = {"baslik": "Park", "sahne": "a park bench", "kiyafet": "a coat", "hareket": "sitting"}
            return {"niyet": niyet, "isim": "Ece Tan", "yas": 40, "kisi": "selin-3c4d", "istenenler": [], "kareler": [kare] * adet}

        asil, yazar._plan_iste = yazar._plan_iste, sahte
        try:
            plan = yazar.planla(metin, self.KISILER, "selin-3c4d", 4, hedef="aylin-1a2b")
        finally:
            yazar._plan_iste = asil
        return plan, istenen[0]

    def test_hedef_kisiye_tek_kare_eklenir(self):
        for niyet in ("yeni_kisi", "tek_gorsel", "yenile", "foto_ekle"):
            plan, _ = self.planla("bu kişinin parkta bir karesi", niyet)
            self.assertEqual((plan["niyet"], plan["kisi"], plan["yas"], len(plan["kareler"])), ("foto_ekle", "aylin-1a2b", 29, 1))

    def test_yazilan_sayi_ve_mekan_listesi(self):
        for metin, adet in (("bu kişinin 3 farklı karesi", 3), ("bu kişiye: parkta, evde, ofiste", 3), ("yeni bir fotoğraf", 1)):
            plan, istenen = self.planla(metin)
            self.assertEqual((istenen, len(plan["kareler"])), (adet, adet), metin)



class Duzenleme(unittest.TestCase):
    def test_duzenle_sozu_ayrilir(self):
        import ciz

        for metin, kalan in (("düzenle: tişörtü kırmızı olsun", "tişörtü kırmızı olsun"), ("Duzenle arka plan park", "arka plan park")):
            self.assertEqual(metin[ciz._DUZENLE.match(metin).end() :], kalan)
        self.assertIsNone(ciz._DUZENLE.match("bu kişinin parkta bir karesi"))


if __name__ == "__main__":
    unittest.main()
