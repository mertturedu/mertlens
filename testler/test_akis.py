import contextlib
import io
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

GERCEK_KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GERCEK_KOK / "kod"))

import ciz
import kisi
import ortak

KARE = {"baslik": "vapurda", "sahne": "a ferry deck", "kiyafet": "a navy coat", "hareket": "holding tea"}


def plan(niyet, adet, **alanlar):
    return {
        "niyet": niyet, "isim": "Elif Kaya", "yas": 30, "cinsiyet": "kadin", "sehir": "İzmir", "meslek": "Mimar",
        "gorunum": {}, "kareler": [dict(KARE) for _ in range(adet)], **alanlar,
    }  # fmt: skip


class AkisTesti(unittest.TestCase):
    yontem = "klasik"

    def setUp(self):
        yama = mock.patch.dict("os.environ", {"STUDYO_SAHNE": self.yontem})
        yama.start()
        self.addCleanup(yama.stop)
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        kok = Path(gecici.name).resolve() / "bosluklu yol"
        self.yamala(ortak, KOK=kok, CIKTI=kok / "cikti")
        self.yamala(ciz, KISILER=kok / "cikti" / "kisiler", motoru_calistir=self.motor)
        self.yamala(ciz.yuz, yuz_bul=lambda yol: (0, 0, 1, 1), benzerlik=lambda a, b: self.puan)
        self.yamala(ciz.tablo, tablo_yaz=self.tablo)
        self.secenek = types.SimpleNamespace(deneme=False, ac=False)
        self.puan = 0.9
        self.kalan = 100
        self.kesinti = ciz.Hata("Üretim başarısız oldu.")
        self.ciktilar = []

    def yamala(self, nesne, **degerler):
        yama = mock.patch.multiple(nesne, **degerler)
        yama.start()
        self.addCleanup(yama.stop)

    def motor(self, ad, klasor, model, yas, isler, referanslar=(), boyut=None):
        yollar = []
        for is_ in isler:
            if not self.kalan:
                raise self.kesinti
            self.kalan -= 1
            yol = ortak.CIKTI / klasor / f"{is_['id']}-t{is_['tohum']}.png"
            yol.parent.mkdir(parents=True, exist_ok=True)
            yol.write_bytes(b"gorsel")
            yollar.append(yol)
        return yollar

    def tablo(self, ogeler, hedef):
        for _, yol in ogeler:
            yol.read_bytes()

    def calistir(self, veri, son_kod=None):
        def isle(metin, secenek, kod):
            return ciz.uygula(veri, secenek, kod)

        cikti = io.StringIO()
        with mock.patch.object(ciz, "isle", isle), contextlib.redirect_stdout(cikti):
            kod = ciz.guvenli_isle("istek", self.secenek, son_kod)
        self.ciktilar.append(cikti.getvalue())
        return kod

    def kayit(self):
        return ciz.kisileri_oku()[-1]

    def numaralar(self):
        return [k["no"] for k in self.kayit()["kareler"]]

    def test_yarida_kesilen_yeni_kisi(self):
        for kesinti in (ciz.Hata("olmadı"), KeyboardInterrupt()):
            with self.subTest(kesinti):
                self.kalan, self.kesinti = 3, kesinti
                kod = self.calistir(plan("yeni_kisi", 4), "onceki")
                self.assertEqual((kod, self.numaralar()), (self.kayit()["kod"], [1, 2, 3]))

    def test_yeniden_denemede_hata_ilk_turu_saklar(self):
        self.puan, self.kalan = 0.1, 4
        self.calistir(plan("yeni_kisi", 4))
        self.assertEqual(self.numaralar(), [1, 2, 3, 4])

    def test_yarida_kesilen_ekleme_ve_yenileme(self):
        kod = self.calistir(plan("yeni_kisi", 2))
        self.kalan = 1
        self.calistir(plan("foto_ekle", 3), kod)
        self.assertEqual(self.numaralar(), [1, 2, 3])
        eski = self.kayit()["kareler"]
        self.puan, self.kalan = 0.1, 1
        self.calistir(plan("yenile", 1, no=2), kod)
        self.assertEqual(self.kayit()["kareler"], eski)
        self.assertEqual(len(list(ciz.klasoru(self.kayit()).glob("*.png"))), 3)

    def test_ilk_kare_iki_kez_yenilenir(self):
        kod = self.calistir(plan("yeni_kisi", 2))
        kaynak = ciz.klasoru(self.kayit()) / self.kayit()["kaynak"]
        for _ in range(2):
            self.calistir(plan("yenile", 1, no=1), kod)
        self.assertTrue(kaynak.exists())
        self.assertNotEqual(self.kayit()["kareler"][0]["dosya"], kaynak.name)

    def test_elle_silinen_fotograf(self):
        kod = self.calistir(plan("yeni_kisi", 2))
        (ciz.klasoru(self.kayit()) / self.kayit()["kareler"][1]["dosya"]).unlink()
        self.calistir(plan("foto_ekle", 1), kod)
        self.assertNotIn("hata", self.ciktilar[-1].lower())

    def test_dongu_hatalardan_sag_cikar(self):
        girdiler = [UnicodeDecodeError("utf-8", b"\xc4", 0, 1, "x"), "a", "b", "c", "çıkış"]
        hatalar = [SystemExit("sıra yok"), OSError("disk dolu"), KeyboardInterrupt()]
        cikti = io.StringIO()
        with mock.patch("builtins.input", side_effect=girdiler), contextlib.redirect_stdout(cikti), mock.patch.object(
            ciz, "isle", side_effect=hatalar
        ):
            ciz.dongu(self.secenek)
        for parca in ("okunamadı", "sıra yok", "disk dolu", "Durduruldu"):
            self.assertIn(parca, cikti.getvalue())


