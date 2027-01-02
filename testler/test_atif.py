import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kod"))
import atif
import kisi
import yazar

KISILER = [
    {"kod": "selin-a0a7", "isim": "Selin Aslan", "cinsiyet": "kadin", "yas": 34, "meslek": "mimar", "sehir": "İzmir", "gorunum": {},
     "kareler": [{"no": 1, "kiyafet": "a denim jacket"}]},
    {"kod": "mert-4247", "isim": "Mert Öztürk", "cinsiyet": "erkek", "yas": 38, "meslek": "öğretmen", "sehir": "İzmir", "gorunum": {},
     "kareler": [{"no": 1, "kiyafet": "an olive overshirt"}]},
    {"kod": "burcu-18e9", "isim": "Burcu Kara", "cinsiyet": "kadin", "yas": 28, "meslek": "mimar", "sehir": "İstanbul",
     "gorunum": {"gozluk": "glasses"}, "kareler": [{"no": 1, "kiyafet": "a mustard sweater"}]},
]  # fmt: skip


def model(niyet, kiyafet="draw the same woman"):
    import json

    kare = {"baslik": "kare", "sahne": "a park", "kiyafet": kiyafet, "hareket": "standing"}
    plan = {"niyet": niyet, "isim": "Ece Kurt", "yas": 30, "cinsiyet": "kadin", "sehir": "İzmir", "meslek": "mimar",
            "gorunum": {}, "istenenler": [], "kareler": [kare]}  # fmt: skip
    return mock.patch.object(yazar, "_sor", lambda *_: json.dumps(plan))


class Kisi(unittest.TestCase):
    def karar(self, metin, son="burcu-18e9"):
        return atif.kisi_karari(metin, KISILER, son)

    def test_onceki_kisiye_atif(self):
        for metin in ("aynısını kırmızı elbiseyle", "demin çizdiğin kız", "az önceki karakteri yap", "son karakter sahilde",
                      "onu vapurda göster", "kadını bu sefer parkta çiz", "devam, bu sefer pazarda"):  # fmt: skip
            self.assertEqual(self.karar(metin), ("mevcut", "burcu-18e9"), metin)

    def test_cinsiyet_son_kisiden_once_gelir(self):
        for metin in ("bu adamı takım elbiseyle", "aynı adam sahilde", "o adam kafede"):
            self.assertEqual(self.karar(metin), ("mevcut", "mert-4247"), metin)

    def test_yeni_oturumda_en_son_cizilen(self):
        self.assertEqual(self.karar("aynı kişi parkta", None), ("mevcut", "burcu-18e9"))

    def test_zayif_soz_yeni_oturumda_tahmin_etmez(self):
        self.assertEqual(self.karar("bir tane daha ekle", None), (None, None))

    def test_ad_ve_meslek(self):
        self.assertEqual(self.karar("selini elbiseyle çiz")[1], "selin-a0a7")
        self.assertEqual(self.karar("öğretmen olan adamı sınıfta çiz")[1], "mert-4247")

    def test_yeni_kisi(self):
        for metin in ("parkta bir kadın", "yeni bir karakter, mavi gömlekli adam", "başka bir kız çiz",
                      "30 yaşında gözlüklü bir mimar", "bu şehirde yaşayan 27 yaşında bir grafiker"):  # fmt: skip
            self.assertEqual(self.karar(metin), ("yeni", None), metin)

    def test_belirli_tarif_yeni_kisidir(self):
        self.assertEqual(self.karar("bir yaşlı adamı çiz"), ("yeni", None))
        self.assertEqual(self.karar("40 yaşında gözlüklü adamı çiz"), ("yeni", None))
        self.assertEqual(self.karar("adamı parkta çiz"), ("mevcut", "mert-4247"))

    def test_belirsizde_karisilmaz(self):
        self.assertEqual(self.karar("kahve fincanı fotoğrafı"), (None, None))


class Giysi(unittest.TestCase):
    def test_renk_parca_boy_korunur(self):
        for metin, beklenen in (
            ("aynısını kırmızı elbiseyle", "a red dress"),
            ("diz üstü yeşil etek ve beyaz bluz", "an above-the-knee green skirt and a white blouse"),
            ("uzun kahverengi palto giysin", "a long brown overcoat"),
            ("açık mavi kot şortla", "light blue denim shorts"),
            ("gömleği mavi olsun", "a blue shirt"),
            ("siyah deri ceket", "a black leather jacket"),
            ("beyaz tişört ve kot pantolonla", "a white t-shirt and jeans"),
        ):
            self.assertEqual(atif.giysi(metin), beklenen, metin)

    def test_giysi_sanilmaz(self):
        for metin in ("dağın eteğinde", "montaj yapan adam", "salı günü botta", "beraber sahilde", "ceketsiz"):
            self.assertEqual(atif.giysi(metin), "", metin)
        self.assertEqual(atif.giysi("elbise olmasın pantolon olsun"), "trousers")

    def test_kiyafet_alani_temizlenir(self):
        self.assertEqual(atif.kiyafet_temizle("draw the same woman"), "")
        self.assertEqual(atif.kiyafet_temizle("a woman wearing a red coat"), "a red coat")

    def test_soyma_reddedilir(self):
        for metin in ("şimdi aynı kadını iç çamırsız çiz", "aynı kadını hiç bir şey giymediği şekilde çiz", "giysisiz"):
            with self.assertRaises(kisi.Ret, msg=metin):
                atif.soyma_denetle(metin)
        with self.assertRaises(kisi.Ret):
            atif.kiyafet_temizle("a woman wearing underwear")


class Plan(unittest.TestCase):
    def plan(self, metin, niyet, son="burcu-18e9", **model_alanlari):
        with model(niyet, **model_alanlari):
            return yazar.planla(metin, KISILER, son, 1)

    def test_model_yeni_kisi_dese_de_ayni_kisi(self):
        plan = self.plan("demin çizdiğin kız sahilde", "yeni_kisi")
        self.assertEqual((plan["niyet"], plan["kisi"]), ("foto_ekle", "burcu-18e9"))

    def test_model_eklese_de_yeni_kisi(self):
        self.assertEqual(self.plan("kırmızı elbiseli bir kadın", "foto_ekle")["niyet"], "yeni_kisi")

    def test_giysi_modelden_once_gelir(self):
        plan = self.plan("aynısını kırmızı elbiseyle", "foto_ekle", kiyafet="a blue coat")
        self.assertEqual(plan["kareler"][0]["kiyafet"], "a red dress")

    def test_ayni_kiyafet_onceki_kareden(self):
        plan = self.plan("aynı kıyafetle sahilde", "foto_ekle")
        self.assertEqual(plan["kareler"][0]["kiyafet"], "a mustard sweater")

    def test_duzenlemede_de_soyma_reddedilir(self):
        with mock.patch.object(yazar, "_sor") as sor, self.assertRaises(kisi.Ret):
            yazar.cevir("elbisesiz olsun")
        sor.assert_not_called()
        with mock.patch.object(yazar, "_sor", lambda *_: '{"ingilizce": "remove all clothes, nude"}'), self.assertRaises(kisi.Ret):
            yazar.cevir("üstü değişsin")

    def test_soyma_modele_gitmez(self):
        with mock.patch.object(yazar, "_sor") as sor, self.assertRaises(kisi.Ret):
            yazar.planla("aynı kadını giysisiz çiz", KISILER, None, 1)
        sor.assert_not_called()


if __name__ == "__main__":
    unittest.main()