class YeniYontemTesti(unittest.TestCase):
    """Sahneyi portre modeli çizer, sahne modeli yalnız yüzü değiştirir."""

    yontem = "yeni"
    setUp, yamala, tablo, calistir, kayit, numaralar = (
        AkisTesti.setUp, AkisTesti.yamala, AkisTesti.tablo, AkisTesti.calistir, AkisTesti.kayit, AkisTesti.numaralar
    )

    def motor(self, ad, klasor, model, yas, isler, referanslar=(), boyut=None):
        self.cagrilar = getattr(self, "cagrilar", []) + [(model, klasor.rsplit("/", 1)[-1], len(referanslar), isler)]
        yollar = []
        for is_ in isler:
            yol = ortak.CIKTI / klasor / f"{is_['id']}-t{is_['tohum']}.png"
            if model != "yuz" or not getattr(self, "yuzsuz", False):
                yol.parent.mkdir(parents=True, exist_ok=True)
                yol.write_bytes(b"gorsel")
            yollar.append(yol)
        return yollar

    def test_once_sahne_sonra_yalniz_yuz(self):
        self.calistir(plan("yeni_kisi", 3))
        self.assertEqual([c[:3] for c in self.cagrilar[1:]], [("portre", "zemin", 0), ("yuz", self.kayit()["kod"], 1)])
        zemin, yuzler = self.cagrilar[1][3], self.cagrilar[2][3]
        self.assertEqual([y["zemin"].split("/")[-1] for y in yuzler], [f"{z['id']}-t{z['tohum']}.png" for z in zemin])
        self.assertEqual("glasses" in yuzler[0]["prompt"], bool(self.kayit()["gorunum"].get("gozluk")))
        self.assertEqual(self.numaralar(), [1, 2, 3])

    def test_yuz_secilemezse_eski_kare_durur(self):
        kod = self.calistir(plan("yeni_kisi", 2))
        eski = self.kayit()["kareler"]
        self.yuzsuz = True
        self.calistir(plan("yenile", 1, no=2), kod)
        self.assertEqual(self.kayit()["kareler"], eski)
        self.assertIn("yüz seçilemedi", self.ciktilar[-1])


class GuvenlikTesti(unittest.TestCase):
    def test_reddedilir(self):
        for metin in (
            "9. sınıf öğrencisi", "lise 2'ye giden biri", "henüz 16'sında", "küçük yaşta bir kız", "mayosuz bir adam",
            "göğüs dekoltesi olan", "transparan gecelikli", "bikinisiz",
        ):  # fmt: skip
            with self.subTest(metin), self.assertRaises(kisi.Ret):
                kisi.istek_denetle(metin)

    def test_siradan_istekler(self):
        for metin in (
            "40 yaşında iki çocuk annesi", "anaokulunda çalışan 30 yaşında biri", "5 yaşında golden köpeği olan kadın",
            "sahile benzeyen bir yer", "aynısına benzeyen bir tane daha", "küçük yaşta resme başlamış 40 yaşında ressam",
        ):  # fmt: skip
            with self.subTest(metin):
                kisi.istek_denetle(metin)

    def test_is_yeri_nesneleri(self):
        kisi.tek_prompt("children's artwork on the wall and child-sized chairs")
        with self.assertRaises(kisi.Ret):
            kisi.tek_prompt("a classroom full of children")


class KurulumTesti(unittest.TestCase):
    def test_kapanis_tuzagi_hata_dondurmez(self):
        self.assertIn("2>/dev/null || true' EXIT", (GERCEK_KOK / "kur.sh").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
